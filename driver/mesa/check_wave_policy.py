#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU source-control-flow tests of pinned RADV per-shader wave/WGP policy."""
import argparse
from pathlib import Path
from host_nir import compile_and_run, source_function


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    source = args.mesa_source.resolve()
    shader = (source / 'src/amd/vulkan/radv_shader.c').read_text(encoding='utf-8')
    pipeline = (source / 'src/vulkan/runtime/vk_pipeline.c').read_text(encoding='utf-8')
    functions = source_function(pipeline, 'vk_set_subgroup_size')
    functions += source_function(shader, 'radv_should_use_wgp_mode')
    result = compile_and_run(args.host_build, args.out,
        (Path(__file__).parent / 'corpus/wave_policy.c').read_text(encoding='utf-8'), {'policy.h': functions},
        includes=[source / 'src/amd/common'])
    print(result.decode().strip())


if __name__ == '__main__':
    main()
