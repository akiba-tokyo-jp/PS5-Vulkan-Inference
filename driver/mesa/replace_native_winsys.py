#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Preserve a client's native platform/allocator while replacing PS5 winsys.

Manual local archive preparation only. No deployment, application launch or CI.
"""
import argparse
from build_checks import require, atomic_directory_output, atomic_file_output
import json
from pathlib import Path
import shutil

from build_idle_marker import ARCHIVE_SHA, MEMBER, PIN, members, run, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-archive', type=Path, required=True)
    p.add_argument('--original-reference', type=Path, required=True)
    p.add_argument('--driver-build', type=Path, required=True)
    p.add_argument('--llvm-ar', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    prepare(a)


@atomic_file_output
def prepare(a):
    require(not a.out.exists() and a.out.parent.is_dir(), 'Invalid driver input or output: replace_native_winsys.py:23')
    require(sha(a.original_reference) == ARCHIVE_SHA, 'Invalid driver input or output: replace_native_winsys.py:24')
    reference = members(a.original_reference)
    before = members(a.native_archive)
    require(len(reference) == len(before) == 704, 'Invalid driver input or output: replace_native_winsys.py:27')
    require(before[MEMBER, 0] == reference[MEMBER, 0] and (MEMBER, 1) not in before, 'Invalid driver input or output: replace_native_winsys.py:28')
    manifest = json.loads((a.driver_build/'manifest.private.json').read_text(encoding='utf-8'))
    require(manifest['mesa_commit'] == PIN and manifest['source_checkout_modified'] is False, 'Invalid driver input or output: replace_native_winsys.py:30')
    require(manifest['changed_members'] == [[MEMBER, 0]], 'Invalid driver input or output: replace_native_winsys.py:31')
    archive = a.driver_build/'libvulkan_radeon.idle-marker.a'
    require(sha(archive) == manifest['candidate_archive_sha256'], 'Invalid driver input or output: replace_native_winsys.py:33')
    changed = members(archive)
    require(changed.keys() == reference.keys(), 'Invalid driver input or output: replace_native_winsys.py:35')
    require([k for k in reference if reference[k] != changed[k]] == [(MEMBER, 0)], 'Invalid driver input or output: replace_native_winsys.py:36')
    obj = a.driver_build/MEMBER
    require(sha(obj) == changed[MEMBER, 0], 'Invalid driver input or output: replace_native_winsys.py:38')
    require(any((x['name'] == '0001-ps5-validate-completion-snapshot.patch' for x in manifest['patches'])), 'Invalid driver input or output: replace_native_winsys.py:39')
    original_digest = sha(a.native_archive)
    shutil.copyfile(a.native_archive, a.out)
    run([a.llvm_ar, 'r', a.out, obj])
    after = members(a.out)
    require(before.keys() == after.keys(), 'Invalid driver input or output: replace_native_winsys.py:44')
    require([k for k in before if before[k] != after[k]] == [(MEMBER, 0)], 'Invalid driver input or output: replace_native_winsys.py:45')
    require(sha(a.native_archive) == original_digest, 'Invalid driver input or output: replace_native_winsys.py:46')
    print(json.dumps(dict(schema='ps5-native-winsys-replacement-v1', mesa_commit=PIN,
                          original_native_archive_sha256=original_digest,
                          new_native_archive_sha256=sha(a.out),
                          replacement_object_sha256=sha(obj),
                          members=len(after), changed_members=[[MEMBER, 0]],
                          original_native_archive_modified=False,
                          platform_and_allocator_members_preserved=True,
                          deployment=False, CI=False), indent=2))


if __name__ == '__main__':
    main()
