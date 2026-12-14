#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually build a selectable shared PS5 driver profile from pristine inputs.

The profile selects driver/compiler mechanisms, never a model or application.
No deployment, console access, GPU execution or CI is performed.
"""
import argparse
import json
from pathlib import Path

from build_idle_marker import ARCHIVE_SHA, MEMBER, members, sha
from build_members import build

HERE = Path(__file__).resolve().parent
SNAPSHOT = '0001-ps5-validate-completion-snapshot.patch'
HALF = '0001-ps5-select-half-before-f32-conversion.patch'
LICM = '0001-ps5-hoist-loop-invariant-addressing.patch'
COMBINED = '0001-ps5-combine-half-select-late-licm.patch'
IDLE = '0001-ps5-skip-idle-marker-poll.patch'
FENCE_WAIT_PACING = '0001-ps5-pace-fence-wait-spin-and-micro-sleep.patch'
MID_SPLIT_GL2 = '0001-ps5-retain-mid-split-gl2-and-light-eop.patch'
COMPUTE_GL2 = '0001-ps5-elide-non-gfx-compute-cb-db-and-gl2-barriers.patch'
PROFILE_CACHE = '0001-ps5-isolate-persistent-cache-by-profile-id.patch'
DEFINES = ['RADV_PS5_EXPERIMENT_FP16_SELECT=1', 'RADV_PS5_EXPERIMENT_LATE_LICM=1']
PROFILES = {
    'control': ([SNAPSHOT], []),
    'mixed-fma': ([SNAPSHOT, HALF], DEFINES[:1]),
    'late-licm': ([SNAPSHOT, LICM], DEFINES[1:]),
    'combined': ([SNAPSHOT, COMBINED], DEFINES),
    'cumulative-idle': ([SNAPSHOT, IDLE, COMBINED], DEFINES),
    'cumulative-gl2-mid-split': ([SNAPSHOT, IDLE, COMBINED, MID_SPLIT_GL2], DEFINES),
    'cumulative-compute-gl2': ([SNAPSHOT, IDLE, COMBINED, MID_SPLIT_GL2, COMPUTE_GL2], DEFINES),
    'cumulative-compute-gl2-cache': (
        [SNAPSHOT, IDLE, COMBINED, MID_SPLIT_GL2, COMPUTE_GL2, PROFILE_CACHE],
        DEFINES,
    ),
    'cumulative-compute-gl2-cache-fastwait': (
        [SNAPSHOT, IDLE, FENCE_WAIT_PACING, COMBINED, MID_SPLIT_GL2, COMPUTE_GL2, PROFILE_CACHE],
        DEFINES,
    ),
}
PROFILE_EXTRA_MEMBERS = {
    'cumulative-gl2-mid-split': ('radv_queue.c.o', 'winsys_ps5_radv_ps5_cs.c.o'),
    'cumulative-compute-gl2': (
        'radv_queue.c.o',
        'winsys_ps5_radv_ps5_cs.c.o',
        'meta_radv_meta_buffer.c.o',
        'radv_cmd_buffer.c.o',
    ),
    'cumulative-compute-gl2-cache': (
        'radv_queue.c.o',
        'winsys_ps5_radv_ps5_cs.c.o',
        'meta_radv_meta_buffer.c.o',
        'radv_cmd_buffer.c.o',
        'disk_cache.c.o',
        'vk_pipeline_cache.c.o',
    ),
    'cumulative-compute-gl2-cache-fastwait': (
        'radv_queue.c.o',
        'winsys_ps5_radv_ps5_cs.c.o',
        'meta_radv_meta_buffer.c.o',
        'radv_cmd_buffer.c.o',
        'disk_cache.c.o',
        'vk_pipeline_cache.c.o',
    ),
}
PROFILE_CACHE_ISOLATION_PROFILES = frozenset({
    'cumulative-compute-gl2-cache',
    'cumulative-compute-gl2-cache-fastwait',
})


def expected_changed_members(profile: str, capture_isa: bool = False) -> list[str]:
    if profile not in PROFILES:
        raise KeyError(f'unknown profile: {profile}')
    changed_sources = [MEMBER]
    if profile != 'control':
        changed_sources.append('radv_shader.c.o')
    changed_sources.extend(PROFILE_EXTRA_MEMBERS.get(profile, ()))
    if capture_isa:
        changed_sources.append('radv_pipeline.c.o')
    return changed_sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'compile-commands', 'archive', 'original-reference', 'llvm-ar', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--expected-base-sha256', required=True)
    parser.add_argument('--profile', choices=PROFILES, required=True)
    parser.add_argument('--capture-isa', action='store_true')
    args = parser.parse_args()
    assert sha(args.archive) == args.expected_base_sha256
    assert sha(args.original_reference) == ARCHIVE_SHA
    original, before = members(args.original_reference), members(args.archive)
    assert len(before) == len(original) == 704
    changed_sources = expected_changed_members(args.profile, args.capture_isa)
    for name in changed_sources:
        assert (name, 1) not in before and before[(name, 0)] == original[(name, 0)]
    patches, defines = PROFILES[args.profile]
    args.patch = [HERE / 'patches' / name for name in patches]
    if args.capture_isa: args.patch.append(HERE / 'patches/0000-ps5-expose-executable-isa.patch')
    args.define = list(defines)
    build(args)
    manifest_path = args.out / 'manifest.private.json'
    manifest = json.loads(manifest_path.read_text())
    assert set(map(tuple, manifest['changed_members'])) == {(name, 0) for name in changed_sources}
    after = members(args.out / 'libvulkan_radeon.experimental.a')
    assert before.keys() == after.keys()
    assert all(before[key] == after[key] for key in before if key[0] not in changed_sources)
    manifest.update(profile=args.profile, model_or_application_specific_rules=False,
                    client_platform_allocator_members_preserved=True,
                    persistent_shader_and_pipeline_caches_must_be_disabled=True,
                    production_cache_identity_release_qualified=False,
                    profile_scoped_cache_isolation_supported=(
                        args.profile in PROFILE_CACHE_ISOLATION_PROFILES
                    ),
                    profile_selected_explicitly=True, capture_isa=args.capture_isa)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(profile=args.profile, archive_sha256=manifest['archive_sha256'],
                         changed_members=manifest['changed_members'], client_members_preserved=True,
                         cache_isolation_required=True, console_execution=False, CI=False)))


if __name__ == '__main__':
    main()
