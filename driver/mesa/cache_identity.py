#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate a profile-derived cache identity patch from a completed PC build.

This prepares source only. Persistent shader and pipeline caches remain disabled.
"""
import argparse
import copy
import difflib
import hashlib
import json
from pathlib import Path
import subprocess

from build_checks import require
from build_idle_marker import PIN
from build_provenance import digest
from capability_profile import validate as validate_capabilities

IDENTITY_LOGIC = 'ps5-cache-identity-v2:shared-uuid-and-verified-stage-inputs'
RELATIVE = 'src/amd/vulkan/radv_physical_device.c'
DEPENDENCY = 'mesa/' + RELATIVE
PATCH_NAME = '0010-ps5-profile-cache-identity.patch'
BEFORE_NAME = 'physical-device-before.private.c'
PREPARATION_SCHEMA = 'ps5-cache-identity-preparation-v2'


def is_hash(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def compiler_inputs(manifest):
    """Require actual, internally consistent semantic input inventories."""
    require(manifest.get('schema') == 'ps5-selected-mesa-members-v2' and
            manifest.get('mesa_commit') == PIN and manifest.get('source_checkout_modified') is False,
            'Cache identity needs a pristine pinned-source build')
    require(manifest.get('fresh_compiler_dependencies') is True,
            'Cache identity requires fresh actual compiler dependencies')
    provenance = manifest.get('provenance', {})
    require(provenance.get('complete_dependency_inventory') is True,
            'Cache identity requires a complete compiler dependency inventory')
    inputs = provenance.get('compiler_inputs')
    require(isinstance(inputs, dict) and inputs.get('schema') == 'ps5-compile-input-identity-v1',
            'Canonical compiler inputs are unavailable')
    require(is_hash(provenance.get('source_input_identity_sha256')) and
            digest(inputs) == provenance['source_input_identity_sha256'],
            'Canonical compiler inputs do not match their recorded identity')
    require(is_hash(manifest.get('base_archive_sha256')) and
            inputs.get('base_archive_sha256') == manifest['base_archive_sha256'],
            'Compiler inputs belong to another base archive')
    require(is_hash(manifest.get('archive_sha256')), 'Completed archive identity is unavailable')
    require(is_hash(provenance.get('compiler_sha256')) and
            inputs.get('compiler_sha256') == provenance['compiler_sha256'],
            'Compiler input executable identity differs')
    require(isinstance(inputs.get('profile'), str) and bool(inputs['profile']),
            'Canonical compiler profile is unavailable')
    require(isinstance(manifest.get('experimental_defines'), list) and
            inputs.get('defines') == manifest['experimental_defines'],
            'Canonical compiler defines differ from the build')
    for name in ['patched_sources_sha256', 'dependency_inputs_sha256']:
        values = inputs.get(name)
        require(isinstance(values, dict) and bool(values) and
                all(isinstance(key, str) and is_hash(value) for key, value in values.items()),
                'Canonical source/dependency hashes are unavailable')
    require(RELATIVE in inputs['patched_sources_sha256'] and
            DEPENDENCY in inputs['dependency_inputs_sha256'] and
            inputs['patched_sources_sha256'][RELATIVE] == inputs['dependency_inputs_sha256'][DEPENDENCY],
            'Stage one must already compile and identify the patched physical-device source')
    commands = inputs.get('commands')
    require(isinstance(commands, list) and bool(commands) and
            all(isinstance(command, list) and bool(command) and
                all(isinstance(token, str) for token in command) for command in commands),
            'Canonical compiler commands are unavailable')
    require(any(any(command[index:index + 2] == ['-c', DEPENDENCY]
                    for index in range(len(command) - 1)) for command in commands),
            'The physical-device translation unit was not compiled in stage one')
    return inputs


def derive(manifest, profile, capabilities, adapter_identity):
    compiler_inputs(manifest)
    provenance = manifest.get('provenance', {})
    require(isinstance(profile, str) and bool(profile) and len(profile) <= 128,
            'Select an explicit profile identity')
    require(is_hash(adapter_identity),
            'A source-verified adapter contract identity is required')
    payload = dict(schema='ps5-cache-identity-v2', logic=IDENTITY_LOGIC,
                   mesa_pin=PIN, profile=profile,
                   compiler_input_identity=provenance['source_input_identity_sha256'],
                   input_archive_sha256=manifest['base_archive_sha256'],
                   completed_archive_sha256=manifest['archive_sha256'],
                   capability_profile_sha256=validate_capabilities(capabilities),
                   adapter_contract_sha256=adapter_identity,
                   persistent_caches='disabled')
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(encoded).hexdigest(), payload


def identity_source(source, identity):
    require(is_hash(identity),
            'Invalid cache identity digest')
    needle = '   _mesa_blake3_final(&ctx, blake3);'
    start = source.index('radv_device_get_cache_uuid(')
    index = source.index(needle, start)
    insertion = ('#if defined(__PROSPERO__)\n'
                 '   /* Downstream profile/compiler/adapter inputs, before any cache is opened. */\n'
                 '   static const char ps5_profile_identity[] = "' + identity + '";\n'
                 '   _mesa_blake3_update(&ctx, ps5_profile_identity, sizeof(ps5_profile_identity) - 1);\n'
                 '#endif\n\n')
    require('ps5_profile_identity' not in source, 'Stage one already contains a generated cache identity')
    return source[:index] + insertion + source[index:]


def source_patch(source, identity):
    changed = identity_source(source, identity)
    return ''.join(difflib.unified_diff(source.splitlines(True), changed.splitlines(True),
                                      fromfile='a/' + RELATIVE, tofile='b/' + RELATIVE))


def prepare(manifest, profile, capabilities, adapter_identity, source, first_manifest_sha256):
    require(is_hash(first_manifest_sha256), 'First-stage manifest identity is unavailable')
    identity, payload = derive(manifest, profile, capabilities, adapter_identity)
    inputs = compiler_inputs(manifest)
    before_hash = hashlib.sha256(source.encode('utf-8')).hexdigest()
    require(before_hash == inputs['dependency_inputs_sha256'][DEPENDENCY],
            'The first-stage physical-device source differs from its compiler inventory')
    changed = identity_source(source, identity)
    patch = source_patch(source, identity)
    value = dict(schema=PREPARATION_SCHEMA, cache_identity_sha256=identity, inputs=payload,
                 first_stage_manifest_sha256=first_manifest_sha256,
                 first_stage_compiler_inputs=copy.deepcopy(inputs),
                 physical_device_before_sha256=before_hash,
                 physical_device_after_sha256=hashlib.sha256(changed.encode('utf-8')).hexdigest(),
                 selected_patches=copy.deepcopy(manifest['patches']),
                 experimental_defines=copy.deepcopy(manifest['experimental_defines']),
                 compiler_sha256=manifest['provenance']['compiler_sha256'],
                 generated_patch_sha256=hashlib.sha256(patch.encode('utf-8')).hexdigest(),
                 persistent_caches_must_remain_disabled=True,
                 native_cache_compatibility_qualified=False, console_execution=False, CI=False)
    return value, patch


def main(args):
    require(not args.out.exists(), 'Use a fresh identity output directory')
    manifest = json.loads(args.build_manifest.read_text(encoding='utf-8'))
    caps = json.loads(args.capabilities.read_text(encoding='utf-8'))
    result = subprocess.run(['git', '-C', str(args.mesa_source), 'rev-parse', 'HEAD'],
                            capture_output=True, check=True)
    require(result.stdout.decode().strip() == PIN, 'Mesa checkout differs from the pin')
    source_path = args.build_manifest.parent / 'source' / RELATIVE
    require(source_path.is_file(), 'The completed first-stage source overlay is unavailable')
    source = source_path.read_bytes().decode('utf-8')
    value, patch = prepare(manifest, args.profile, caps, args.adapter_identity, source,
                           hashlib.sha256(args.build_manifest.read_bytes()).hexdigest())
    args.out.mkdir(parents=True)
    (args.out / PATCH_NAME).write_text(patch, encoding='utf-8', newline='\n')
    (args.out / BEFORE_NAME).write_bytes(source.encode('utf-8'))
    (args.out / 'manifest.private.json').write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(cache_identity_sha256=value['cache_identity_sha256'], persistent_caches='disabled', console_execution=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['build-manifest', 'mesa-source', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--capabilities', type=Path, default=Path(__file__).with_name('ps5_capabilities.json'))
    parser.add_argument('--profile', required=True)
    parser.add_argument('--adapter-identity', required=True)
    main(parser.parse_args())
