#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compose the qualified idle-completion object with an exact client archive.

Manual local preparation only. Retain client platform/allocator members and
the existing compiler. No deployment, GPU execution, workflow or CI access.
"""
import argparse
from build_checks import require, atomic_directory_output, atomic_file_output
import json
from pathlib import Path
import shutil

from build_idle_marker import MEMBER, PIN, members, run, sha

ROOT = Path(__file__).resolve().parents[2]


def checked_build(directory):
    value = json.loads((directory / 'manifest.private.json').read_text())
    require(value['mesa_commit'] == PIN and value['source_checkout_modified'] is False, 'Invalid driver input or output: compose_cumulative.py:20')
    require(value['changed_members'] == [[MEMBER, 0]], 'Invalid driver input or output: compose_cumulative.py:21')
    archive = directory / 'libvulkan_radeon.idle-marker.a'
    require(sha(archive) == value['candidate_archive_sha256'], 'Invalid driver input or output: compose_cumulative.py:23')
    return value, members(archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['base-archive', 'control-driver-build', 'candidate-driver-build', 'llvm-ar', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--expected-base-sha256', required=True)
    args = parser.parse_args()
    prepare(args)


@atomic_directory_output
def prepare(args):
    out = args.out.resolve()
    require(out.is_relative_to(ROOT) and out != ROOT and (not out.exists()), 'Invalid driver input or output: compose_cumulative.py:34')
    require(sha(args.base_archive) == args.expected_base_sha256, 'Invalid driver input or output: compose_cumulative.py:35')
    control, control_members = checked_build(args.control_driver_build)
    candidate, candidate_members = checked_build(args.candidate_driver_build)
    require(control_members.keys() == candidate_members.keys(), 'Invalid driver input or output: compose_cumulative.py:38')
    require([k for k in control_members if control_members[k] != candidate_members[k]] == [(MEMBER, 0)], 'Invalid driver input or output: compose_cumulative.py:39')
    require([p['name'] for p in control['patches']] == ['0001-ps5-validate-completion-snapshot.patch'], 'Invalid driver input or output: compose_cumulative.py:40')
    require([p['name'] for p in candidate['patches']] == ['0001-ps5-validate-completion-snapshot.patch', '0001-ps5-skip-idle-marker-poll.patch'], 'Invalid driver input or output: compose_cumulative.py:41')
    require(control['patches'][0] == candidate['patches'][0], 'Invalid driver input or output: compose_cumulative.py:43')
    before = members(args.base_archive)
    require(len(before) == 704, 'Invalid driver input or output: compose_cumulative.py:45')
    native_only = set(before) - set(control_members)
    generic_only = set(control_members) - set(before)
    require(not native_only and (not generic_only) or (native_only == {('radv_ps5_platform_native.o', 0)} and generic_only == {('winsys_ps5_radv_ps5_platform.c.o', 0)}), 'Invalid driver input or output: compose_cumulative.py:48')
    require(before[MEMBER, 0] == control_members[MEMBER, 0], 'Invalid driver input or output: compose_cumulative.py:51')
    donor = args.candidate_driver_build / MEMBER
    require(sha(donor) == candidate_members[MEMBER, 0], 'Invalid driver input or output: compose_cumulative.py:53')
    out.mkdir(parents=True)
    archive = out / 'libvulkan_radeon.composed.a'
    shutil.copyfile(args.base_archive, archive)
    run([args.llvm_ar, 'r', archive, donor])
    after = members(archive)
    require(before.keys() == after.keys(), 'Invalid driver input or output: compose_cumulative.py:59')
    require([k for k in before if before[k] != after[k]] == [(MEMBER, 0)], 'Invalid driver input or output: compose_cumulative.py:60')
    require(after[MEMBER, 0] == candidate_members[MEMBER, 0], 'Invalid driver input or output: compose_cumulative.py:61')
    require(sha(args.base_archive) == args.expected_base_sha256, 'Invalid driver input or output: compose_cumulative.py:62')
    value = dict(schema='ps5-cumulative-idle-composition-v1', mesa_commit=PIN,
                 base_archive_sha256=args.expected_base_sha256, candidate_archive_sha256=sha(archive),
                 donor_control_archive_sha256=control['candidate_archive_sha256'],
                 donor_candidate_archive_sha256=candidate['candidate_archive_sha256'],
                 replacement_object_sha256=sha(donor), members_compared=len(before),
                 changed_members=[[MEMBER, 0]], compiler_members_unchanged=True,
                 native_platform_member_name_preserved=bool(native_only),
                 client_platform_allocator_members_preserved=True, original_archive_modified=False,
                 idle_completion_speed_path_enabled=True, production_adopted=False, CI=False)
    (out / 'manifest.private.json').write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(value, indent=2))


if __name__ == '__main__':
    main()
