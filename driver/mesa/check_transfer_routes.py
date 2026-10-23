#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Actual RADV buffer route and CP-DMA packet boundary fixtures; no GPU use."""
import argparse
from pathlib import Path
from pc_fixture import ROOT, pinned, function, run


def sources(args):
    meta_rel = 'src/amd/vulkan/meta/radv_meta_buffer.c'
    cp_rel = 'src/amd/vulkan/radv_cp_dma.c'
    meta, meta_notice = pinned(args.mesa_source, meta_rel)
    cp, cp_notice = pinned(args.mesa_source, cp_rel)
    physical_rel = 'src/amd/vulkan/radv_physical_device.c'
    physical, physical_notice = pinned(args.mesa_source, physical_rel)
    constants, _ = pinned(args.mesa_source, 'src/amd/vulkan/radv_constants.h')
    defines = '\n'.join(line for line in constants.splitlines() if line.startswith('#define RADV_BUFFER_') and 'THRESHOLD' in line)
    cp_defines = cp[cp.index('#define CP_DMA_SYNC'):cp.index('/* The max number')]
    cp_names = ['cp_dma_max_byte_count', 'radv_cs_emit_cp_dma', 'radv_emit_cp_dma', 'radv_cp_dma_prepare',
                'radv_cp_dma_realign_engine', 'radv_cp_dma_copy_memory', 'radv_cp_dma_fill_memory', 'radv_cp_dma_wait_for_idle']
    meta_names = ['radv_is_copy_memory_4B_aligned', 'radv_prefer_compute_or_cp_dma', 'radv_is_compute_required',
                  'radv_fill_memory_internal', 'radv_copy_memory', 'radv_update_memory_cp', 'radv_update_memory']
    prefix = ROOT / 'driver/mesa/fixtures/pc_transfer_prefix.c'
    body = meta_notice + '\n' + cp_notice + '\n' + physical_notice + '\n' + prefix.read_text() + defines + '\n' + cp_defines
    body += ''.join(function(cp, name) for name in cp_names)
    body += ''.join(function(meta, name) for name in meta_names)
    body += function(physical, 'radv_transfer_queue_enabled')
    inputs = {'meta': args.mesa_source / meta_rel, 'cp_dma': args.mesa_source / cp_rel,
              'constants': args.mesa_source / 'src/amd/vulkan/radv_constants.h', 'prefix': prefix,
              'physical': args.mesa_source / physical_rel}
    for name in ['amdgfxregs.h', 'amd_cp_packets_gfx11.h', 'amd_cp_packets_gfx12.h']:
        inputs[name] = args.register_headers / name
    for name in ['sid.h', 'amd_family.h']:
        inputs[name] = args.mesa_source / 'src/amd/common' / name
    flags = ['-I', str(args.mesa_source / 'src/amd/common'), '-I', str(args.register_headers)]
    return body, inputs, flags


def main(args):
    body, inputs, flags = sources(args)
    tests = ROOT / 'driver/mesa/fixtures/pc_transfer_tests.c'
    inputs['tests'] = tests
    run(args, 't01-transfer-routes', body + tests.read_text(), inputs,
        {'actual_functions': 16, 'packet_fields': 'Original AMD generated headers; packet words decoded independently',
         'thresholds_changed': False, 'SDMA_profile_exposed': False}, compiler_flags=flags)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'register-headers', 'clang', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
