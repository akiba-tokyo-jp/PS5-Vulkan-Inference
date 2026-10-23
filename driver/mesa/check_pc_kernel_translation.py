#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile owned source ports and compare independent host/IR references."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
from build_checks import require,atomic_directory_output
from pc_models.kernel_translation import TEMPLATE,translate,reference


@atomic_directory_output
def check(args):
    args.out.mkdir(parents=True)
    report=[]
    expressions=['a*x[i]+y[i]','(x[i]-y[i])*a','((x[i]+y[i])*(x[i]-y[i]))*a','a*x[i]+(y[i]+2)']
    for number,expression in enumerate(expressions):
        source=TEMPLATE.replace('EXPR',expression)
        result=translate(source)
        path=args.out/('kernel'+str(number))
        path.with_suffix('.cu').write_text('/* SPDX-License-Identifier: MIT */\n'+source)
        path.with_suffix('.comp').write_text(result['glsl'])
        host='''/* SPDX-License-Identifier: MIT */
#include <stdio.h>
#include <io.h>
#include <fcntl.h>
#define __global__
struct dim {unsigned x;};
static struct dim blockIdx={0},blockDim={64},threadIdx={0};
'''+source+'''
int main(void){_setmode(_fileno(stdout),_O_BINARY);float x[1025],y[1025],original[1025],translated[1025];
for(unsigned i=0;i<1025;i++){x[i]=(float)((int)(i%41)-20)/8;y[i]=(float)((int)(i%17)-8)/16;}
for(unsigned lane=0;lane<1088;lane++){blockIdx.x=lane/64;threadIdx.x=lane%64;kernel(x,y,original,1025,0.75f);}
for(unsigned i=0;i<1025;i++){float a=0.75f;translated[i]='''+expression+''';}
return fwrite(original,4,1025,stdout)==1025&&fwrite(translated,4,1025,stdout)==1025?0:2;}
'''
        path.with_suffix('.c').write_text(host)
        def run(command):
            completed=subprocess.run([str(p) for p in command],capture_output=True)
            require(completed.returncode==0,completed.stderr.decode(errors='replace'))
            return completed.stdout
        run([args.clang,'-std=c11','-O2','-Wall','-Wextra','-Werror','-ffp-contract=off','-fno-fast-math',path.with_suffix('.c'),'-o',path.with_suffix('.exe')])
        actual=run([path.with_suffix('.exe')])
        expected=b''.join(struct.pack('<f',reference(result['tree'],(i%41-20)/8,(i%17-8)/16,0.75)) for i in range(1025))
        require(actual==expected+expected,'Original/translated host arithmetic differs from the independent FP32 tree')
        run([args.glslc,'--target-env=vulkan1.2','-fshader-stage=compute',path.with_suffix('.comp'),'-o',path.with_suffix('.spv')])
        run([args.spirv_val,'--target-env','vulkan1.2',path.with_suffix('.spv')])
        ir=run([args.spirv_dis,path.with_suffix('.spv')]).decode()
        path.with_suffix('.spvasm').write_text(ir)
        require(ir.count('NoContraction')>=result['operations'],'IR lost the explicit arithmetic contraction policy')
        require('OpSelectionMerge' in ir and 'OpUGreaterThanEqual' in ir,'IR lost the bounds branch')
        report.append(dict(elements=1025,source_SHA256=hashlib.sha256(source.encode()).hexdigest(),
                           SPIRV_SHA256=hashlib.sha256(path.with_suffix('.spv').read_bytes()).hexdigest(),
                           arithmetic_operations=result['operations'],CPU_reference_exact=True))
    value=dict(schema='bounded-source-translation-pc-v1',kernels=report,
        scope='owned elementwise syntax only; three SSBOs and 16-byte push constants',
        CUDA_runtime=False,CUDA_binary_compatibility=False,GPU_execution=False,PS5=False,CI=False)
    (args.out/'result.private.json').write_text(json.dumps(value,indent=2))
    print(json.dumps(value))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['clang','glslc','spirv-val','spirv-dis','out']: parser.add_argument('--'+name,type=Path,required=True)
    check(parser.parse_args())
