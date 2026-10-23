#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bind a completed ABI 3 profile and build a local standalone artifact only."""
import argparse
from archive_layout import require_same_member_layout
import hashlib
import json
from pathlib import Path
import re
import subprocess

from build_checks import atomic_directory_output, require
from build_idle_marker import PIN, ROOT, members
from build_provenance import ControlInputSnapshot, capture_compilers, digest
from host_tool_closure import capture_tool, inspect_symbols
from cache_identity import BEFORE_NAME, PATCH_NAME, RELATIVE, compiler_inputs, derive
from platform_contract import REQUIRED, REQUIRED_SYMBOLS, defined_functions, validate as validate_adapter
from verify_cache_identity_build import validate as validate_identity

HERE=Path(__file__).resolve().parent
MEMBER='winsys_ps5_radv_ps5_platform.c.o'
ADAPTER_SOURCES={'src/amd/vulkan/winsys/ps5/'+name for name in
                 ('radv_ps5_platform.c','radv_ps5_platform.h','radv_ps5_adapter.h','radv_ps5_checked.h')}


def local_file(directory, relative):
    directory=Path(directory).resolve()
    path=(directory/relative).resolve()
    require(path.is_relative_to(directory) and path.is_file(), 'A bounded local input is unavailable')
    return path


def read_json(controls, path, role):
    return json.loads(controls.read(path,role).decode('utf-8'))


def checked_process(command, controls, log_directory=None, **options):
    controls.verify()
    result=subprocess.run([str(item) for item in command],capture_output=True,**options)
    if log_directory is not None:
        for name,data in (('build.stdout.private.txt',result.stdout),('build.stderr.private.txt',result.stderr)):
            (log_directory/name).write_bytes(data)
    controls.verify()
    require(result.returncode==0,'Local artifact tool failed; private output was not published')
    return result


def bind_profile(directory, profile_name, expected_profile_hash, expected_revision, controls, nm):
    """Re-derive completed locations; never follow paths retained from staging."""
    directory=Path(directory).resolve()
    profile_path=local_file(directory,'profile.private.json')
    profile=read_json(controls,profile_path,'development-profile-manifest')
    require(controls.sha256(profile_path)==expected_profile_hash,'Selected development profile digest differs')
    require(profile.get('schema')=='ps5-offline-development-build-v1' and
            profile.get('mesa_pin')==PIN and profile.get('profile')==profile_name,
            'Select the exact completed development profile')
    for field in ('persistent_caches_enabled','application_relinked','profile_activated','console_access','native_execution','CI'):
        require(profile.get(field) is False,'The profile is not an offline disabled-cache build')
    first_dir,final_dir=directory/'first-stage',directory/'second-stage'
    first_path=local_file(first_dir,'manifest.private.json')
    first=read_json(controls,first_path,'first-stage-manifest')
    final=read_json(controls,local_file(final_dir,'manifest.private.json'),'final-stage-manifest')
    for build in (first,final):
        compiler_inputs(build)
        provenance=build.get('provenance',{})
        require(provenance.get('downstream_revision')==expected_revision and
                provenance.get('downstream_tracked_dirty') is False,
                'Build source revision/clean state differs from the selected control')
    archives=[]
    for stage,build,field in ((first_dir,first,'first_stage_archive_sha256'),
                              (final_dir,final,'final_archive_sha256')):
        archive=local_file(stage,'libvulkan_radeon.experimental.a')
        controls.add(archive,'development-archive')
        require(controls.sha256(archive)==build['archive_sha256']==profile.get(field),
                'The actual archive differs from its completed profile')
        source=(stage/'source').resolve()
        for relative,value in compiler_inputs(build)['patched_sources_sha256'].items():
            path=local_file(source,relative)
            controls.add(path,'compiled-patched-source')
            require(controls.sha256(path)==value,'A compiled source changed after the profile build')
        archives.append(archive)
    adapter=read_json(controls,local_file(directory,'generic-adapter.private.json'),'generic-adapter-manifest')
    require(set(adapter.get('source_sha256',{}))==ADAPTER_SOURCES and
            REQUIRED<=set(adapter.get('capabilities',[])), 'The generic adapter source/capability inventory differs')
    bodies=[]
    member_keys=None
    for stage,archive in zip((first_dir,final_dir),archives):
        inventory=members(archive,with_content=True)
        require(len(inventory)==704 and (MEMBER,0) in inventory and (MEMBER,1) not in inventory,
                'The generic adapter archive occurrence is ambiguous')
        if member_keys is not None:
            require_same_member_layout(member_keys,inventory)
        member_keys=tuple(inventory)
        bodies.append(inventory[(MEMBER,0)])
        del inventory
        for relative in ADAPTER_SOURCES:
            controls.add(local_file(stage/'source',relative),'generic-adapter-source')
    require(bodies[0]==bodies[1],'The generic adapter changed between stages')
    process,symbol_tool=inspect_symbols(nm,archives[1],controls)
    symbols=defined_functions(process.stdout,MEMBER)
    require(REQUIRED_SYMBOLS<=symbols,'The actual adapter lacks strong checked ABI 3 symbols')
    for stage,body in zip((first_dir,final_dir),bodies):
        validate_adapter(adapter,body,symbols,stage/'source')
    preparation=read_json(controls,local_file(directory/'cache-identity','manifest.private.json'),'cache-identity-manifest')
    before=controls.read(local_file(directory/'cache-identity',BEFORE_NAME),'cache-source-before').decode('utf-8')
    after=controls.read(local_file(final_dir/'source',RELATIVE),'cache-source-after').decode('utf-8')
    require(preparation.get('first_stage_manifest_sha256')==controls.sha256(first_path),
            'The cache seed belongs to another first-stage manifest')
    capabilities=read_json(controls,HERE/'ps5_capabilities.json','capability-profile')
    identity,payload=derive(first,profile_name,capabilities,digest(adapter))
    require(identity==preparation.get('cache_identity_sha256')==profile.get('cache_identity_sha256') and
            payload==preparation.get('inputs'), 'Profile, capabilities or exact adapter differ from the cache seed')
    generated=controls.read(local_file(directory/'cache-identity',PATCH_NAME),'generated-cache-patch')
    require(hashlib.sha256(generated).hexdigest()==preparation.get('generated_patch_sha256'),
            'The retained generated patch changed')
    validation=validate_identity(preparation,final,before,after)
    require(profile.get('static_patch_names')==[item['name'] for item in first['patches']] and
            profile.get('defines')==first['experimental_defines'], 'Profile patch/define selection differs')
    controls.verify()
    return dict(archive=archives[1],compiler_identity=final['provenance']['compiler_sha256'],
                profile_manifest_sha256=expected_profile_hash,archive_sha256=final['archive_sha256'],
                build_source_revision=expected_revision,cache_identity_sha256=identity,
                adapter_contract_sha256=digest(adapter),adapter_object_sha256=adapter['object_sha256'],
                SDK_dependencies_sha256={key[4:]:value for key,value in
                    compiler_inputs(final)['dependency_inputs_sha256'].items() if key.startswith('sdk/')},
                generic_ABI=3,cache_identity=validation,symbol_tool=symbol_tool)


def stage_fixture(kind, destination, controls):
    destination.mkdir()
    if kind=='minimal':
        origin=ROOT/'benchmarks/vulkan_minimal'
        paths={path.resolve() for path in origin.iterdir() if path.is_file() and path.suffix in ('.c','.h','.inc','.comp')}
        require(origin/'main.c' in paths,'The original minimal fixture is unavailable')
        for path in sorted(paths):
            (destination/path.name).write_bytes(controls.read(path,'standalone-fixture-source'))
    else:
        require(kind=='corpus','Unknown standalone fixture')
        (destination/'main.c').write_bytes(controls.read(HERE/'standalone_corpus_native.c','corpus-native-entry'))
        (destination/'corpus_runner.c').write_bytes(controls.read(HERE/'corpus/corpus_runner.c','standalone-fixture-source'))
    controls.inventory(destination,'*','staged-standalone-source',recursive=True)


def capture_tree(controls, directory, role):
    require(directory.is_dir(),'A local build input tree is unavailable')
    paths=controls.inventory(directory,'*',role,recursive=True)
    require(paths,'A local build input tree is empty')


def verify_sdk_dependencies(binding, sdk, controls):
    dependencies=binding.get('SDK_dependencies_sha256',{})
    require(dependencies,'The driver profile lacks a canonical public SDK dependency inventory')
    for relative,expected in dependencies.items():
        path=local_file(sdk,relative)
        controls.add(path,'driver-matching-public-SDK-input')
        require(controls.sha256(path)==expected,'The public SDK differs from a compiled driver dependency')


def builder_command(args, archive, fixture, out):
    # No extra arguments, modes, source directory or link flags are accepted.
    return [args.powershell,'-NoLogo','-NoProfile','-NonInteractive','-File',
            ROOT/'benchmarks/vulkan_minimal/build.ps1','-WorkspaceRoot',args.workspace_root,
            '-OutDir',out/'native','-BuildId','abi3-local-'+args.fixture,
            '-LogPath','/download0/abi3-local-only-log','-GoPath','/download0/abi3-local-only-permit',
            '-SdkRoot',args.sdk_root,'-Clang',args.clang,'-RadvArchive',archive,
            '-VulkanHeaders',args.vulkan_headers,'-Glslang',args.glslang,'-NativeTool',args.native_tool,
            '-CleanroomLibc',args.cleanroom_libc,'-SourceDirectory',fixture,
            '-HostDllRoot',args.host_dll_root]


def capture_builder_tools(args, controls):
    # Canonical paths are also the paths supplied to the child PowerShell.
    args.host_dll_root=(args.workspace_root/'toolchain/msys-clang64/clang64/bin').resolve()
    nm=args.clang.with_name('llvm-nm.exe')
    require(nm==nm.resolve() and args.clang.with_name('ld.lld.exe')==args.clang.with_name('ld.lld.exe').resolve(),
            'The builder requires canonical compiler sibling tools')
    tools={name:capture_tool(path,controls,cwd=args.host_dll_root,
                             search_directories=[args.host_dll_root,args.clang.parent])
           for name,path in (('symbol-tool',nm),('native-packager',args.native_tool))}
    return {name:tool.proof for name,tool in tools.items()}


def run_builder(args, command, controls, host_tools):
    require(args.host_dll_root.is_absolute() and args.host_dll_root==args.host_dll_root.resolve(),
            'The builder DLL directory must be canonical')
    require(all(item['cwd']==str(args.host_dll_root) for item in host_tools.values()) and
            host_tools['native-packager']['executable']==str(args.native_tool),
            'The builder search context differs from its captured host tools')
    checked_process(command,controls,log_directory=args.out,cwd=args.host_dll_root)


def validate_outputs(out, controls, archive_sha):
    native=out/'native'
    provenance=read_json(controls,local_file(native,'provenance.json'),'artifact-build-provenance')
    require(provenance.get('deployment_performed') is False and
            provenance.get('hardware_execution_performed') is False and
            provenance.get('effective_target')=='x86_64-sie-ps5', 'The builder exceeded the local artifact contract')
    recorded=provenance.get('hashes',[])
    require(isinstance(recorded,list) and recorded,'The local builder did not record input/output identities')
    require(any(item.get('sha256')==archive_sha for item in recorded),'The builder did not bind the selected archive')
    for item in recorded:
        path=Path(item['path']).resolve()
        controls.add(path,'builder-recorded-input-or-output')
        require(controls.sha256(path)==item['sha256'],'A builder-recorded input/output changed')
    # Fixed expected locations, rather than arbitrary manifest output paths.
    artifacts={}
    for relative in ('llvm-pie.elf','eboot.elf','inspect.txt','stage-manifest.json',
                     'title/PPSA99190/eboot.bin','title/PPSA99190/sce_module/libc.prx'):
        path=local_file(native,relative)
        controls.add(path,'standalone-artifact')
        artifacts[relative]=controls.sha256(path)
    return artifacts


@atomic_directory_output
def prepare(args):
    require(args.out.resolve().is_relative_to(ROOT/'.local'),'Local artifacts must stay in this checkout .local tree')
    require(re.fullmatch('[0-9a-f]{64}',args.expected_profile_sha256) and
            re.fullmatch('[0-9a-f]{40}',args.expected_build_revision),'Exact profile digest and build revision are required')
    controls=ControlInputSnapshot()
    controls.build_tools(HERE)
    args.out.mkdir()
    for name in ('workspace_root','sdk_root','clang','vulkan_headers','glslang','native_tool','cleanroom_libc','powershell'):
        setattr(args,name,Path(getattr(args,name)).resolve())
    require(args.powershell.name.lower() in ('pwsh.exe','powershell.exe'),'Select the local PowerShell executable')
    nm=args.clang.with_name('llvm-nm.exe')
    for path in (args.clang,args.clang.with_name('ld.lld.exe'),nm,args.glslang,args.native_tool,args.cleanroom_libc,args.powershell):
        controls.add(path,'local-build-tool-or-runtime')
    binding=bind_profile(args.profile_build,args.profile,args.expected_profile_sha256,
                         args.expected_build_revision,controls,nm)
    require(capture_compilers([args.clang],controls)==binding['compiler_identity'],
            'The local compiler package differs from the exact driver profile')
    for relative in ('benchmarks/vulkan_minimal/build.ps1','benchmarks/vulkan_minimal/native_compat.c',
                     'tooling/native/app_crt.cpp','tooling/native/app_cpp_runtime.cpp','tooling/native/app-symbols.map',
                     'tooling/native/ps5-pie.ld','tooling/psbc/ps5-pie-unwind.ld','tools/radv-link.sh',
                     'vendor/ps5/sdk/stubs/agc_canary_link_stub.c','vendor/ps5/sdk/stubs/agc_driver_canary_link_stub.c',
                     'sce_sys/param-radv.json','LICENSE','NOTICE.md'):
        controls.add(local_file(ROOT,relative),'local-builder-source')
    icon=ROOT/'sce_sys/icon0.png'
    if icon.exists(): controls.add(icon,'local-builder-source')
    for directory,role in ((args.sdk_root/'target','public-SDK-input'),(args.vulkan_headers,'public-Vulkan-headers'),
            (args.workspace_root/'vendor/PS5_PayloadSDK/platform/src/regex','public-SDK-license'),
            (args.workspace_root/'vendor/PS5_Mesa/licenses','Mesa-license')):
        capture_tree(controls,directory,role)
    verify_sdk_dependencies(binding,args.sdk_root,controls)
    for relative in ('vendor/PS5_PayloadSDK/LICENSE','vendor/PS5_Mesa/docs/license.rst',
                     'toolchain/llvm-mingw-20261006-ucrt-x86_64/LICENSE.TXT'):
        controls.add(local_file(args.workspace_root,relative),'local-build-license')
    controls.add(local_file(args.sdk_root,'.ps5-sdk-revision'),'public-SDK-revision')
    host_tools=capture_builder_tools(args,controls)
    fixture=args.out/'fixture'
    stage_fixture(args.fixture,fixture,controls)
    command=builder_command(args,binding['archive'],fixture,args.out)
    run_builder(args,command,controls,host_tools)
    artifacts=validate_outputs(args.out,controls,binding['archive_sha256'])
    controls.verify()
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    result=dict(schema='ps5-ABI3-standalone-local-artifact-v1',fixture=args.fixture,
        development_profile=args.profile,binding={key:value for key,value in binding.items() if key!='archive'},
        link_validator_revision=revision,builder_command=[str(item) for item in command],
        input_sha256=controls.manifest(),host_tool_closure=host_tools,artifact_sha256=artifacts,
        persistent_caches_enabled=False,native_execution=False,console_access=False,
        deployment=False,network=False,CI=False,application_modified=False,
        qualification='Local compile/link/package only; no GPU or native runtime qualification')
    controls.verify()
    (args.out/'manifest.private.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    controls.verify()
    print(json.dumps(dict(schema=result['schema'],fixture=args.fixture,local_artifact_built=True,
                         native_execution=False,console_access=False,deployment=False,network=False,CI=False)))


def parser():
    value=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('profile-build','workspace-root','sdk-root','clang','vulkan-headers','glslang',
                 'native-tool','cleanroom-libc','powershell','out'):
        value.add_argument('--'+name,type=Path,required=True)
    for name in ('profile','expected-profile-sha256','expected-build-revision'):
        value.add_argument('--'+name,required=True)
    value.add_argument('--fixture',choices=('minimal','corpus'),required=True)
    return value


if __name__=='__main__':
    prepare(parser().parse_args())
