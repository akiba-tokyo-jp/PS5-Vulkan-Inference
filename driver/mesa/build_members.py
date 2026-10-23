#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually rebuild the dependency closure of pinned Mesa archive members."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from build_checks import require,atomic_directory_output
from build_idle_marker import ARCHIVE_SHA,PIN,ROOT,members,run,sha,windows_argv
from build_plan import changed_paths,dependency_report,make_dependencies,overlay_command,patch_commands,select_closure,source_entries
from build_provenance import ControlInputSnapshot,capture,capture_compilers,prefix_maps
from dependency_snapshot import unit_paths,verify_dependencies


def pinned_sources(source,paths):
    ordered=sorted(paths)
    if not ordered:
        return {}
    request=''.join(PIN+':'+path+'\n' for path in ordered).encode()
    process=subprocess.run(['git','-C',str(source),'cat-file','--batch'],input=request,capture_output=True,check=True)
    data=process.stdout
    at=0
    result={}
    for path in ordered:
        end=data.index(b'\n',at)
        header=data[at:end].split()
        require(len(header)==3 and header[1]==b'blob','Pinned dependency is not a source blob')
        size=int(header[2])
        result[path]=data[end+1:end+1+size]
        require(len(result[path])==size and data[end+1+size:end+2+size]==b'\n','Truncated source blob')
        at=end+size+2
    require(at==len(data),'Unexpected pinned-source response')
    return result


def replace_occurrences(base,output,replacements,llvm_ar):
    contents=members(base,with_content=True)
    require(set(replacements)<=set(contents),'Replacement occurrence is absent')
    with output.open('wb') as archive:
        archive.write(b'!<arch>\n')
        for key,body in contents.items():
            if key in replacements:
                body=replacements[key].read_bytes()
            encoded=key[0].encode('utf-8')
            body=encoded+body
            header=('%-16s%-12s%-6s%-6s%-8s%-10s`\n' %
                    ('#1/'+str(len(encoded)),'0','0','0','100644',len(body))).encode('ascii')
            require(len(header)==60,'Archive header cannot represent member size')
            archive.write(header)
            archive.write(body)
            if len(body)%2:
                archive.write(b'\n')
    run([llvm_ar,'s',output])


@atomic_directory_output
def build(args):
    controls=ControlInputSnapshot()
    controls.build_tools(ROOT/'driver/mesa')
    source,out=args.mesa_source.resolve(),args.out.resolve()
    require(run(['git','-C',source,'rev-parse','HEAD']).decode().strip()==PIN,'Mesa revision differs from the pin')
    require(not run(['git','-C',source,'status','--porcelain']).strip(),'Pinned Mesa checkout must be clean')
    expected=getattr(args,'expected_base_sha256',None) or ARCHIVE_SHA
    require(sha(args.archive)==expected,'Base archive digest mismatch')
    patches=[p.resolve() for p in args.patch]
    patch_bytes=[controls.read(p,'source-patch') for p in patches]
    paths=set().union(*(changed_paths(data.decode('utf-8')) for data in patch_bytes))
    entries=json.loads(controls.read(args.compile_commands,'compile-database').decode('utf-8'))
    before=members(args.archive)
    mapped=source_entries(entries,before,windows_argv)
    report=getattr(args,'dependency_report',None)
    dependencies=dependency_report(controls.read(report,'dependency-report').decode('utf-8'),
                                   args.compile_commands.parent) if report else None
    rebuild_all=getattr(args,'rebuild_all',False)
    if rebuild_all:
        require(set(mapped)==set(before),'Complete rebuild needs a source entry for every archive member')
    selected=dict(sorted(select_closure(mapped,paths,source,dependencies,rebuild_all).items()))
    compilers={Path(item['command'][0]) for item in selected.values()}
    capture_compilers(compilers,controls)
    args.llvm_ar=args.llvm_ar.resolve()
    controls.add(args.llvm_ar,'archiver-executable')
    controls.verify()
    out.mkdir(parents=True)
    patch_copies=out/'control-inputs'
    patch_copies.mkdir()
    for index,(patch,data) in enumerate(zip(patches,patch_bytes)):
        directory=patch_copies/str(index)
        directory.mkdir()
        (directory/patch.name).write_bytes(data)
    work=out/'source'
    source_hashes={}
    copied_overlay_paths=set()
    wanted={source/p for p in paths}
    for item in selected.values():
        wanted.add(item['source'])
        wanted.update(p for p in item['dependencies'] if p.is_relative_to(source))
    tracked=set(run(['git','-C',source,'ls-files','-z']).decode().split('\0'))
    external_inputs={}
    def copy_sources(candidates):
        relative={p.relative_to(source).as_posix() for p in candidates if p.is_relative_to(source)}
        originals=pinned_sources(source,{p for p in relative if p in tracked and p not in source_hashes})
        copied=False
        for rel in sorted(relative):
            path=source/rel
            if not path.exists():
                require(rel in paths,'Missing source dependency')
                continue
            if rel in source_hashes:
                continue
            if rel not in originals:
                external_inputs[str(path)]=sha(path)
                continue
            original=originals[rel]
            require(path.read_bytes().replace(b'\r\n',b'\n')==original.replace(b'\r\n',b'\n'),
                    'Source dependency differs from the pin: '+rel)
            target=work/rel
            require(not target.exists(),'Fresh dependency would overwrite a patched overlay source')
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(original)
            source_hashes[rel]=hashlib.sha256(original).hexdigest()
            copied_overlay_paths.add(target)
            copied=True
        return copied
    copy_sources(wanted)
    for index,patch in enumerate(patches):
        controls.verify()
        captured=patch_copies/str(index)/patch.name
        require(sha(captured)==controls.sha256(patch),'Captured patch bytes changed')
        check,apply=patch_commands(work.relative_to(ROOT).as_posix(),captured)
        run(check,ROOT)
        run(apply,ROOT)
    objects,commands,rebuilt=[],[],[]
    dependency_paths=set().union(*(item['dependencies'] | {item['source']} for item in selected.values()))
    dependency_paths.update(path for path in work.rglob('*') if path.is_file())
    dependency_snapshot={str(p):sha(p) for p in dependency_paths}
    closure_passes={}
    dependency_checks=0
    dependency_checks+=verify_dependencies(dependency_snapshot)
    for key,item in sorted(selected.items()):
        entry=item['entry']
        command=overlay_command(item['command'],entry['directory'],source,work)
        require('--target=x86_64-sie-ps5' in command and '-DNDEBUG' in command,
                'Expected a release PS5 cross-compile command')
        name=key[0]
        obj=out/name if key[1]==0 else out/('occurrence-'+str(key[1]))/name
        obj.parent.mkdir(parents=True,exist_ok=True)
        command[command.index('-o')+1]=str(obj)
        depfile=obj.with_suffix(obj.suffix+'.d')
        if '-MF' in command:
            command[command.index('-MF')+1]=str(depfile)
        else:
            command+=['-MD','-MF',str(depfile)]
        implementation=item['source']
        compiled=work/implementation.relative_to(source) if implementation.is_relative_to(source) else implementation
        if not compiled.exists():
            compiled=implementation
        command[command.index('-c')+1]=str(compiled)
        command+=['-I'+str(implementation.parent)]
        for define in args.define:
            require(re.fullmatch(r'RADV_PS5_EXPERIMENT_[A-Z0-9_]+=1',define),'Invalid experiment define')
            command.append('-D'+define)
        sdk=Path(command[command.index('-isysroot')+1]) if '-isysroot' in command else None
        command+=prefix_maps(source,work,args.compile_commands.parent,sdk)
        actual_unit_paths=unit_paths(item,compiled,source,work,paths)
        for attempt in range(4):
            controls.verify(compile_step=True)
            dependency_checks+=verify_dependencies(dependency_snapshot,actual_unit_paths)
            proc=subprocess.run(command,cwd=entry['directory'],capture_output=True)
            obj.with_suffix(obj.suffix+'.pass-'+str(attempt)+'.private.log').write_bytes(proc.stdout+proc.stderr)
            require(proc.returncode==0,proc.stderr.decode('utf-8','replace')[-3500:])
            controls.verify(compile_step=True)
            dependency_checks+=verify_dependencies(dependency_snapshot,actual_unit_paths)
            fresh=make_dependencies(depfile.read_text(encoding='utf-8'),entry['directory'])
            dependency_checks+=verify_dependencies(dependency_snapshot,fresh & dependency_paths)
            unseen_unit=fresh-actual_unit_paths
            copied=copy_sources(fresh)
            additional=fresh-dependency_paths
            additional.update(copied_overlay_paths-dependency_paths)
            for path in additional:
                dependency_snapshot[str(path)]=sha(path)
            dependency_paths.update(additional)
            actual_unit_paths.update(fresh)
            actual_unit_paths.update(unit_paths(dict(source=compiled,dependencies=fresh),compiled,source,work,paths))
            if not copied and not additional and not unseen_unit:
                break
        else:
            require(False,'Compiler dependency closure did not stabilize in four passes')
        closure_passes[name+'#'+str(key[1])]=attempt+1
        item['dependencies']=fresh
        item['source']=compiled
        objects.append(obj)
        commands.append(command)
        rebuilt.append(list(key))
    archive=out/'libvulkan_radeon.experimental.a'
    dependency_checks+=verify_dependencies(dependency_snapshot)
    controls.verify()
    if (any(key[1]>0 or (key[0],1) in before for key in selected) or
            sum(len(str(path))+3 for path in objects)>20000):
        replace_occurrences(args.archive,archive,dict(zip(sorted(selected),objects)),args.llvm_ar)
    else:
        shutil.copyfile(args.archive,archive)
        run([args.llvm_ar,'r',archive,*objects])
    after=members(archive)
    controls.verify()
    require(before.keys()==after.keys(),'Archive member layout changed')
    changed=[k for k in before if before[k]!=after[k]]
    require(set(changed)<=set(selected),'An unselected archive member changed')
    require(sha(args.archive)==expected,'Original archive changed during preparation')
    dependency_checks+=verify_dependencies(dependency_snapshot)
    provenance=capture(ROOT,source,work,args.compile_commands,selected,commands,patches,
                       args.define,expected,getattr(args,'profile','custom'),args.llvm_ar,controls)
    manifest=dict(schema='ps5-selected-mesa-members-v2',mesa_commit=PIN,
        base_archive_sha256=expected,archive_sha256=sha(archive),changed_members=changed,
        rebuilt_members=rebuilt,original_source_sha256=source_hashes,patched_paths=sorted(paths),
        external_source_dependencies_sha256=external_inputs,
        dependency_closure_used=dependencies is not None,
        dependency_report_sha256=controls.sha256(report) if report else None,
        fresh_compiler_dependencies=True,dependency_closure_passes=closure_passes,
        dependency_verification='global-boundaries-and-per-unit-actual-closure',
        dependency_file_hash_checks=dependency_checks,
        dependency_check_count_scope='Explicit snapshot checks before manifest; provenance and final publication checks excluded',
        rebuild_all=rebuild_all,patches=[dict(name=p.name,sha256=controls.sha256(p)) for p in patches],
        experimental_defines=args.define,commands=commands,source_checkout_modified=False,
        provenance=provenance,
        console_execution=False,CI=False)
    (out/'manifest.private.json').write_text(json.dumps(manifest,indent=2)+'\n')
    controls.verify()
    verify_dependencies(dependency_snapshot)
    print(json.dumps({k:v for k,v in manifest.items() if k not in (
        'commands','original_source_sha256','provenance','external_source_dependencies_sha256')}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('mesa-source','compile-commands','archive','llvm-ar','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--patch',type=Path,action='append',required=True)
    parser.add_argument('--define',action='append',default=[])
    parser.add_argument('--expected-base-sha256')
    parser.add_argument('--dependency-report',type=Path)
    parser.add_argument('--rebuild-all',action='store_true')
    build(parser.parse_args())
