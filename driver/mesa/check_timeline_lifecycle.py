#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run unchanged complete timeline control flow with deterministic CPU services."""
import argparse
from pathlib import Path

from pc_fixture import ROOT, pinned, run


def main(args):
    relative = 'src/vulkan/runtime/vk_sync_timeline.c'
    source, notice = pinned(args.mesa_source, relative)
    # Preserve every production function through wait(), including real GC and destruction.
    body = source[source.index('static struct vk_sync_timeline *'):source.index('struct vk_sync_timeline_type\nvk_sync_timeline_get_type')]
    prefix = ROOT / 'driver/mesa/fixtures/pc_timeline_prefix.c'
    tests = ROOT / 'driver/mesa/fixtures/pc_timeline_tests.c'
    run(args, 'q10-timeline-lifecycle', notice + '\n' + prefix.read_text() + body + tests.read_text(),
        {'timeline': args.mesa_source / relative, 'prefix': prefix, 'tests': tests},
        {'actual_gc_install_wait_destruction': True, 'interleavings': 'Deterministic lock-drop service hooks; not OS/GPU scheduling',
         'original_intel_notice_preserved': True})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
