#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""PC regression for the actual native corpus entry's finite compatibility."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from build_checks import atomic_directory_output,require
from build_provenance import ControlInputSnapshot
from build_standalone_artifact import HERE,local_file,stage_fixture

BEGIN='#if defined(__PROSPERO__) && defined(__clang__)\n'


def compatibility_block(source):
    require(source.count(BEGIN)==1,'The native-only compatibility boundary changed')
    start=source.index(BEGIN)
    end=source.index('#endif\n',start)+len('#endif\n')
    block=source[start:end]
    require('#define isfinite(value) __builtin_isfinite(value)' in block,
            'The actual finite compatibility implementation changed')
    return block


@atomic_directory_output
def check(args):
    controls=ControlInputSnapshot()
    controls.build_tools(HERE)
    args.out.mkdir()
    compiler=Path(args.clang).resolve()
    sdk=Path(args.sdk_root).resolve()
    headers=Path(args.vulkan_headers).resolve()
    controls.add(compiler,'compiler-wrapper-executable')
    controls.add(local_file(compiler.parent,'ld.lld.exe'),'host-linker-executable')
    controls.inventory(compiler.parent,'*.cfg','host-compiler-default-configuration')
    controls.add(local_file(sdk,'target/include/math.h'),'public-SDK-math-header')
    controls.add(local_file(headers,'vulkan/vulkan.h'),'public-Vulkan-header')
    fixture=args.out/'source'
    stage_fixture('corpus',fixture,controls)
    production=(fixture/'main.c').read_text(encoding='utf-8')
    block=compatibility_block(production)
    # Only the compatibility block is removed for this exact-source control.
    negative=args.out/'negative.c'
    negative.write_text(production.replace(block,''),encoding='utf-8',newline='\n')
    cpu=args.out/'finite.c'
    cpu.write_bytes(controls.read(HERE/'fixtures/standalone_finite.c','CPU-classification-reference'))
    header=args.out/'finite_compat.h'
    header.write_text('#define __PROSPERO__ 1\n#include <math.h>\n'+block,encoding='utf-8',newline='\n')
    for path in (negative,cpu,header): controls.add(path,'generated-regression-source')
    native=[str(compiler),'--no-default-config','-target','x86_64-sie-ps5',
        '-fvisibility-nodllstorageclass=default','-isysroot',str(sdk),
        '-isystem',str(sdk/'target/include/c++/v1'),'-isystem',str(sdk/'target/include'),
        '-fno-stack-protector','-fno-plt','-femulated-tls','-fdenormal-fp-math=ieee',
        '-O2','-ffunction-sections','-fdata-sections','-std=c11','-Wall','-Wextra','-Werror',
        '-I',str(headers),'-I',str(fixture)]
    commands=[]
    def run(name,command):
        controls.verify()
        result=subprocess.run(command,capture_output=True)
        (args.out/(name+'.stdout.private.txt')).write_bytes(result.stdout)
        (args.out/(name+'.stderr.private.txt')).write_bytes(result.stderr)
        controls.verify()
        commands.append(dict(name=name,command=command,returncode=result.returncode))
        return result
    old=run('old-target',native+['-c',str(negative),'-o',str(args.out/'old.o')])
    require(old.returncode!=0 and b'Wunreachable-code-generic-assoc' in old.stderr,
            'The old-entry control did not reproduce the pinned SDK diagnostic')
    new=run('fixed-target',native+['-c',str(fixture/'main.c'),'-o',str(args.out/'corpus.o')])
    require(new.returncode==0,'The corrected actual corpus entry did not cross-compile')
    target_body=(args.out/'corpus.o').read_bytes()
    require(len(target_body)>=64 and target_body[:6]==b'\x7fELF\x02\x01' and
            struct.unpack_from('<HH',target_body,16)==(1,62),'The target result is not an x86-64 ELF object')
    executable=args.out/'finite.exe'
    host=run('CPU-compile',[str(compiler),'-fuse-ld=lld','-std=c11','-O2','-Wall','-Wextra','-Werror',
        str(cpu),'-o',str(executable)])
    require(host.returncode==0,'The independent CPU classification reference did not compile')
    body=executable.read_bytes()
    require(len(body)>=64 and body[:2]==b'MZ','Only the Windows CPU fixture may be executed')
    offset=struct.unpack_from('<I',body,60)[0]
    require(offset<=len(body)-6 and body[offset:offset+4]==b'PE\0\0' and
            struct.unpack_from('<H',body,offset+4)[0]==0x8664,'The CPU fixture is not a Windows x86-64 executable')
    result=run('CPU-run',[str(executable)])
    expected=dict(CPU_values=603648,classification_checks=1207296,single_evaluation_checks=2)
    require(result.returncode==0 and json.loads(result.stdout)==expected,'Finite classification or single evaluation changed')
    controls.verify()
    value=dict(schema='ps5-native-corpus-finite-PC-regression-v1',
        actual_old_target_rejected=True,actual_fixed_target_compiled=True,**expected,
        commands=commands,named_inputs_sha256=controls.manifest(),
        target_object_sha256=hashlib.sha256(target_body).hexdigest(),
        compiler_input_scope='Named wrapper/source/SDK math/Vulkan header inputs; not a complete toolchain/dependency closure',
        native_execution=False,GPU_execution=False,console_access=False,network=False,CI=False)
    (args.out/'result.private.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    controls.verify()
    print(json.dumps({key:value[key] for key in ('actual_old_target_rejected','actual_fixed_target_compiled',
        'CPU_values','classification_checks','single_evaluation_checks','native_execution','GPU_execution')}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('clang','sdk-root','vulkan-headers','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    check(parser.parse_args())
