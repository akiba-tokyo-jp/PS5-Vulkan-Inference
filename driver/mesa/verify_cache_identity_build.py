#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reject stale generated cache identities after a second-stage PC build."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from build_checks import require
from build_idle_marker import PIN
from build_provenance import digest
from cache_identity import (BEFORE_NAME, DEPENDENCY, IDENTITY_LOGIC, PATCH_NAME,
                            PREPARATION_SCHEMA, RELATIVE, compiler_inputs,
                            identity_source, source_patch)


def validate(preparation, build, source_before=None, source_after=None):
    require(preparation.get('schema') == PREPARATION_SCHEMA, 'Missing current identity preparation')
    require(preparation.get('persistent_caches_must_remain_disabled') is True and
            preparation.get('inputs', {}).get('persistent_caches') == 'disabled',
            'Persistent caches must remain disabled')
    require(preparation['inputs'].get('schema') == 'ps5-cache-identity-v2' and
            preparation['inputs'].get('logic') == IDENTITY_LOGIC and
            preparation['inputs'].get('mesa_pin') == PIN,
            'Cache identity logic differs')
    encoded = json.dumps(preparation['inputs'], sort_keys=True, separators=(',', ':')).encode()
    require(hashlib.sha256(encoded).hexdigest() == preparation['cache_identity_sha256'],
            'Identity inputs do not match the generated digest')
    inputs = compiler_inputs(build)
    first = preparation.get('first_stage_compiler_inputs')
    require(isinstance(first, dict) and digest(first) == preparation['inputs']['compiler_input_identity'],
            'First-stage canonical inputs differ from the cache seed')
    require(isinstance(source_before, str) and isinstance(source_after, str),
            'Both physical-device source bodies are required')
    before_hash = hashlib.sha256(source_before.encode('utf-8')).hexdigest()
    require(before_hash == preparation.get('physical_device_before_sha256') and
            before_hash == first.get('dependency_inputs_sha256', {}).get(DEPENDENCY) and
            before_hash == first.get('patched_sources_sha256', {}).get(RELATIVE),
            'The first-stage source does not match the seed inventory')
    expected_source = identity_source(source_before, preparation['cache_identity_sha256'])
    require(source_after == expected_source, 'Stage two changed more than the generated UUID insertion')
    expected_hash = hashlib.sha256(expected_source.encode('utf-8')).hexdigest()
    require(expected_hash == preparation.get('physical_device_after_sha256'),
            'The expected generated source hash differs')
    generated = source_patch(source_before, preparation['cache_identity_sha256']).encode('utf-8')
    require(hashlib.sha256(generated).hexdigest() == preparation['generated_patch_sha256'],
            'The generated patch is not the verified UUID insertion')
    expected = copy.deepcopy(first)
    expected['dependency_inputs_sha256'][DEPENDENCY] = expected_hash
    expected['patched_sources_sha256'][RELATIVE] = expected_hash
    require(inputs == expected,
            'Stage-two compiler commands, profile, dependencies or source inputs drifted')
    require(first['defines'] == preparation['experimental_defines'] and
            first['compiler_sha256'] == preparation['compiler_sha256'],
            'Preparation compiler metadata is inconsistent')
    require(build['base_archive_sha256'] == preparation['inputs']['input_archive_sha256'],
            'The cache identity belongs to a different archive')
    selected = [patch for patch in build['patches'] if patch['name'] != PATCH_NAME]
    identity = [patch for patch in build['patches'] if patch['name'] == PATCH_NAME]
    require(selected == preparation['selected_patches'],
            'Driver patches changed after identity preparation; regenerate the identity')
    require(len(identity) == 1 and identity[0]['sha256'] == preparation['generated_patch_sha256'],
            'The generated cache identity patch differs')
    require(build['experimental_defines'] == preparation['experimental_defines'],
            'Compiler defines changed after identity preparation')
    require(build['provenance']['compiler_sha256'] == preparation['compiler_sha256'],
            'The compiler changed after identity preparation')
    return dict(cache_identity_inputs_verified=True, persistent_caches_must_remain_disabled=True,
                native_cache_compatibility_qualified=False, console_execution=False, CI=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['preparation-manifest', 'build-manifest']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    before = args.preparation_manifest.parent / BEFORE_NAME
    after = args.build_manifest.parent / 'source' / RELATIVE
    require(before.is_file() and after.is_file(), 'Identity source proof files are unavailable')
    print(json.dumps(validate(json.loads(args.preparation_manifest.read_text(encoding='utf-8')),
                              json.loads(args.build_manifest.read_text(encoding='utf-8')),
                              before.read_bytes().decode('utf-8'), after.read_bytes().decode('utf-8'))))
