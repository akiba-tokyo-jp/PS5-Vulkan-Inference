#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Apply optional shader patches and cross-compile one TU without linking/loading."""
import argparse
import json
from pathlib import Path
import subprocess
from build_checks import require
from build_idle_marker import PIN, ROOT, windows_argv
from make_compiler_patch import REL, original


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('mesa-source', 'compile-commands', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--patch', type=Path, action='append', required=True)
    p.add_argument('--define', action='append', default=[])
    args = p.parse_args()
    out = args.out.resolve()
    require(out.is_relative_to(ROOT) and not out.exists(), 'Fresh repository output required')
    source = out / 'source' / REL
    source.parent.mkdir(parents=True)
    source.write_text(original(args.mesa_source), encoding='utf-8', newline='\n')
    for patch in args.patch:
        command = ['git', 'apply', '--directory', (out / 'source').relative_to(ROOT).as_posix(), str(patch.resolve())]
        subprocess.run(command[:2] + ['--check'] + command[2:], cwd=ROOT, check=True, capture_output=True)
        subprocess.run(command, cwd=ROOT, check=True, capture_output=True)
    entries = json.loads(args.compile_commands.read_text(encoding='utf-8'))
    matching = [e for e in entries if e['file'].replace('\\', '/').endswith('/' + REL)]
    require(len(matching) == 1, 'Expected one configured shader TU')
    entry = matching[0]
    command = windows_argv(entry['command'])
    require('--target=x86_64-sie-ps5' in command, 'Expected PS5 cross compiler target')
    for flag, value in [('-c', source), ('-o', out / 'shader.o'), ('-MF', out / 'shader.d')]:
        command[command.index(flag) + 1] = str(value)
    command += ['-I' + str((args.mesa_source / REL).parent)]
    for define in args.define:
        require(define.startswith('RADV_PS5_EXPERIMENT_') and define.endswith('=1'), 'Invalid experiment define')
        command += ['-D' + define]
    process = subprocess.run(command, cwd=entry['directory'], capture_output=True)
    (out / 'compile.private.log').write_bytes(process.stdout + process.stderr)
    require(process.returncode == 0, process.stderr.decode('utf-8', 'replace')[-5000:])
    print(json.dumps(dict(mesa_commit=PIN, compiled=True, linked=False, native_execution=False,
                          patch_count=len(args.patch), defines=args.define)))


if __name__ == '__main__':
    main()
