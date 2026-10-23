#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Actual barrier control/CP packets, plus conservative dependency proof prototype."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from build_checks import require
from check_transfer_routes import sources
from pc_dependencies import check_model
from pc_fixture import ROOT, composed, function, pinned, run


def main(args):
    model = check_model()
    child = subprocess.run([sys.executable, '-B', '-O', str(Path(__file__).resolve()), '--model-only'], capture_output=True,
                           text=True, timeout=60)
    require(child.returncode == 0 and json.loads(child.stdout) == model, child.stderr or 'Model differs under -O')
    body, inputs, flags = sources(args)
    # Use real Vulkan and flush-bit definitions instead of T01's route-only labels.
    body = re.sub(r'^#define (?:VK_\w+|RADV_CMD_FLAG_\w+).*\n', '', body, flags=re.M)
    body = body.replace('typedef unsigned VkAddressCopyFlagsKHR;', '')
    body = body.replace('static void radv_emit_cache_flush(struct radv_cmd_buffer *c) {service.cache_flush++;c->state.flush_bits=0;}',
                        'void radv_emit_cache_flush(struct radv_cmd_buffer *c);')
    body = body.replace('struct radv_cmd_stream *cs;\n struct {struct {unsigned flags;} *pool;} vk;',
                        'struct radv_cmd_stream *cs;\n unsigned active_query_flush_bits,gfx9_fence_idx;bool pending_reset_query;uint64_t gfx9_fence_va,gfx9_eop_bug_va;\n struct {struct {unsigned flags;} *pool;} vk;')
    body = body.replace('uint32_t flush_bits;bool dma_is_busy;',
                        'uint32_t flush_bits,sqtt_flush_bits;bool dma_is_busy,rb_noncoherent_dirty;struct {bool active;} render;struct {bool inside_meta_op;} meta;')
    rel = 'src/amd/vulkan/radv_cmd_buffer.c'
    cmd, notice = pinned(args.mesa_source, rel)
    hdr_rel = 'src/amd/vulkan/radv_cmd_buffer.h'
    header, header_notice = pinned(args.mesa_source, hdr_rel)
    start = header.index('enum radv_cmd_flush_bits {')
    flush_enum = header[start:header.index('\n};', start) + 3]
    body = '#include <vulkan/vulkan_core.h>\n' + header_notice + '\n' + flush_enum + '\n' + body
    # Declarations are needed by actual CP preparation, before their later definitions.
    extra = ROOT / 'driver/mesa/fixtures/pc_dependency_services.c'
    insert = body.index('/* Set this if the source data') if '/* Set this if the source data' in body else -1
    require(insert > 0, 'CP definition boundary changed')
    body = body[:insert] + extra.read_text() + body[insert:]
    body += notice + '\n' + ''.join(function(cmd, name) for name in
                                   ['radv_stage_flush', 'radv_cp_dma_wait_for_stages', 'radv_emit_cache_flush', 'radv_barrier'])
    cs_rel = 'src/amd/vulkan/winsys/ps5/radv_ps5_cs.c'
    cs, cs_notice = composed(args.composed_source, cs_rel)
    body += cs_notice + '\n#define RADV_PS5_COMPLETION_EVENT 20u\n#define RADV_PS5_COMPLETION_GCR 0x30cu\n'
    body += function(cs, 'radv_ps5_completion_words')
    tests = ROOT / 'driver/mesa/fixtures/pc_dependency_tests.c'
    inputs.update({'command_buffer': args.mesa_source / rel, 'flush_enum': args.mesa_source / hdr_rel,
                   'composed_cs': args.composed_source / cs_rel, 'services': extra, 'tests': tests,
                   'model': ROOT / 'driver/mesa/pc_dependencies.py',
                   'vulkan_core': args.mesa_source / 'include/vulkan/vulkan_core.h'})
    flags += ['-I', str(args.mesa_source / 'include')]
    run(args, 't04-dependencies', body + tests.read_text(), inputs,
        {'dependency_model_normal_and_optimized': model,
         'service_boundary': 'Access-flush classification, cache backend, gang/image services are controlled doubles',
         'actual_barrier_control_and_CP_completion_packets': True,
         'admission': 'Existing bitmask and busy-state mechanisms already deduplicate inspected paths; no additional runtime elision'},
        compiler_flags=flags)


if __name__ == '__main__':
    if sys.argv[1:] == ['--model-only']:
        print(json.dumps(check_model()))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ['mesa-source', 'composed-source', 'register-headers', 'clang', 'out']:
            parser.add_argument('--' + name, type=Path, required=True)
        main(parser.parse_args())
