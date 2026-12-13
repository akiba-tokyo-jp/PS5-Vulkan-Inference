#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manually rebuild selected pinned Mesa archive members without deployment."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from build_idle_marker import PIN, ROOT, members, run, sha, windows_argv


ALLOWED_MESA_PREFIXES = ('src/amd/', 'src/util/', 'src/vulkan/runtime/')


def build(args):
    source, out = args.mesa_source.resolve(), args.out.resolve()
    assert out.is_relative_to(ROOT) and out != ROOT and not out.exists()
    assert run(['git', '-C', source, 'rev-parse', 'HEAD']).decode().strip() == PIN
    patches = [p.resolve() for p in args.patch]
    paths = set()
    for patch in patches:
        text = patch.read_text(encoding='utf-8')
        pairs = re.findall(r'^--- a/(\S+)\n\+\+\+ b/(\S+)\n', text, re.M)
        assert pairs and all(a == b for a, b in pairs)
        for a, _ in pairs:
            p = Path(a)
            assert not p.is_absolute() and '..' not in p.parts and a.startswith(ALLOWED_MESA_PREFIXES)
            paths.add(a)
    entries = json.loads(args.compile_commands.read_text(encoding='utf-8'))
    before = members(args.archive)
    out.mkdir(parents=True)
    work = out / 'source'
    source_hashes = {}
    for rel in paths:
        original = run(['git', '-C', source, 'show', PIN + ':' + rel])
        assert (source / rel).read_bytes().replace(b'\r\n', b'\n') == original.replace(b'\r\n', b'\n')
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
        assert '--target=x86_64-sie-ps5' in command and '-DNDEBUG' in command
        name = Path(command[command.index('-o') + 1].replace('\\', '/')).name
        assert (name, 0) in before and (name, 1) not in before
        obj = out / name
        command[command.index('-o') + 1] = str(obj)
        command[command.index('-MF') + 1] = str(out / (name + '.d'))
        command[command.index('-c') + 1] = str(work / rel)
        command += ['-I' + str((source / rel).parent)]
        for define in args.define:
            assert re.fullmatch(r'RADV_PS5_EXPERIMENT_[A-Z0-9_]+=1', define), define
            command.append('-D' + define)
        proc = subprocess.run(command, cwd=entry['directory'], capture_output=True)
        (out / (name + '.private.log')).write_bytes(proc.stdout + proc.stderr)
        assert proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')[-3500:]
        objects.append(obj)
        commands.append(command)
    archive = out / 'libvulkan_radeon.experimental.a'
    shutil.copyfile(args.archive, archive)
    run([args.llvm_ar, 'r', archive, *objects])
    after = members(archive)
    assert before.keys() == after.keys()
    changed = [k for k in before if before[k] != after[k]]
    assert set(changed) == {(p.name, 0) for p in objects}, changed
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
