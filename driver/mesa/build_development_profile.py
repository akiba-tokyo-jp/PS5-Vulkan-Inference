#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually prepare a two-stage offline driver candidate; never access a console."""
import argparse
from archive_layout import require_same_member_layout
import hashlib
import json
from pathlib import Path

from build_checks import atomic_directory_output,require
from build_idle_marker import PIN,ROOT,members,sha
from build_members import build
from build_provenance import ControlInputSnapshot
from host_tool_closure import inspect_symbols
from cache_identity import BEFORE_NAME,RELATIVE,main as prepare_identity
from patch_plan import validate as validate_plan
from platform_contract import ABI,REQUIRED,SCHEMA,defined_functions,validate as validate_adapter
from verify_cache_identity_build import validate as validate_identity

HERE=Path(__file__).resolve().parent


def adapter_symbols(nm, archive, member, controls):
    process,proof=inspect_symbols(nm,archive,controls)
    return defined_functions(process.stdout,member),proof


def selection(name,telemetry=False,controls=None):
    def read(name):
        return controls.read(HERE/name,'development-profile-input').decode('utf-8') if controls else (HERE/name).read_text()
    value=json.loads(read('development_profiles.json'))
    require(value['schema']=='ps5-offline-development-profiles-v1' and value['mesa_pin']==PIN,
            'Development profiles do not match the Mesa pin')
    require(value['persistent_caches']=='disabled','Persistent caches remain unqualified')
    require(name in value['profiles'],'Select an explicit development profile')
    item=value['profiles'][name]
    patches=value['runtime_patches']+item['compiler_patches']
    registry=json.loads(read('patch_lifecycle.json'))
    validate_plan(registry,HERE/'patches',patches)
    defines=list(item['defines'])
    if telemetry:
        defines.append('RADV_PS5_EXPERIMENT_TELEMETRY=1')
    return patches,defines


@atomic_directory_output
def prepare(args):
    out=args.out.resolve()
    require(out.is_relative_to(ROOT),'Build outputs must stay in this checkout for source overlays')
    controls=ControlInputSnapshot()
    controls.build_tools(HERE)
    controls.add(HERE/'ps5_capabilities.json','capability-profile')
    patches,defines=selection(args.profile,args.telemetry,controls)
    out.mkdir(parents=True)
    profile=args.profile+('-telemetry' if args.telemetry else '')
    common=dict(mesa_source=args.mesa_source,compile_commands=args.compile_commands,archive=args.archive,
                llvm_ar=args.llvm_ar,dependency_report=args.dependency_report,
                expected_base_sha256=None,rebuild_all=False,profile=profile,define=defines,
                patch=[HERE/'patches'/name for name in patches])
    first=out/'first-stage'
    build(argparse.Namespace(**common,out=first))
    controls.verify()
    manifest=json.loads((first/'manifest.private.json').read_text())
    archive=first/'libvulkan_radeon.experimental.a'
    member='winsys_ps5_radv_ps5_platform.c.o'
    contents=members(archive,with_content=True)
    require((member,0) in contents and (member,1) not in contents,'Generic adapter occurrence is ambiguous')
    body=contents[member,0]
    del contents
    nm=args.llvm_ar.with_name('llvm-nm'+args.llvm_ar.suffix)
    require(nm.is_file(),'The matching LLVM symbol tool is unavailable')
    symbols,symbol_tool=adapter_symbols(nm,archive,member,controls)
    source=first/'source'
    adapter_inputs=['radv_ps5_platform.c','radv_ps5_platform.h','radv_ps5_adapter.h','radv_ps5_checked.h']
    relative='src/amd/vulkan/winsys/ps5/'
    adapter=dict(schema=SCHEMA,abi=ABI,capabilities=sorted(REQUIRED),object_sha256=hashlib.sha256(body).hexdigest(),
                 address32_hi=2,page_bytes=16384,gpu_address_bits=47,persistent_cache_policy='disabled',
                 source_sha256={relative+name:sha(source/relative/name) for name in adapter_inputs})
    validation=validate_adapter(adapter,body,symbols,source)
    (out/'generic-adapter.private.json').write_text(json.dumps(adapter,indent=2)+'\n')
    adapter_identity=hashlib.sha256(json.dumps(adapter,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    identity=out/'cache-identity'
    prepare_identity(argparse.Namespace(build_manifest=first/'manifest.private.json',mesa_source=args.mesa_source,
        capabilities=HERE/'ps5_capabilities.json',out=identity,profile=profile,adapter_identity=adapter_identity))
    controls.verify()
    common['patch']=common['patch']+[identity/'0010-ps5-profile-cache-identity.patch']
    second=out/'second-stage'
    build(argparse.Namespace(**common,out=second))
    controls.verify()
    final=json.loads((second/'manifest.private.json').read_text())
    preparation=json.loads((identity/'manifest.private.json').read_text())
    identity_check=validate_identity(preparation,final,
        (identity/BEFORE_NAME).read_bytes().decode('utf-8'),
        (second/'source'/RELATIVE).read_bytes().decode('utf-8'))
    final_members=members(second/'libvulkan_radeon.experimental.a',with_content=True)
    require_same_member_layout(members(args.archive),final_members)
    require(body==final_members[(member,0)],
            'The generic adapter changed after cache identity preparation')
    del final_members
    result=dict(schema='ps5-offline-development-build-v1',profile=profile,mesa_pin=PIN,
                first_stage_archive_sha256=manifest['archive_sha256'],
                final_archive_sha256=final['archive_sha256'],cache_identity_sha256=preparation['cache_identity_sha256'],
                static_patch_names=patches,defines=defines,adapter=validation,cache_identity=identity_check,
                preparation_control_inputs=controls.manifest(),symbol_tool_closure=symbol_tool,
                persistent_caches_enabled=False,application_relinked=False,profile_activated=False,
                console_access=False,native_execution=False,CI=False)
    controls.verify()
    (out/'profile.private.json').write_text(json.dumps(result,indent=2)+'\n')
    controls.verify()
    print(json.dumps(result))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('mesa-source','compile-commands','archive','llvm-ar','dependency-report','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--profile',required=True)
    parser.add_argument('--telemetry',action='store_true')
    prepare(parser.parse_args())
