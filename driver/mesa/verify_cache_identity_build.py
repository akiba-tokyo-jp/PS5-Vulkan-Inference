#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reject stale generated cache identities after a second-stage PC build."""
import argparse
import hashlib
import json
from pathlib import Path
from build_checks import require


def validate(preparation, build):
    require(preparation.get('schema') == 'ps5-cache-identity-preparation-v1', 'Missing identity preparation')
    encoded = json.dumps(preparation['inputs'], sort_keys=True, separators=(',', ':')).encode()
    require(hashlib.sha256(encoded).hexdigest() == preparation['cache_identity_sha256'],
            'Identity inputs do not match the generated digest')
    require(build['base_archive_sha256'] == preparation['inputs']['input_archive_sha256'],
            'The cache identity belongs to a different archive')
    selected = [patch for patch in build['patches'] if patch['name'] != '0010-ps5-profile-cache-identity.patch']
    identity = [patch for patch in build['patches'] if patch['name'] == '0010-ps5-profile-cache-identity.patch']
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
    print(json.dumps(validate(json.loads(args.preparation_manifest.read_text()),
                              json.loads(args.build_manifest.read_text()))))
