#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Shared manual PC fixture support; never invokes a driver or console."""
import hashlib
import json
from pathlib import Path
import subprocess

from build_checks import require
from check_timeline_reuse import extract_function

ROOT = Path(__file__).resolve().parents[2]
PIN = '1ba9874f478657ccf6da72ce55f0260164cc0bd0'
CONTROL = '197d11e11c34ccb47d018455af71cdabd6c7c57f'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pinned(root, relative):
    path = root / relative
    text = path.read_text(encoding='utf-8')
    blob = subprocess.run(['git', '-C', str(root), 'show', PIN + ':' + relative], capture_output=True)
    require(blob.returncode == 0 and blob.stdout.decode().replace('\r\n', '\n') == text,
            'Source differs from the pinned Mesa blob: ' + relative)
    require(text.startswith('/*') and '*/' in text, 'Original source notice missing')
    return text, text[:text.index('*/') + 2]


def function(text, name):
    import re
    match = re.search(r'(?:static(?: inline)? )?[\w *]+\n' + re.escape(name) + r'\(', text)
    require(match is not None, 'Missing actual function: ' + name)
    return extract_function(text, match.group())


def composed(root, relative):
    """Admit only the already recorded immutable vector/H3 composition."""
    record = json.loads((ROOT / 'docs/experiments/combined-source-cpu-checks-20261023.json').read_text())
    expected = record['selected_source_sha256'].get(relative)
    path = root / relative
    require(expected and digest(path) == expected, 'Composed source hash mismatch: ' + relative)
    text = path.read_text(encoding='utf-8')
    return text, text[:text.index('*/') + 2]


def run(args, name, fixture_text, inputs, extra=None, compiler_flags=()):
    out = args.out.resolve()
    require(out.is_relative_to(ROOT / '.local') and not out.exists(), 'Use a fresh private .local output')
    require(args.clang.is_file(), 'Host compiler is missing')
    out.mkdir(parents=True)
    fixture = out / (name + '.c')
    fixture.write_text(fixture_text, encoding='utf-8', newline='\n')
    runs = {}
    for mode, flags in [('optimized', []), ('undefined', ['-fsanitize=undefined', '-fno-sanitize-recover=all'])]:
        exe = out / (name + '-' + mode + '.exe')
        command = [str(args.clang), '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror',
                   '-Wno-unused-parameter'] + flags + list(compiler_flags) + [str(fixture), '-o', str(exe)]
        compiled = subprocess.run(command, capture_output=True, timeout=60)
        (out / (mode + '-command.private.json')).write_text(json.dumps(command, indent=2) + '\n')
        (out / (mode + '-compile.private.log')).write_bytes(compiled.stdout + compiled.stderr)
        require(compiled.returncode == 0, compiled.stderr.decode(errors='replace')[-6000:])
        executed = subprocess.run([str(exe)], capture_output=True, timeout=60)
        (out / (mode + '-run.private.log')).write_bytes(executed.stdout + executed.stderr)
        require(executed.returncode == 0, executed.stderr.decode(errors='replace')[-6000:])
        runs[mode] = json.loads(executed.stdout)
    require(runs['optimized'] == runs['undefined'], 'Ordinary and UBSan results differ')
    record = dict(schema='ps5-pc-next-' + name + '-v1', common_control=CONTROL, mesa_pin=PIN,
                  inputs={label: digest(path) for label, path in inputs.items()}, fixture_sha256=digest(fixture),
                  compiler_sha256=digest(args.clang), runs=runs, runtime_patch=False,
                  console_execution=False, application_relinked=False, driver_library_loaded=False,
                  network=False, CI=False, persistent_caches_enabled=False)
    if extra:
        record.update(extra)
    (out / 'result.private.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record))
    return record
