#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Preserve a client's native platform/allocator while replacing PS5 winsys.

Manual local archive preparation only. No deployment, application launch or CI.
"""
import argparse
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
    assert not a.out.exists() and a.out.parent.is_dir()
    assert sha(a.original_reference) == ARCHIVE_SHA
    reference = members(a.original_reference)
    before = members(a.native_archive)
    assert len(reference) == len(before) == 704
    assert before[(MEMBER, 0)] == reference[(MEMBER, 0)] and (MEMBER, 1) not in before
    manifest = json.loads((a.driver_build/'manifest.private.json').read_text(encoding='utf-8'))
    assert manifest['mesa_commit'] == PIN and manifest['source_checkout_modified'] is False
    assert manifest['changed_members'] == [[MEMBER, 0]]
    archive = a.driver_build/'libvulkan_radeon.idle-marker.a'
    assert sha(archive) == manifest['candidate_archive_sha256']
    changed = members(archive)
    assert changed.keys() == reference.keys()
    assert [k for k in reference if reference[k] != changed[k]] == [(MEMBER, 0)]
    obj = a.driver_build/MEMBER
    assert sha(obj) == changed[(MEMBER, 0)]
    assert any(x['name'] == '0001-ps5-validate-completion-snapshot.patch' for x in manifest['patches'])
    original_digest = sha(a.native_archive)
    shutil.copyfile(a.native_archive, a.out)
    run([a.llvm_ar, 'r', a.out, obj])
    after = members(a.out)
    assert before.keys() == after.keys()
    assert [k for k in before if before[k] != after[k]] == [(MEMBER, 0)]
    assert sha(a.native_archive) == original_digest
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
