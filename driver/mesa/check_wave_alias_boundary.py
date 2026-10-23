#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bound the complete chooser's pNext alias behavior by compiler and TU layout."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import BuildInputError, require
from build_idle_marker import sha, windows_argv
from host_nir import compile_and_run, pinned_text, source_function


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('mesa-source', 'host-build', 'native-build', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--compiler', type=Path, action='append', required=True)
    p.add_argument('--optimization', choices=['O2', 'O3'], default='O2')
    args = p.parse_args()
    require(not args.out.exists(), 'Boundary matrix requires a fresh output')
    args.out.mkdir(parents=True)
    source, native = args.mesa_source.resolve(), args.native_build.resolve()
    pipeline = pinned_text(source, 'src/vulkan/runtime/vk_pipeline.c')
    shader = pinned_text(source, 'src/amd/vulkan/radv_shader.c')
    vk = source_function(pipeline, 'get_required_subgroup_size') + source_function(pipeline, 'vk_set_subgroup_size')
    chooser = source_function(shader, 'radv_shader_choose_subgroup_size')
    fixture = (Path(__file__).parent / 'corpus/full_wave_chooser.c').read_text()
    includes = [source / 'src/amd/common', source / 'src/amd/common/nir', source / 'src/amd/compiler',
        source / 'src/amd/vulkan', source / 'src/vulkan/runtime', source / 'src/vulkan/util',
        source / 'src/compiler/spirv', native / 'src/amd', native / 'src/amd/common',
        native / 'src/amd/compiler', native / 'src/amd/vulkan', native / 'src/vulkan/runtime', native / 'src/vulkan/util']
    entries = json.loads((native / 'compile_commands.json').read_text())
    production = next(e for e in entries if e['file'].replace('\\', '/').endswith('/radv_shader.c'))
    flags = windows_argv(production['command'])
    production_flags = dict(no_strict_alias_flag='-fno-strict-aliasing' in flags,
                            has_lto=any(x.startswith('-flto') for x in flags),
                            optimization=[x for x in flags if x.startswith('-O')])
    rows = []
    for number, compiler in enumerate(args.compiler):
        version = subprocess.check_output([str(compiler), '--version'], text=True).splitlines()[0]
        for split in (False, True):
            for strict in (True, False):
                out = args.out / ('compiler%d-%s-%s' % (number, 'split' if split else 'single', 'strict' if strict else 'noalias'))
                row = dict(compiler_sha256=sha(compiler), compiler_version=version, split_translation_units=split,
                           optimization=args.optimization, strict_aliasing=strict, lto=False)
                extra = {'vk_policy.c': '#include "nir/nir.h"\n#include "vk_util.h"\n' +
                    'void vk_set_subgroup_size(nir_shader *, uint32_t, uint32_t, uint32_t, uint32_t, const void *, bool, bool);\n' + vk} if split else {}
                try:
                    output = compile_and_run(args.host_build, out, fixture,
                        {'chooser.h': chooser if split else vk + chooser}, includes=includes,
                        cflags=['-' + args.optimization, '-fstrict-aliasing' if strict else '-fno-strict-aliasing'],
                        extra_sources=extra, compiler=compiler)
                    row.update(passed=True, checks=json.loads(output))
                except BuildInputError:
                    log = out / 'run.private.log'
                    require(log.exists(), 'Boundary arm failed before actual chooser execution: ' + str(out))
                    diagnostic = log.read_text()
                    require('check failed' in diagnostic, 'Unexpected runtime failure: ' + diagnostic)
                    row.update(passed=False, diagnostic=diagnostic.strip())
                require(row['passed'] or (not split and strict), 'Production-like split TU or non-strict control failed')
                rows.append(row)
    result = dict(schema='ps5-chooser-alias-boundary-v1', production_flags=production_flags, records=rows,
                  native_execution=False, PS5_access=False, CI=False)
    (args.out / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(arms=len(rows), passed=sum(r['passed'] for r in rows),
        split_strict_all_pass=all(r['passed'] for r in rows if r['split_translation_units'] and r['strict_aliasing']),
        production_flags=production_flags)))


if __name__ == '__main__':
    main()
