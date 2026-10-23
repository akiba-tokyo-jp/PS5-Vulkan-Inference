#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile inert ELF fixtures and check archive indexing; never execute targets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from unittest.mock import patch

from archive_layout import require_same_member_layout
from build_checks import atomic_directory_output,require
from build_idle_marker import ROOT,members
from build_members import replace_occurrences
from build_provenance import ControlInputSnapshot,capture_compilers


def unpadded_archive(entries):
    result=bytearray(b'!<arch>\n')
    for name,body in entries:
        encoded=name.encode('utf-8')
        payload=encoded+body
        result+=('%-16s%-12s%-6s%-6s%-8s%-10s`\n'%
                 ('#1/'+str(len(encoded)),'0','0','0','100644',len(payload))).encode('ascii')
        result+=payload
        if len(payload)%2: result+=b'\n'
    return bytes(result)


def body_offsets(path):
    data=Path(path).read_bytes()
    at=8
    result=[]
    while at<len(data):
        header=data[at:at+60]
        require(len(header)==60 and header[58:]==b'`\n','Invalid archive fixture header')
        name=header[:16].decode('ascii').strip()
        size=int(header[48:58])
        if name.startswith('#1/'):
            result.append(at+60+int(name[3:]))
        at+=60+size+size%2
    require(at==len(data),'Truncated archive fixture')
    return result


@atomic_directory_output
def check(args):
    require(args.out.resolve().is_relative_to(ROOT/'.local'),'Keep fixture outputs in this checkout .local')
    args.out.mkdir()
    controls=ControlInputSnapshot()
    controls.build_tools(Path(__file__).resolve().parent)
    tools={name:Path(getattr(args,name)).resolve() for name in ('clang','llvm_ar','llvm_nm')}
    for tool in tools.values():
        controls.add(tool,'archive-fixture-host-executable')
        controls.inventory(tool.parent,'*.dll','archive-fixture-host-DLL-namespace')
    compiler_identity=capture_compilers([tools['clang']],controls)
    directories=list(dict.fromkeys(path.parent for path in tools.values()))
    environment=os.environ.copy()
    environment['PATH']=os.pathsep.join(str(path) for path in directories)
    commands=[]
    def run(command,success=True):
        command=[str(item) for item in command]
        controls.verify()
        process=subprocess.run(command,cwd=Path(command[0]).parent,env=environment,capture_output=True)
        controls.verify()
        commands.append(dict(argv=command,cwd=str(Path(command[0]).parent),returncode=process.returncode,
                             stdout=process.stdout.decode(errors='replace'),stderr=process.stderr.decode(errors='replace')))
        if success: require(process.returncode==0,'A bound host fixture tool failed')
        return process
    objects=[]
    for index in range(3):
        source=args.out/('fixture-'+str(index)+'.c')
        source.write_text('int archive_symbol_%d(void) { return %d; }\n'%(index,37+index),encoding='utf-8')
        controls.add(source,'archive-fixture-source')
        obj=source.with_suffix('.o')
        run([tools['clang'],'--no-default-config','--target=x86_64-unknown-linux-gnu',
             '-ffreestanding','-c',source,'-o',obj])
        controls.add(obj,'archive-fixture-compiled-ELF')
        data=obj.read_bytes()
        require(data[:6]==b'\x7fELF\x02\x01' and data[16:20]==b'\x01\0\x3e\0',
                'The fixture compiler did not produce ELF64 x86_64 relocatable objects')
        objects.append(data)
    cases=[]
    for residue in range(8):
        name='x'*((residue-2)%8+24)+'.o'
        base=args.out/('control-'+str(residue)+'.a')
        base.write_bytes(unpadded_archive([(name,objects[0]+bytes(residue)),(name,objects[1])]))
        controls.add(base,'archive-fixture-original-control')
        old=args.out/('old-index-'+str(residue)+'.a')
        old.write_bytes(base.read_bytes())
        old_result=run([tools['llvm_ar'],'s',old],success=False)
        if residue%2:
            require(old_result.returncode!=0 and b'Insufficient alignment' in old_result.stderr,
                    'The odd-name legacy writer did not reproduce its alignment failure')
        replacement=args.out/('replacement-'+str(residue)+'.o')
        replacement.write_bytes(objects[2]+bytes(7-residue))
        controls.add(replacement,'archive-fixture-replacement-ELF')
        output=args.out/('aligned-'+str(residue)+'.a')
        raw_offsets=[]
        def index(command):
            raw_offsets.extend(body_offsets(output))
            require(raw_offsets and all(offset%8==0 for offset in raw_offsets),
                    'The writer left an ELF body unaligned')
            return run(command).stdout
        with patch('build_members.run',side_effect=index):
            replace_occurrences(base,output,{(name,1):replacement},tools['llvm_ar'])
        after=members(output,with_content=True)
        indexed_data=output.read_bytes()
        require(indexed_data[8:24].strip()==b'/' and b'//              ' in indexed_data,
                'The final archive lacks its GNU symbol index or long-name table')
        require_same_member_layout(members(base),after)
        require(after[(name,0)]==objects[0]+bytes(residue) and after[(name,1)]==replacement.read_bytes(),
                'Indexing changed member content or the selected duplicate occurrence')
        controls.add(output,'archive-fixture-indexed-output')
        require(run([tools['llvm_ar'],'t',output]).stdout.decode().splitlines()==[name,name],
                'The actual archiver changed names/order/duplicate occurrences')
        symbols=run([tools['llvm_nm'],'--print-armap','--defined-only','--extern-only',output]).stdout.decode()
        require(set(re.findall(r'^\s*[0-9a-fA-F]+\s+T\s+(\w+)\s*$',symbols,re.M))==
                {'archive_symbol_0','archive_symbol_2'} and 'Archive map' in symbols,
                'The indexed archive symbol table does not describe the exact replacement')
        cases.append(dict(name_length_mod8=residue,legacy_index_returncode=old_result.returncode,
            legacy_alignment_failure=b'Insufficient alignment' in old_result.stderr,
            aligned_raw_ELF_offsets=raw_offsets,indexed_archive_sha256=controls.sha256(output),
            member_occurrences=2,order_content_duplicates_and_symbols_verified=True,
            final_format='GNU ordinary archive with symbol index and long-name table',
            magic=output.read_bytes()[:8].decode().rstrip()))
    controls.verify()
    result=dict(schema='ps5-PC-archive-body-alignment-v1',compiler_identity_sha256=compiler_identity,
        cases=cases,legacy_alignment_failures=sum(item['legacy_alignment_failure'] for item in cases),
        corrected_indexing_passes=len(cases),ELF_objects_compiled=3,member_occurrences_verified=16,
        command_records=commands,control_inputs=controls.manifest(),
        DLL_search_directories=[str(path) for path in directories],
        system_DLLs_unhashed=True,arbitrary_runtime_plugins_qualified=False,
        target_execution=False,native_driver_execution=False,console_access=False,network=False,CI=False)
    (args.out/'manifest.private.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    controls.verify()
    print(json.dumps({key:result[key] for key in ('schema','legacy_alignment_failures','corrected_indexing_passes',
          'ELF_objects_compiled','member_occurrences_verified','target_execution','console_access','CI')}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('clang','llvm-ar','llvm-nm','out'): parser.add_argument('--'+name,type=Path,required=True)
    check(parser.parse_args())
