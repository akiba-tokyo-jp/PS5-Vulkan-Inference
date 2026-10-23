# SPDX-License-Identifier: MIT
"""Fail-closed, offline validation of a client's PS5 platform adapter."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import struct

from build_checks import require
from build_idle_marker import members

SCHEMA = 'ps5-platform-adapter-v3'
ABI = 3
REQUIRED = {'shared_virtual_address', 'explicit_cpu_visibility',
            'submission_error_callback', 'checked_worker_initialization', 'checked_cleanup'}
REQUIRED_SYMBOLS = {'radv_ps5_platform_get_contract',
                    'radv_ps5_platform_set_error_callback', 'radv_ps5_memory_free_checked',
                    'radv_ps5_vrange_release_checked', 'radv_ps5_memory_unmap_at_checked'}


def validate(value, body, symbols, source_root):
    require(value.get('schema') == SCHEMA and value.get('abi') == ABI,
            'A version 3 platform adapter manifest is required')
    require(REQUIRED <= set(value.get('capabilities', [])),
            'The adapter is missing a required capability')
    require(REQUIRED_SYMBOLS <= set(symbols),
            'The adapter object does not define the required ABI symbols')
    require(len(body) >= 64 and body[:6] == b'\x7fELF\x02\x01' and
            struct.unpack_from('<HH', body, 16) == (1, 62),
            'The adapter must be a 64-bit little-endian x86-64 relocatable ELF object')
    require(value.get('object_sha256') == hashlib.sha256(body).hexdigest(),
            'The adapter object differs from its manifest')
    require(value.get('address32_hi') == 2 and value.get('page_bytes') == 16384
            and value.get('gpu_address_bits') == 47,
            'The adapter address contract differs from the shared winsys')
    require(value.get('persistent_cache_policy') == 'disabled',
            'Persistent caches have not been release qualified')
    sources = value.get('source_sha256')
    require(isinstance(sources, dict) and bool(sources), 'Adapter sources must be identified')
    for name, expected in sources.items():
        relative = Path(name)
        require(not relative.is_absolute() and '..' not in relative.parts,
                'Adapter source paths must remain within their declared root')
        path = (source_root / relative).resolve()
        require(path.is_relative_to(source_root.resolve()) and path.is_file(),
                'An adapter source is unavailable')
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected,
                'An adapter source differs from its manifest')
    return dict(schema=SCHEMA, abi=ABI, source_verified=True,
                object_verified=True, required_symbols_verified=True,
                native_runtime_qualified=False, console_execution=False, CI=False)


def defined_functions(text, member):
    active = False
    symbols = set()
    for line in text.splitlines():
        if line.rstrip().endswith(':'):
            active = line.strip().rstrip(':') == member
        elif active:
            parts = line.split()
            if len(parts) >= 3 and parts[-2] == 'T':
                symbols.add(parts[-1])
    return symbols


def main(args):
    objects = members(args.archive, with_content=True)
    key = (args.member, 0)
    require(key in objects and (args.member, 1) not in objects,
            'Select one unambiguous adapter object')
    result = subprocess.run([str(args.llvm_nm), '--defined-only', '--extern-only',
                             str(args.archive)], capture_output=True, text=True, check=True)
    # Restrict symbols to the selected member; an unrelated archive member is
    # not proof that the preserved adapter implements the callback contract.
    symbols = defined_functions(result.stdout, args.member)
    value = json.loads(args.manifest.read_text(encoding='utf-8'))
    print(json.dumps(validate(value, objects[key], symbols, args.source_root)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['archive', 'llvm-nm', 'manifest', 'source-root']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--member', required=True)
    main(parser.parse_args())
