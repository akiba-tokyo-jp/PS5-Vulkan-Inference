#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Execute the complete pinned RADV subgroup chooser with real RADV/NIR types."""
import argparse
from pathlib import Path
from host_nir import compile_and_run, source_function, pinned_text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mesa-source', 'host-build', 'native-build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    source, native = args.mesa_source.resolve(), args.native_build.resolve()
    pipeline = pinned_text(source, 'src/vulkan/runtime/vk_pipeline.c')
    shader = pinned_text(source, 'src/amd/vulkan/radv_shader.c')
    functions = source_function(pipeline, 'get_required_subgroup_size')
    functions += source_function(pipeline, 'vk_set_subgroup_size')
    functions += source_function(shader, 'radv_shader_choose_subgroup_size')
    includes = [source / 'src/amd/common', source / 'src/amd/common/nir',
                source / 'src/amd/compiler', source / 'src/amd/vulkan',
                source / 'src/vulkan/runtime', source / 'src/vulkan/util',
                source / 'src/compiler/spirv', native / 'src/amd',
                native / 'src/amd/common', native / 'src/amd/compiler',
                native / 'src/amd/vulkan', native / 'src/vulkan/runtime',
                native / 'src/vulkan/util']
    print(compile_and_run(args.host_build, args.out,
          (Path(__file__).parent / 'corpus/full_wave_chooser.c').read_text(),
          {'chooser.h': functions}, includes=includes, cflags=['-fno-strict-aliasing']).decode().strip())


if __name__ == '__main__':
    main()
