#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually test the actual patched NIR transform against the host NIR library."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from build_idle_marker import run, windows_argv

TEST=r'''
#include "nir/nir.h"
#include "nir/nir_builder.h"
#include "util/ralloc.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "transform.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"check failed at %d: %s\n",__LINE__,#x); abort(); } } while(0)

static unsigned count_alu(nir_shader *s,nir_op op,unsigned bits) {
    unsigned count=0;
    nir_foreach_function_impl(impl,s) nir_foreach_block(block,impl) nir_foreach_instr(instr,block)
        if(instr->type==nir_instr_type_alu) {
            nir_alu_instr *a=nir_instr_as_alu(instr);
            count+=a->op==op && a->def.bit_size==bits;
        }
    return count;
}

static void shape(unsigned mode) {
    nir_shader_compiler_options options={.support_16bit_alu=true};
    nir_builder b=nir_builder_init_simple_shader(MESA_SHADER_COMPUTE,&options,"half select regression");
    b.shader->info.workgroup_size[0]=64;
    b.shader->info.workgroup_size[1]=b.shader->info.workgroup_size[2]=1;
    nir_def *left=nir_imm_intN_t(&b,0x3c00,mode==4?64:16);
    nir_def *right=nir_imm_intN_t(&b,0xbc00,mode==4?64:16);
    if(mode==5) { left=nir_vec2(&b,left,left);right=nir_vec2(&b,right,right); }
    nir_def *a=nir_f2f32(&b,left),*c=nir_f2f32(&b,right);
    if(mode==1) {
        nir_def_as_alu(a)->fp_math_ctrl=nir_fp_preserve_sz_inf_nan|nir_fp_no_contract;
        nir_def_as_alu(c)->fp_math_ctrl=nir_def_as_alu(a)->fp_math_ctrl;
    }
    if(mode==2) nir_def_as_alu(a)->fp_math_ctrl=nir_fp_preserve_sz_inf_nan;
    nir_def *cond=nir_ine_imm(&b,nir_load_local_invocation_index(&b),0);
    nir_def *selected=nir_bcsel(&b,cond,nir_channel(&b,a,0),nir_channel(&b,c,0));
    nir_store_ssbo(&b,selected,nir_imm_int(&b,0),nir_imm_int(&b,0),.write_mask=1);
    if(mode==3) nir_store_ssbo(&b,a,nir_imm_int(&b,0),nir_imm_int(&b,4),.write_mask=1);
    nir_opt_copy_prop(b.shader);
    bool progress=nir_shader_instructions_pass(b.shader,radv_nir_select_half_before_f32,nir_metadata_control_flow,NULL);
    CHECK(progress==(mode<2));
    nir_opt_dce(b.shader);
    if(mode<2) {
        CHECK(count_alu(b.shader,nir_op_bcsel,16)==1);
        CHECK(count_alu(b.shader,nir_op_bcsel,32)==0);
        CHECK(count_alu(b.shader,nir_op_f2f32,32)==1);
    }
    CHECK(!nir_shader_instructions_pass(b.shader,radv_nir_select_half_before_f32,nir_metadata_control_flow,NULL));
    ralloc_free(b.shader);
}

static unsigned bits(float x) { unsigned u;memcpy(&u,&x,4);return u; }
static float widen(unsigned short bits16) { _Float16 h;memcpy(&h,&bits16,2);return (float)h; }
int main(void) {
    for(unsigned i=0;i<6;i++) shape(i);
    unsigned checked=0;
    for(unsigned i=0;i<65536;i++) for(unsigned select=0;select<2;select++) {
        unsigned short a=(unsigned short)i,c=(unsigned short)(i^0xffffu);
        float before=select?widen(a):widen(c);
        float after=widen(select?a:c);
        CHECK(bits(before)==bits(after));checked++;
    }
    printf("Actual NIR transform: 6 structural cases and %u exact selected FP16 widenings passed.\n",checked);
    return 0;
}
'''


def main(a):
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    text=a.patched_source.read_text(encoding='utf-8')
    start=text.index('static bool\nradv_nir_select_half_before_f32(')
    end=text.index('\n#endif',start)
    (out/'transform.h').write_bytes(text[start:end].encode())
    (out/'test.c').write_bytes(TEST.encode())
    entries=json.loads((a.host_build/'compile_commands.json').read_text(encoding='utf-8'))
    entry,=[e for e in entries if e['file'].endswith('nir_opt_phi_precision.c')]
    command=windows_argv(entry['command'])
    for flag,value in [('-o',out/'test.obj'),('-MF',out/'test.d'),('-c',out/'test.c')]:
        command[command.index(flag)+1]=str(value)
    command+=['-I'+str(out)]
    proc=subprocess.run(command,cwd=entry['directory'],capture_output=True)
    (out/'compile.private.log').write_bytes(proc.stdout+proc.stderr)
    assert proc.returncode==0,proc.stderr.decode('utf-8','replace')[-3000:]
    # Read the configured link inputs; never invoke the build graph or CI.
    ninja_text=(a.host_build/'build.ninja').read_text(encoding='utf-8')
    block=re.search(r'^build src/compiler/clc/mesa_clc\.exe:.*(?:\n [^\n]*)*',ninja_text,re.M)
    assert block
    arguments=re.search(r'^ LINK_ARGS = (.*)$',block[0],re.M)
    assert arguments
    args=arguments[1].replace('$:',':').replace('$$','$')
    link=[str(Path(command[0]).with_name('clang++.exe')),'-o',str(out/'test.exe'),
          str(out/'test.obj'),*windows_argv(args)]
    proc=subprocess.run(link,cwd=a.host_build,capture_output=True)
    (out/'link.private.log').write_bytes(proc.stdout+proc.stderr)
    assert proc.returncode==0,proc.stderr.decode('utf-8','replace')[-3500:]
    result=run([out/'test.exe'])
    (out/'result.txt').write_bytes(result)
    print(result.decode().strip())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['patched-source','host-build','ninja','out']:p.add_argument('--'+name,type=Path,required=True)
    main(p.parse_args())
