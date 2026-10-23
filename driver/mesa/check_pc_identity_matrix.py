#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Actual PC CPU compiler identity checks across paths, flags and headers."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from build_checks import require,atomic_directory_output
from build_provenance import (UNSUPPORTED_COMPILER_ENV,canonical_command,canonical_path,
                              digest,prefix_maps,verify_compiler_environment)
from build_plan import make_dependencies

SOURCE=r'''#include <stdio.h>
#include <stdint.h>
#include "fixture.h"
#ifndef SCALE
#define SCALE DEFAULT_SCALE
#endif
int main(void) {
 uint32_t value=2166136261u;
 for(uint32_t i=0;i<4096;i++) value=(value^((i*17u+5u)*SCALE))*16777619u;
 printf("%u %s\n",value,__FILE__);
 return 0;
}
'''


def oracle(scale):
    value=2166136261
    for i in range(4096):
        value=((value^(((i*17+5)*scale)&0xffffffff))*16777619)&0xffffffff
    return str(value)+' /ps5-driver-source/kernel.c'


def guarded_run(command):
    # Apply the production environment policy to direct checker invocations too.
    # Recheck on return before consuming or publishing the process output.
    verify_compiler_environment()
    result=subprocess.run(command,capture_output=True)
    verify_compiler_environment()
    return result


@atomic_directory_output
def check(args):
    verify_compiler_environment()
    args.out.mkdir(parents=True)
    results=[]
    cases=[('baseline',1,[],'-O2'),('space and 日本語',1,[],'-O2'),
           ('changed-flags',1,[],'-O0'),('changed-define',1,['-DSCALE=2'],'-O2'),
           ('changed-header',3,[],'-O2')]
    for name,default,defines,optimization in cases:
        case=args.out/name
        source=case/'source'
        source.mkdir(parents=True)
        (source/'fixture.h').write_text('#define DEFAULT_SCALE '+str(default)+'\n')
        (source/'kernel.c').write_text(SOURCE)
        obj=case/'kernel.o'
        dependency=case/'kernel.d'
        command=[str(args.clang),'-std=c11',optimization,'-g0','-mno-incremental-linker-compatible',
                 '-Wall','-Wextra','-Werror',
                 '-I'+str(source),'-MD','-MF',str(dependency),'-c',str(source/'kernel.c'),'-o',str(obj),*defines]
        command+=prefix_maps(source,case/'overlay',case/'build')
        compiled=guarded_run(command)
        require(compiled.returncode==0,compiled.stderr.decode(errors='replace'))
        executable=case/'kernel.exe'
        linked=guarded_run([str(args.clang),str(obj),'-o',str(executable)])
        require(linked.returncode==0,linked.stderr.decode(errors='replace'))
        run=guarded_run([str(executable)])
        expected=oracle(2 if defines else default)
        normalized=run.stdout.decode().strip().replace('\\','/')
        require(run.returncode==0 and normalized==expected,'PC CPU reference mismatch')
        roots=dict(mesa=source,overlay=case/'overlay',build=case/'build')
        dependencies=make_dependencies(dependency.read_text(),case)
        inputs={canonical_path(path,roots):hashlib.sha256(path.read_bytes()).hexdigest() for path in dependencies}
        identity=digest(dict(command=canonical_command(command,case,roots),inputs=inputs))
        results.append(dict(case=name,identity=identity,object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),
                            CPU_output=run.stdout.decode().strip(),reference_pass=True))
    base,relocated,flags,define,header=results
    require(base['identity']==relocated['identity'] and base['object_sha256']==relocated['object_sha256'],
            'Equivalent relocated source is not reproducible')
    require(all(base['identity']!=item['identity'] for item in [flags,define,header]),'Semantic identity collision')
    require(base['object_sha256']!=flags['object_sha256'],'Optimization control did not change the actual object')
    verify_compiler_environment()
    result=dict(schema='ps5-pc-identity-matrix-v1',actual_PC_cases=results,relocation_byte_reproducible=True,
                environment_policy=dict(verifier='build_provenance.verify_compiler_environment',
                    boundaries=['entry','before-and-after-each-subprocess','before-result-publication'],
                    unsupported_overrides_must_be_empty=list(UNSUPPORTED_COMPILER_ENV),
                    unrelated_environment_read=False,override_values_recorded=False),
                other_operating_systems_checked=False,GPU_execution=False,console_execution=False,CI=False)
    (args.out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    verify_compiler_environment()
    print(json.dumps(dict(actual_PC_cases=len(results),byte_reproducible_relocation=True,
                         flag_define_header_identity_separated=True,GPU_execution=False,console_execution=False,CI=False)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['clang','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    check(parser.parse_args())
