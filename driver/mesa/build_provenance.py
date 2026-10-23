# SPDX-License-Identifier: MIT
"""Canonical compile inputs and private provenance for manual driver builds."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

from build_checks import require


UNSUPPORTED_COMPILER_ENV=('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH',
    'OBJCPLUS_INCLUDE_PATH','CL','_CL_','CCC_OVERRIDE_OPTIONS','COMPILER_PATH','GCC_EXEC_PREFIX',
    'SDKROOT','INCLUDE','LIB','LIBPATH','SOURCE_DATE_EPOCH','CCACHE',
    'CLANG_CONFIG_FILE_SYSTEM_DIR','CLANG_CONFIG_FILE_USER_DIR')


def verify_compiler_environment():
    # Read only this explicit compiler-control allowlist; never inspect other
    # environment variables or expose override values in an error/manifest.
    for name in UNSUPPORTED_COMPILER_ENV:
        require(not os.environ.get(name),'Compiler environment override requires a reviewed plan: '+name)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def file_digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def file_state(path):
    value=Path(path).stat()
    return (value.st_size,value.st_mtime_ns,value.st_ino,value.st_dev)


def capture_compilers(paths, snapshot):
    """Allow one compiler binary exposed through sibling Clang C/C++ drivers."""
    paths={Path(path) for path in paths}
    require(paths and all(path.is_absolute() for path in paths),
            'Select explicit absolute compiler executables')
    paths={path.resolve() for path in paths}
    if len(paths)>1:
        names={path.name.lower() for path in paths}
        require(len(paths)==2 and len({path.parent for path in paths})==1 and
                names in ({'clang','clang++'},{'clang.exe','clang++.exe'}),
                'Multiple compilers must be sibling Clang C/C++ drivers')
    for path in sorted(paths):
        snapshot.add(path,'compiler-executable')
    identities={snapshot.sha256(path) for path in paths}
    require(len(identities)==1,
            'Clang C/C++ drivers must contain the same compiler binary')
    from toolchain_closure import capture_package
    primary=identities.pop()
    closure=capture_package(sorted(paths)[0],snapshot)
    snapshot.compiler_toolchain_closure=closure
    return digest(dict(primary_driver_sha256=primary,toolchain_closure=closure))


class ControlInputSnapshot:
    """Record preparation inputs before use and reject drift before publication."""
    def __init__(self):
        self.files={}
        self.groups={}
        self.inventories=[]
        self.toolchain_metadata_checks=0
        verify_compiler_environment()

    def _record(self,path,value,role):
        path=Path(path).resolve()
        if path in self.files:
            require(self.files[path]['sha256']==value,'Build control input changed: '+str(path))
            self.files[path]['roles'].add(role)
        else:
            self.files[path]=dict(sha256=value,roles={role},file_state=file_state(path))
        return path

    def read(self,path,role):
        path=Path(path).resolve()
        require(path.is_file(),'Build control input is unavailable: '+str(path))
        before=file_state(path)
        data=path.read_bytes()
        require(before==file_state(path),'Build control input changed while reading: '+str(path))
        self._record(path,hashlib.sha256(data).hexdigest(),role)
        return data

    def add(self,path,role):
        path=Path(path).resolve()
        require(path.is_file(),'Build control input is unavailable: '+str(path))
        before=file_state(path)
        value=file_digest(path)
        require(before==file_state(path),'Build control input changed while hashing: '+str(path))
        self._record(path,value,role)

    def build_tools(self,directory):
        directory=Path(directory).resolve()
        paths=set(directory.glob('*.py'))
        require(paths,'Build tool source inventory is empty')
        self.groups[directory]=paths
        for path in paths:
            self.add(path,'build-tool-source')

    def inventory(self,directory,pattern,role,recursive=False):
        directory=Path(directory).resolve()
        paths={path.resolve() for path in (directory.rglob(pattern) if recursive else directory.glob(pattern)) if path.is_file()}
        entry=(directory,pattern,recursive,paths)
        if entry not in self.inventories:
            self.inventories.append(entry)
        for path in paths:
            if path not in self.files:
                self.add(path,role)
        return paths

    def sha256(self,path):
        path=Path(path).resolve()
        require(path in self.files,'Build control input was not captured before use')
        return self.files[path]['sha256']

    def verify(self,compile_step=False):
        if compile_step:
            self.toolchain_metadata_checks+=1
        verify_compiler_environment()
        for directory,paths in self.groups.items():
            require(set(directory.glob('*.py'))==paths,'Build tool source inventory changed')
        for directory,pattern,recursive,paths in self.inventories:
            current={path.resolve() for path in (directory.rglob(pattern) if recursive else directory.glob(pattern)) if path.is_file()}
            require(current==paths,'Toolchain resource/config inventory changed')
        for path,record in self.files.items():
            require(path.is_file(),'Build control input is unavailable: '+str(path))
            if compile_step and all(role.startswith('toolchain-') for role in record['roles']):
                require(file_state(path)==record['file_state'],'Toolchain metadata changed during compilation: '+str(path))
                continue
            require(file_digest(path)==record['sha256'],
                    'Build control input changed: '+str(path))

    def manifest(self):
        return {str(path):dict(sha256=record['sha256'],roles=sorted(record['roles']))
                for path,record in sorted(self.files.items())}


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


def capture(root,source,overlay,compile_database,selected,commands,patches,defines,base_digest,profile,llvm_ar,
            control_inputs):
    control_inputs.verify()
    roots=dict(mesa=source,overlay=overlay,build=compile_database.parent)
    compiler=Path(commands[0][0])
    compiler_identity=capture_compilers({Path(command[0]) for command in commands},control_inputs)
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
                  compiler_sha256=compiler_identity,profile=profile,defines=list(defines),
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
                compile_database_sha256=control_inputs.sha256(compile_database),
                compiler_sha256=compiler_identity,
                compiler_toolchain_closure=getattr(control_inputs,'compiler_toolchain_closure',None),
                toolchain_verification=dict(global_boundaries='full-content-hashes',
                    per_compile='metadata-for-toolchain-roles; content-hashes-for-other-controls',
                    metadata_checks_used=control_inputs.toolchain_metadata_checks,
                    actual_TU_header_inputs='separately-content-hashed-from-compiler-dependencies'),
                build_tool_sources_sha256={p.name:control_inputs.sha256(p)
                    for p in sorted((root/'driver/mesa').glob('*.py'))},
                archiver_sha256=control_inputs.sha256(llvm_ar),public_sdk_revision=sdk_revision,
                control_inputs_captured_before_use=True,control_inputs_sha256=control_inputs.manifest(),
                compiler_environment_policy=dict(unsupported_overrides_must_be_empty=list(UNSUPPORTED_COMPILER_ENV),
                                                 unrelated_environment_read=False,override_values_recorded=False),
                source_input_identity_sha256=digest(relevant),compiler_inputs=relevant,
                complete_dependency_inventory=all(item['dependencies'] for item in selected.values()),
                canonical_compilation_prefixes=semantic_roots,application_relinked=False,
                profile_activation=False,console_execution=False,CI=False)
