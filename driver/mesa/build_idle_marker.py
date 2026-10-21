#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Windows manual single-object PS5 driver experiment. No console/CI access.

Reuses the exact pinned Mesa compile command, without editing its source/build.
The output folder must be a fresh directory below this repository.
"""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PIN = '1ba9874f478657ccf6da72ce55f0260164cc0bd0'
ARCHIVE_SHA = '149ad31788c0c8bc78de971f0f95b931832f3db94eafda38b28bdf2aff1218fa'
REL = 'src/amd/vulkan/winsys/ps5/radv_ps5_winsys.c'
MEMBER = 'winsys_ps5_radv_ps5_winsys.c.o'


def run(cmd, cwd=None):
    return subprocess.run([str(x) for x in cmd], cwd=cwd, check=True,
                          capture_output=True).stdout


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def members(path):
    data = Path(path).read_bytes()
    assert data[:8] == b'!<arch>\n', 'ordinary archive required'
    at, names, out, occurrences = 8, b'', {}, {}
    while at < len(data):
        header = data[at:at+60]
        assert len(header) == 60 and header[58:] == b'`\n'
        name = header[:16].decode('ascii').strip()
        size = int(header[48:58])
        body = data[at+60:at+60+size]
        assert len(body) == size
        at += 60 + size + size % 2
        if name == '//':
            names = body
            continue
        if name in ('/', '/SYM64/'):
            continue
        if name.startswith('#1/'):
            length = int(name[3:]); name, body = body[:length].rstrip(b'\0').decode(), body[length:]
        elif name.startswith('/'):
            name = names[int(name[1:]):].split(b'/\n', 1)[0].decode()
        else:
            name = name.rstrip('/')
        assert body[:4] == b'\x7fELF', 'non-ELF member: '+repr(name)
        occurrence = occurrences.get(name, 0)
        occurrences[name] = occurrence + 1
        out[(name, occurrence)] = hashlib.sha256(body).hexdigest()
    assert at == len(data)
    return out


def windows_argv(command):
    api = ctypes.windll.shell32.CommandLineToArgvW
    api.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    api.restype = ctypes.POINTER(ctypes.c_wchar_p)
    count = ctypes.c_int()
    ptr = api(command, ctypes.byref(count))
    assert ptr
    try:
        return [ptr[i] for i in range(count.value)]
    finally:
        ctypes.windll.kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        ctypes.windll.kernel32.LocalFree(ptr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mesa-source', 'compile-commands', 'archive', 'llvm-ar', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--patch', type=Path, action='append', required=True)
    args = parser.parse_args()
    source, out = args.mesa_source.resolve(), args.out.resolve()
    assert out.is_relative_to(ROOT) and out != ROOT and not out.exists()
    assert run(['git', '-C', source, 'rev-parse', 'HEAD']).decode().strip() == PIN
    original = run(['git', '-C', source, 'show', PIN+':'+REL])
    assert (source / REL).read_bytes().replace(b'\r\n', b'\n') == original.replace(b'\r\n', b'\n')
    assert sha(args.archive) == ARCHIVE_SHA
    out.mkdir(parents=True)
    work = out/'source'; target = work/REL; target.parent.mkdir(parents=True)
    target.write_bytes(original)
    for patch in args.patch:
        patch_cmd = ['git', 'apply', '--directory', str(work.relative_to(ROOT)).replace('\\', '/'), str(patch.resolve())]
        run(patch_cmd[:2]+['--check']+patch_cmd[2:], ROOT)
        run(patch_cmd, ROOT)
    entries = json.loads(args.compile_commands.read_text(encoding='utf-8'))
    entry, = [e for e in entries if e['file'].replace('\\', '/').endswith(REL)]
    command = windows_argv(entry['command'])
    assert '--target=x86_64-sie-ps5' in command and '-DNDEBUG' in command
    obj = out/MEMBER
    command[command.index('-o')+1] = str(obj)
    command[command.index('-MF')+1] = str(out/'candidate.d')
    command[command.index('-c')+1] = str(target)
    command += ['-I'+str((source/REL).parent)]
    result = subprocess.run(command, cwd=entry['directory'], capture_output=True)
    (out/'compile.private.log').write_bytes(result.stdout+result.stderr)
    assert result.returncode == 0, result.stderr.decode('utf-8', 'replace')[-4000:]
    archive = out/'libvulkan_radeon.idle-marker.a'
    before = members(args.archive)
    assert len(before) == 704 and (MEMBER, 0) in before and (MEMBER, 1) not in before
    shutil.copyfile(args.archive, archive)
    run([args.llvm_ar, 'r', archive, obj])
    after = members(archive)
    assert before.keys() == after.keys()
    changed = [name for name in before if before[name] != after[name]]
    assert changed == [(MEMBER, 0)], 'more than one experimental factor changed'
    manifest = dict(schema='ps5-idle-marker-driver-build-v1', mesa_commit=PIN,
                    base_archive_sha256=ARCHIVE_SHA, candidate_archive_sha256=sha(archive),
                    patches=[dict(name=p.name, sha256=sha(p)) for p in args.patch],
                    source_sha256=sha(target), changed_members=changed,
                    command=command, source_checkout_modified=False, CI=False, console_execution=False)
    (out/'manifest.private.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in manifest.items() if k != 'command'}, indent=2))


if __name__ == '__main__':
    main()
