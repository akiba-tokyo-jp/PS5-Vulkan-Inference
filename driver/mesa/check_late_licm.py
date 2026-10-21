#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually test the actual patched late LICM filter against the host NIR library."""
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
#include "transform.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"check failed %d: %s\n",__LINE__,#x); abort(); } } while(0)
static void shape(unsigned mode) {
    nir_shader_compiler_options options={0};
    nir_builder b=nir_builder_init_simple_shader(MESA_SHADER_COMPUTE,&options,"late LICM regression");
    b.shader->info.workgroup_size[0]=64;b.shader->info.workgroup_size[1]=b.shader->info.workgroup_size[2]=1;
    nir_def *base=nir_load_local_invocation_index(&b);
    nir_push_loop(&b);
    nir_def *stop=nir_load_ssbo(&b,1,32,nir_imm_int(&b,0),nir_imm_int(&b,0),.access=ACCESS_VOLATILE,.align_mul=4);
    nir_push_if(&b,nir_ine_imm(&b,stop,0));
    nir_jump(&b,nir_jump_break);nir_pop_if(&b,NULL);
    nir_def *value;
    if(mode==0) value=nir_iadd(&b,base,nir_imm_int(&b,17));
    else {
        unsigned access=ACCESS_CAN_REORDER|ACCESS_NON_WRITEABLE|ACCESS_SMEM_AMD;
        if(mode==2) access|=ACCESS_CAN_SPECULATE;
        if(mode==3) access|=ACCESS_CAN_SPECULATE|ACCESS_VOLATILE;
        if(mode==4) access=ACCESS_CAN_REORDER|ACCESS_SMEM_AMD|ACCESS_CAN_SPECULATE;
        value=nir_load_global(&b,1,32,nir_imm_int64(&b,0x10000),.access=access,.align_mul=4);
    }
    nir_store_ssbo(&b,value,nir_imm_int(&b,0),nir_imm_int(&b,16),.write_mask=1);
    nir_pop_loop(&b,NULL);
    nir_block *before=nir_def_block(value);
    nir_opt_licm(b.shader,radv_nir_late_licm_filter);
    CHECK((before!=nir_def_block(value))==(mode==0||mode==2));
    CHECK(!nir_opt_licm(b.shader,radv_nir_late_licm_filter));
    ralloc_free(b.shader);
}
int main(void) {
    for(unsigned mode=0;mode<5;mode++) shape(mode);
    puts("Actual NIR late LICM: pure ALU, non-dominating load, permitted speculation, volatile and writable exclusions passed.");
    return 0;
}
'''


def main(a):
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    text=a.patched_source.read_text(encoding='utf-8')
    start=text.index('static bool\nradv_nir_late_licm_filter(')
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
