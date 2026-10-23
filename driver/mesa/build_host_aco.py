#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually build CPU-only ACO objects from pinned sources; no build graph/GPU."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess

from build_checks import require
from build_idle_marker import windows_argv, sha, PIN
from host_nir import source_function


def build(args):
    source, out = args.mesa_source.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    require(subprocess.run(['git', '-C', str(source), 'rev-parse', 'HEAD'], check=True,
                           capture_output=True, text=True).stdout.strip() == PIN, 'Wrong Mesa pin')
    require(not subprocess.run(['git', '-C', str(source), 'status', '--porcelain'], check=True,
                               capture_output=True).stdout.strip(), 'Pinned Mesa must be clean')
    generated_headers = {str(path): sha(path) for root in [args.host_build, args.native_build]
                         for path in sorted(root.rglob('*.h'))}
    header_identity = hashlib.sha256(json.dumps(generated_headers, sort_keys=True).encode()).hexdigest()
    entries = json.loads((args.host_build / 'compile_commands.json').read_text(encoding='utf-8'))
    base_c = next(e for e in entries if e['file'].endswith('nir_opt_phi_precision.c'))
    meson = (source / 'src/amd/compiler/meson.build').read_text(encoding='utf-8')
    block = meson[meson.index('libaco_files = files('):meson.index('cpp_args_aco =')]
    sources = [source / 'src/amd/compiler' / name for name in re.findall(r"'([^']+\.cpp)'", block)]
    sources += [args.native_build / 'src/amd/compiler/aco_opcodes.cpp']
    sources += [source / 'src/amd/common' / name for name in
                ['ac_shader_util.c', 'ac_shader_args.c', 'amd_family.c', 'ac_descriptors.c', 'ac_formats.c']]
    sources += [args.native_build / 'src/amd/common/gfx10_format_table.c']
    compiler_info = out / 'pinned_compiler_info.c'
    compiler_info.write_text('#include "ac_gpu_info.h"\n#include "ac_linux_drm.h"\n#include "util/u_math.h"\n' +
        source_function((source / 'src/amd/common/ac_gpu_info.c').read_text(encoding='utf-8'), 'ac_fill_compiler_info'), encoding='utf-8')
    sources += [compiler_info]
    includes = [source / 'src/amd', source / 'src/amd/compiler', source / 'src/amd/common',
                source / 'src/amd/common/llvm', source / 'src/amd/common/nir', source / 'src/amd/addrlib',
                args.native_build / 'src/amd/compiler', args.native_build / 'src/amd/common']
    def compile_one(src):
        entry = base_c
        command = windows_argv(entry['command'])
        if src.suffix == '.cpp':
            command[0] = str(Path(command[0]).with_name('clang++.exe'))
            command = ['-std=c++17' if x == '-std=c11' else x for x in command]
            command = [x for x in command if x != '-Werror=missing-prototypes']
            # libc++ does not provide an incidental <algorithm> include used by
            # this pin's aco_util.h. Keep this host compatibility input explicit.
            command += ['-include', 'algorithm']
        obj = out / (src.stem + '.obj')
        digest = out / (src.stem + '.inputs.json')
        for flag, value in [('-c', src), ('-o', obj), ('-MF', out / (src.stem + '.d'))]:
            command[command.index(flag) + 1] = str(value)
        command = [x for x in command if not x.startswith('-O') and not x.startswith('-DAMD_LLVM_AVAILABLE')]
        command += ['-O0', '-DAMD_LLVM_AVAILABLE=0', '-DAMD_NO_DRM=1', '-UNDEBUG']
        command += ['-I' + str(path) for path in includes]
        if 'common/amdgfxregs.h' in src.read_text(encoding='utf-8'):
            command += ['-I' + str(args.native_build / 'src/amd')]
        identity = dict(source_sha256=sha(src), command=command, generated_headers_sha256=header_identity)
        if obj.exists() and digest.exists() and json.loads(digest.read_text()) == identity:
            return dict(source=src.name, reused=True)
        process = subprocess.run(command, cwd=entry['directory'], capture_output=True)
        (out / (src.stem + '.private.log')).write_bytes(process.stdout + process.stderr)
        if process.returncode:
            return dict(source=src.name, error=process.stderr.decode('utf-8', 'replace')[-1800:])
        digest.write_text(json.dumps(identity))
        return dict(source=src.name, compiled=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(compile_one, sources))
    (out / 'build.private.json').write_text(json.dumps(dict(mesa_commit=PIN, results=results,
        cpu_only=True, native_execution=False, optimization='O0', CI=False), indent=2))
    errors = [r for r in results if 'error' in r]
    print(json.dumps(dict(compiled_or_reused=len(results)-len(errors), errors=errors)))
    require(not errors, 'Host ACO compilation failed; inspect per-source private logs')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['mesa-source', 'host-build', 'native-build', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--jobs', type=int, default=3)
    build(p.parse_args())
