# SPDX-License-Identifier: MIT
"""Canonical compile inputs and private provenance for manual driver builds."""
from pathlib import Path
import hashlib
import json
import subprocess

from build_checks import require


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_path(path,roots):
    path=Path(path).resolve()
    for label,root in sorted(roots.items(),key=lambda item:len(str(item[1])),reverse=True):
        root=Path(root).resolve()
        if path.is_relative_to(root):
            return label+'/'+path.relative_to(root).as_posix()
    # External names remain private provenance; callers must not publish it.
    return 'external/'+path.as_posix()


def canonical_command(command,directory,roots):
    result=['compiler/'+Path(command[0]).name]
    index=1
    while index<len(command):
        token=command[index]
        if token in ('-o','-MF','-MT','-MQ'):
            index+=2
            continue
        if token.startswith(('-ffile-prefix-map=','-fdebug-prefix-map=','-fmacro-prefix-map=','-fdebug-compilation-dir=')):
            index+=1
            continue
        if token in ('-I','-iquote','-isystem','-isysroot','-c','-include'):
            value=Path(command[index+1])
            value=value if value.is_absolute() else Path(directory)/value
            result += [token,canonical_path(value,roots)]
            index+=2
        elif token.startswith('-I') and len(token)>2:
            value=Path(token[2:])
            value=value if value.is_absolute() else Path(directory)/value
            result += ['-I'+canonical_path(value,roots)]
            index+=1
        else:
            result.append(token.replace('\\','/'))
            index+=1
    return result


def prefix_maps(source,overlay,build_directory,sdk=None):
    result=['-ffile-prefix-map='+str(source)+'=/ps5-driver-source',
            '-ffile-prefix-map='+str(overlay)+'=/ps5-driver-source',
            '-ffile-prefix-map='+str(build_directory)+'=/ps5-driver-build',
            '-fdebug-compilation-dir=/ps5-driver-build']
    if sdk:
        result.append('-ffile-prefix-map='+str(sdk)+'=/ps5-public-sdk')
    return result


def capture(root,source,overlay,compile_database,selected,commands,patches,defines,base_digest,profile,llvm_ar):
    roots=dict(mesa=source,overlay=overlay,build=compile_database.parent)
    compiler=Path(commands[0][0])
    require(all(Path(command[0]).resolve()==compiler.resolve() for command in commands),
            'Mixed compiler executables need an explicit toolchain plan')
    sdk=None
    if '-isysroot' in commands[0]:
        sdk=Path(commands[0][commands[0].index('-isysroot')+1]).resolve()
        roots['sdk']=sdk
    inputs={}
    for item in selected.values():
        for path in item['dependencies'] | {item['source']}:
            require(path.is_file(),'Compilation dependency is unavailable')
            key=canonical_path(path,roots).replace('overlay/','mesa/',1)
            value=file_digest(path)
            require(key not in inputs or inputs[key]==value,'Conflicting canonical dependency contents')
            inputs[key]=value
    patched={}
    for patch in patches:
        from build_plan import changed_paths
        for rel in changed_paths(patch.read_text(encoding='utf-8')):
            patched[rel]=file_digest(overlay/rel)
    semantic_roots={k:('/ps5-driver-source' if k in ('mesa','overlay') else
                       '/ps5-public-sdk' if k=='sdk' else '/ps5-driver-'+k)
                    for k in roots}
    canonical=[]
    for item,command in zip(selected.values(),commands):
        value=canonical_command(command,item['entry']['directory'],roots)
        canonical.append([part.replace('overlay/','mesa/') for part in value])
    relevant=dict(schema='ps5-compile-input-identity-v1',base_archive_sha256=base_digest,
                  compiler_sha256=file_digest(compiler),profile=profile,defines=list(defines),
                  patched_sources_sha256=patched,dependency_inputs_sha256=inputs,commands=canonical)
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    dirty=subprocess.check_output(['git','diff','--binary','HEAD'],cwd=root)
    sdk_revision=None
    if sdk:
        result=subprocess.run(['git','-C',str(sdk),'rev-parse','HEAD'],capture_output=True,text=True)
        if result.returncode==0:
            sdk_revision=result.stdout.strip()
    return dict(schema='ps5-driver-private-provenance-v1',downstream_revision=revision,
                downstream_tracked_dirty=bool(dirty),downstream_diff_sha256=hashlib.sha256(dirty).hexdigest(),
                compile_database_sha256=file_digest(compile_database),compiler_sha256=file_digest(compiler),
                build_tool_sources_sha256={p.name:file_digest(p) for p in sorted((root/'driver/mesa').glob('*.py'))},
                archiver_sha256=file_digest(llvm_ar),public_sdk_revision=sdk_revision,
                source_input_identity_sha256=digest(relevant),compiler_inputs=relevant,
                complete_dependency_inventory=all(item['dependencies'] for item in selected.values()),
                canonical_compilation_prefixes=semantic_roots,application_relinked=False,
                profile_activation=False,console_execution=False,CI=False)
