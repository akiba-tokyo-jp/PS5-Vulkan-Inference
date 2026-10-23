#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate a profile-derived cache identity patch from a completed PC build.

This prepares source only. Persistent shader and pipeline caches remain disabled.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import subprocess

from build_checks import require
from build_idle_marker import PIN
from capability_profile import validate as validate_capabilities

IDENTITY_LOGIC = 'ps5-cache-identity-v1:shared-disk-pipeline-shader-uuid'
RELATIVE = 'src/amd/vulkan/radv_physical_device.c'


def derive(manifest, profile, capabilities, adapter_identity):
    require(manifest.get('mesa_commit') == PIN and
            manifest.get('source_checkout_modified') is False,
            'Cache identity needs a verified pinned source build')
    provenance = manifest.get('provenance', {})
    require(provenance.get('complete_dependency_inventory') is True,
            'Cache identity requires actual compiler dependency inventories')
    require(provenance.get('source_input_identity_sha256'), 'Compiler input identity is unavailable')
    require(isinstance(profile, str) and bool(profile) and len(profile) <= 128,
            'Select an explicit profile identity')
    require(isinstance(adapter_identity, str) and len(adapter_identity) == 64 and
            all(c in '0123456789abcdef' for c in adapter_identity),
            'A source-verified adapter contract identity is required')
    payload = dict(schema='ps5-cache-identity-v1', logic=IDENTITY_LOGIC,
                   mesa_pin=PIN, profile=profile,
                   compiler_input_identity=provenance['source_input_identity_sha256'],
                   input_archive_sha256=manifest['base_archive_sha256'],
                   completed_archive_sha256=manifest['archive_sha256'],
                   capability_profile_sha256=validate_capabilities(capabilities),
                   adapter_contract_sha256=adapter_identity,
                   persistent_caches='disabled')
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(encoded).hexdigest(), payload


def source_patch(source, identity):
    require(len(identity) == 64 and all(c in '0123456789abcdef' for c in identity),
            'Invalid cache identity digest')
    needle = '   _mesa_blake3_final(&ctx, blake3);'
    start = source.index('radv_device_get_cache_uuid(')
    index = source.index(needle, start)
    insertion = ('#if defined(__PROSPERO__)\n'
                 '   /* Downstream profile/compiler/adapter inputs, before any cache is opened. */\n'
                 '   static const char ps5_profile_identity[] = "' + identity + '";\n'
                 '   _mesa_blake3_update(&ctx, ps5_profile_identity, sizeof(ps5_profile_identity) - 1);\n'
                 '#endif\n\n')
    changed = source[:index] + insertion + source[index:]
    return ''.join(difflib.unified_diff(source.splitlines(True), changed.splitlines(True),
                                      fromfile='a/' + RELATIVE, tofile='b/' + RELATIVE))


def main(args):
    require(not args.out.exists(), 'Use a fresh identity output directory')
    manifest = json.loads(args.build_manifest.read_text())
    caps = json.loads(args.capabilities.read_text())
    identity, payload = derive(manifest, args.profile, caps, args.adapter_identity)
    result = subprocess.run(['git', '-C', str(args.mesa_source), 'show', PIN + ':' + RELATIVE],
                            capture_output=True, check=True)
    source = result.stdout.decode('utf-8')
    args.out.mkdir(parents=True)
    (args.out / '0010-ps5-profile-cache-identity.patch').write_text(source_patch(source, identity),
                                                                encoding='utf-8', newline='\n')
    value = dict(schema='ps5-cache-identity-preparation-v1', cache_identity_sha256=identity,
                 inputs=payload, first_stage_manifest_sha256=hashlib.sha256(args.build_manifest.read_bytes()).hexdigest(),
                 selected_patches=manifest['patches'],
                 experimental_defines=manifest['experimental_defines'],
                 compiler_sha256=manifest['provenance']['compiler_sha256'],
                 generated_patch_sha256=hashlib.sha256((args.out / '0010-ps5-profile-cache-identity.patch').read_bytes()).hexdigest(),
                 persistent_caches_must_remain_disabled=True,
                 native_cache_compatibility_qualified=False, console_execution=False, CI=False)
    (args.out / 'manifest.private.json').write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(dict(cache_identity_sha256=identity, persistent_caches='disabled', console_execution=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['build-manifest', 'mesa-source', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--capabilities', type=Path, default=Path(__file__).with_name('ps5_capabilities.json'))
    parser.add_argument('--profile', required=True)
    parser.add_argument('--adapter-identity', required=True)
    main(parser.parse_args())
