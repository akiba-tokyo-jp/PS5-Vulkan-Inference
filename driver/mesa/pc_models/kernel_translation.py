# SPDX-License-Identifier: MIT
"""An intentionally small, owned elementwise source-to-GLSL translator."""
import ast
import re
import struct
from pc_models.queue_contract import AdmissionError


TEMPLATE='''__global__ void kernel(const float *x,const float *y,float *out,unsigned n,float a) {
unsigned i=blockIdx.x*blockDim.x+threadIdx.x;
if(i<n) out[i]=EXPR;
}'''


def translate(source):
    if len(source)>4096: raise AdmissionError('Kernel exceeds the reviewed source bound')
    normalized=re.sub(r'\s+','',source)
    prefix,suffix=re.sub(r'\s+','',TEMPLATE).split('EXPR')
    if not normalized.startswith(prefix) or not normalized.endswith(suffix):
        raise AdmissionError('Only the exact owned elementwise kernel signature/index/bounds contract is supported')
    expression=normalized[len(prefix):-len(suffix)]
    if not expression or len(expression)>128: raise AdmissionError('Unsupported bounded expression')
    try: tree=ast.parse(expression,mode='eval').body
    except SyntaxError as error: raise AdmissionError('Invalid scalar expression') from error
    instructions=[]
    def visit(node):
        if isinstance(node,ast.Name) and node.id=='a': return 'pc.a',True
        if isinstance(node,ast.Subscript) and isinstance(node.value,ast.Name) and node.value.id in ('x','y') and isinstance(node.slice,ast.Name) and node.slice.id=='i':
            return node.value.id+'.values[i]',True
        # Unsuffixed C floating literals promote operands to double. Reject
        # that source semantic rather than silently lower it to GLSL FP32.
        if isinstance(node,ast.Constant) and type(node.value)==int and 0<=node.value<=65504:
            return repr(float(node.value)),False
        if isinstance(node,ast.BinOp) and type(node.op) in (ast.Add,ast.Sub,ast.Mult):
            (left,left_float),(right,right_float)=visit(node.left),visit(node.right)
            if not (left_float or right_float):
                raise AdmissionError('Integer-only source arithmetic needs separate overflow semantics')
            operator={ast.Add:'+',ast.Sub:'-',ast.Mult:'*'}[type(node.op)]
            name='t'+str(len(instructions))
            instructions.append('precise float '+name+'='+left+operator+right+';')
            if len(instructions)>16: raise AdmissionError('Too many arithmetic operations')
            return name,True
        raise AdmissionError('Unsupported kernel expression operation')
    result,_=visit(tree)
    glsl='''#version 450
layout(local_size_x=64) in;
layout(set=0,binding=0,std430) readonly buffer X {float values[];} x;
layout(set=0,binding=1,std430) readonly buffer Y {float values[];} y;
layout(set=0,binding=2,std430) writeonly buffer O {float values[];} output_values;
layout(push_constant) uniform P {uint n;float a;uint reserved0;uint reserved1;} pc;
void main(){uint i=gl_GlobalInvocationID.x;if(i>=pc.n)return;
'''+''.join(instructions)+'output_values.values[i]='+result+';}\n'
    return dict(glsl=glsl,expression=expression,tree=tree,operations=len(instructions),
                source_runtime_implemented=False,CUDA_binary_compatibility=False)


def float32(value): return struct.unpack('<f',struct.pack('<f',value))[0]


def reference(tree,x,y,a):
    def value(node):
        if isinstance(node,ast.Name): return a
        if isinstance(node,ast.Subscript): return x if node.value.id=='x' else y
        if isinstance(node,ast.Constant): return float32(node.value)
        left,right=value(node.left),value(node.right)
        if isinstance(node.op,ast.Add): return float32(left+right)
        if isinstance(node.op,ast.Sub): return float32(left-right)
        return float32(left*right)
    return value(tree)
