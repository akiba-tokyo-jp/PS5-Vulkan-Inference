#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reproduce incomplete -MMD inventories with a real compiler on the PC."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from build_checks import BuildInputError,require
from build_plan import full_dependency_command,make_dependencies
from dependency_snapshot import verify_dependencies

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clang',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    out=args.out.resolve()
    require(out.is_relative_to(ROOT/'.local') and not out.exists(),'Use a fresh private output')
    out.mkdir(parents=True)
    sdk=out/'public-sdk-fixture'
    sdk.mkdir()
    header=sdk/'sdk-value.h'
    header.write_text('#define SDK_VALUE 7\n',encoding='utf-8')
    source=out/'consumer.c'
    source.write_text('#include <sdk-value.h>\nint consumer(void) { return SDK_VALUE; }\n',encoding='utf-8')
    dep=out/'incomplete.d'
    old=[str(args.clang),'--target=x86_64-w64-windows-gnu','-nostdinc','-isystem',str(sdk),
         '-MMD','-MF',str(dep),'-c',str(source),'-o',str(out/'consumer.o')]
    subprocess.run(old,check=True,capture_output=True)
    omitted=make_dependencies(dep.read_text(),out)
    require(header not in omitted,'The control did not reproduce the system-header omission')
    complete=out/'complete.d'
    command=full_dependency_command(old,complete)
    subprocess.run(command,check=True,capture_output=True)
    dependencies=make_dependencies(complete.read_text(),out)
    require(header in dependencies and source in dependencies,'Full dependency generation omitted actual inputs')
    snapshot={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in dependencies}
    verify_dependencies(snapshot)
    header.write_text('#define SDK_VALUE 11\n',encoding='utf-8')
    rejected=False
    try:
        verify_dependencies(snapshot)
    except BuildInputError:
        rejected=True
    require(rejected,'SDK-header drift escaped the full inventory')
    result=dict(schema='ps5-pc-system-header-dependencies-v1',actual_PC_compilations=2,
        control_MMD_omits_system_header=True,normalized_MD_includes_system_header=True,
        changed_system_header_rejected=True,dependency_inputs=len(dependencies),
        linked=False,PS5_connections=0,native_execution=False,CI=False)
    (out/'result.private.json').write_text(json.dumps(result,indent=2)+'\n')
    (out/'commands.private.json').write_text(json.dumps([old,command],indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    main()
