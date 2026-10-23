#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually rebuild selected pinned Mesa archive members without deployment."""
import argparse
from build_checks import require, atomic_directory_output, atomic_file_output
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from build_idle_marker import PIN, ROOT, members, run, sha, windows_argv


@atomic_directory_output
def build(args):
    source, out = args.mesa_source.resolve(), args.out.resolve()
    require(out.is_relative_to(ROOT) and out != ROOT and (not out.exists()), 'Invalid driver input or output: build_members.py:17')
    require(run(['git', '-C', source, 'rev-parse', 'HEAD']).decode().strip() == PIN, 'Invalid driver input or output: build_members.py:18')
    patches = [p.resolve() for p in args.patch]
    paths = set()
    for patch in patches:
        text = patch.read_text(encoding='utf-8')
        pairs = re.findall(r'^--- a/(\S+)\n\+\+\+ b/(\S+)\n', text, re.M)
        require(pairs and all((a == b for a, b in pairs)), 'Invalid driver input or output: build_members.py:24')
        for a, _ in pairs:
            p = Path(a)
            require(not p.is_absolute() and '..' not in p.parts and a.startswith('src/amd/'), 'Invalid driver input or output: build_members.py:27')
            paths.add(a)
    entries = json.loads(args.compile_commands.read_text(encoding='utf-8'))
    before = members(args.archive)
    out.mkdir(parents=True)
    work = out / 'source'
    source_hashes = {}
    for rel in paths:
        original = run(['git', '-C', source, 'show', PIN + ':' + rel])
        require((source / rel).read_bytes().replace(b'\r\n', b'\n') == original.replace(b'\r\n', b'\n'), 'Invalid driver input or output: build_members.py:36')
        target = work / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original)
        source_hashes[rel] = hashlib.sha256(original).hexdigest()
    for patch in patches:
        cmd = ['git', 'apply', '--directory', work.relative_to(ROOT).as_posix(), patch]
        run(cmd[:2] + ['--check'] + cmd[2:], ROOT)
        run(cmd, ROOT)
    objects = []
    commands = []
    for rel in sorted(paths):
        entry, = [e for e in entries if e['file'].replace('\\', '/').endswith(rel)]
        command = windows_argv(entry['command'])
        require('--target=x86_64-sie-ps5' in command and '-DNDEBUG' in command, 'Invalid driver input or output: build_members.py:50')
        name = Path(command[command.index('-o') + 1].replace('\\', '/')).name
        require((name, 0) in before and (name, 1) not in before, 'Invalid driver input or output: build_members.py:52')
        obj = out / name
        command[command.index('-o') + 1] = str(obj)
        command[command.index('-MF') + 1] = str(out / (name + '.d'))
        command[command.index('-c') + 1] = str(work / rel)
        command += ['-I' + str((source / rel).parent)]
        for define in args.define:
            require(re.fullmatch('RADV_PS5_EXPERIMENT_[A-Z0-9_]+=1', define), define)
            command.append('-D' + define)
        proc = subprocess.run(command, cwd=entry['directory'], capture_output=True)
        (out / (name + '.private.log')).write_bytes(proc.stdout + proc.stderr)
        require(proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')[-3500:])
        objects.append(obj)
        commands.append(command)
    archive = out / 'libvulkan_radeon.experimental.a'
    shutil.copyfile(args.archive, archive)
    run([args.llvm_ar, 'r', archive, *objects])
    after = members(archive)
    require(before.keys() == after.keys(), 'Invalid driver input or output: build_members.py:70')
    changed = [k for k in before if before[k] != after[k]]
    require(set(changed) == {(p.name, 0) for p in objects}, changed)
    manifest = dict(schema='ps5-selected-mesa-members-v1', mesa_commit=PIN,
                    base_archive_sha256=sha(args.archive), archive_sha256=sha(archive),
                    changed_members=changed, original_source_sha256=source_hashes,
                    patches=[dict(name=p.name, sha256=sha(p)) for p in patches],
                    experimental_defines=args.define,
                    commands=commands, source_checkout_modified=False,
                    console_execution=False, CI=False)
    (out / 'manifest.private.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'commands'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mesa-source', 'compile-commands', 'archive', 'llvm-ar', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--patch', type=Path, action='append', required=True)
    parser.add_argument('--define', action='append', default=[])
    build(parser.parse_args())
