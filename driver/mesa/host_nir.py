#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile and run a focused CPU-only NIR fixture using existing host inputs."""
import json
from pathlib import Path
import re
import subprocess

from build_checks import require
from build_idle_marker import windows_argv, PIN


def compile_and_run(host_build, out, source, headers=None, extra_objects=(), cpp=False, includes=(), cflags=(), extra_sources=None, compiler=None):
    """Read configured commands without invoking Ninja, a GPU, or a build graph."""
    host_build, out = Path(host_build).resolve(), Path(out).resolve()
    require(not out.exists(), 'Host fixture output must be a fresh directory')
    out.mkdir(parents=True)
    source_file = out / ('test.cpp' if cpp else 'test.c')
    source_file.write_text(source, encoding='utf-8')
    for name, contents in (headers or {}).items():
        require(Path(name).name == name, 'Fixture header must be a single file name')
        (out / name).write_text(contents, encoding='utf-8')
    entries = json.loads((host_build / 'compile_commands.json').read_text(encoding='utf-8'))
    matching = [entry for entry in entries if entry['file'].endswith('nir_opt_phi_precision.c')]
    require(len(matching) == 1, 'Expected one configured host NIR compile command')
    entry = matching[0]
    command = windows_argv(entry['command'])
    link_compiler = str(Path(command[0]).with_name('clang++.exe'))
    if compiler is not None:
        command[0] = str(Path(compiler).resolve())
    if cpp:
        command[0] = str(Path(command[0]).with_name('clang++.exe'))
        command = ['-std=c++17' if x == '-std=c11' else x for x in command if x != '-Werror=missing-prototypes']
        command += ['-include', 'algorithm']
    for flag, path in [('-o', out / 'test.obj'), ('-MF', out / 'test.d'), ('-c', source_file)]:
        require(flag in command, 'Missing configured compiler flag: ' + flag)
        command[command.index(flag) + 1] = str(path)
    command += ['-I' + str(out), '-UNDEBUG']
    command += ['-I' + str(Path(path).resolve()) for path in includes]
    command += list(cflags)
    _run(command, entry['directory'], out / 'compile.private.log')
    local_objects = []
    for name, contents in (extra_sources or {}).items():
        require(Path(name).name == name and Path(name).suffix == '.c', 'Extra CPU source must be a single C filename')
        path, obj = out / name, out / (name + '.obj')
        path.write_text(contents, encoding='utf-8')
        extra = command.copy()
        for flag, value in [('-c', path), ('-o', obj), ('-MF', out / (name + '.d'))]:
            extra[extra.index(flag) + 1] = str(value)
        _run(extra, entry['directory'], out / (name + '.compile.private.log'))
        local_objects.append(str(obj))
    ninja = (host_build / 'build.ninja').read_text(encoding='utf-8')
    block = re.search(r'^build src/compiler/clc/mesa_clc\.exe:.*(?:\n [^\n]*)*', ninja, re.M)
    require(block is not None, 'Missing configured host link inputs')
    arguments = re.search(r'^ LINK_ARGS = (.*)$', block[0], re.M)
    require(arguments is not None, 'Missing host link arguments')
    args = arguments[1].replace('$:', ':').replace('$$', '$')
    link = [link_compiler, '-Wl,--gc-sections', '-o', str(out / 'test.exe'),
            str(out / 'test.obj'), *local_objects, *map(str, extra_objects), *windows_argv(args)]
    _run(link, host_build, out / 'link.private.log')
    result = _run([str(out / 'test.exe')], host_build, out / 'run.private.log')
    (out / 'result.txt').write_bytes(result)
    return result


def _run(command, cwd, log):
    process = subprocess.run(command, cwd=cwd, capture_output=True)
    log.write_bytes(process.stdout + process.stderr)
    require(process.returncode == 0,
            str(log.name) + ' (exit ' + str(process.returncode) + '): ' +
            (process.stdout + process.stderr).decode('utf-8', 'replace')[-5000:])
    return process.stdout


def extract_function(source, name):
    text = Path(source).read_text(encoding='utf-8')
    start = text.index('static bool\n' + name + '(')
    end = text.index('\n#endif', start)
    return text[start:end]


def source_function(text, name):
    """Extract one pinned C/C++ definition verbatim, including its signature."""
    match = re.search(r'^(?:static )?[^\n{};]+\n' + re.escape(name) + r'\(', text, re.M)
    require(match is not None, 'Missing pinned function: ' + name)
    opening = text.index('{', match.start())
    depth = 1
    at = opening + 1
    while depth:
        require(at < len(text), 'Unterminated pinned function')
        depth += (text[at] == '{') - (text[at] == '}')
        at += 1
    return text[match.start():at] + '\n'


def pinned_text(source, relative):
    """Read a selected source only when its bytes still match the declared pin."""
    process = subprocess.run(['git', '-C', str(source), 'show', PIN + ':' + relative],
                             check=True, capture_output=True)
    expected = process.stdout.replace(b'\r\n', b'\n')
    actual = (Path(source) / relative).read_bytes().replace(b'\r\n', b'\n')
    require(actual == expected, 'Inspected source differs from the pin: ' + relative)
    return expected.decode('utf-8')
