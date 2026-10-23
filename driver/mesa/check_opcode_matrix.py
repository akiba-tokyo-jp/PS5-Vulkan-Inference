#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Host assemble/disassemble ISA candidates without enabling or running them."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
from build_checks import require
from build_idle_marker import sha

INSTRUCTIONS = [
    ('fp32-add', 'v_add_f32 v0, v1, v2', 'existing_supported_path'),
    ('fp32-fma', 'v_fma_f32 v0, v1, v2, v3', 'existing_supported_path'),
    ('half-widen', 'v_cvt_f32_f16 v0, v1', 'existing_supported_path'),
    ('mixed-fma', 'v_fma_mix_f32 v0, v1, v2, v3 op_sel_hi:[1,0,0]', 'prior_bounded_positive_evidence'),
    ('packed-half-fma', 'v_pk_fma_f16 v0, v1, v2, v3', 'distinct_precision_contract_unqualified'),
    ('unsigned-dot4', 'v_dot4_u32_u8 v0, v1, v2, v3', 'upstream_negative_keep_excluded'),
    ('signed-dot4', 'v_dot4_i32_i8 v0, v1, v2, v3', 'console_unknown_keep_excluded'),
    ('half-dot2', 'v_dot2_f32_f16 v0, v1, v2, v3', 'console_unknown_keep_excluded'),
    ('bf16-convert', 'v_cvt_f32_bf16 v0, v1', 'not_exposed_keep_excluded'),
    ('bf16-dot2', 'v_dot2_f32_bf16 v0, v1, v2, v3', 'not_exposed_keep_excluded'),
    ('mfma', 'v_mfma_f32_16x16x4f32 a[0:3], v0, v1, a[0:3]', 'not_exposed_keep_excluded'),
    ('wmma', 'v_wmma_f32_16x16x16_f16 v[0:7], v[8:15], v[16:23], v[0:7]', 'not_exposed_keep_excluded'),
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--llvm-mc', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    require(not args.out.exists(), 'Opcode results must be a fresh directory')
    args.out.mkdir(parents=True)
    def test(item):
        target, (name, assembly, disposition) = item
        command = [str(args.llvm_mc.resolve()), '-triple=amdgcn-amd-amdhsa', '-mcpu=' + target]
        encoded = subprocess.run(command + ['--show-encoding'], input=(assembly + '\n').encode(), capture_output=True)
        (args.out / (target + '-' + name + '.private.log')).write_bytes(encoded.stdout + encoded.stderr)
        row = dict(target=target, instruction=name, assembly=assembly,
                   console_disposition=disposition, host_assembly_accepted=encoded.returncode == 0,
                   hardware_execution=False, capability_enabled=False)
        if encoded.returncode == 0:
            match = re.search(rb'encoding: \[([^\]]+)\]', encoded.stdout)
            require(match is not None, 'Accepted host assembly lacks an encoding')
            octets = match[1].replace(b',', b' ')
            decoded = subprocess.run(command + ['--disassemble'], input=octets + b'\n', capture_output=True)
            row['host_disassembly_accepted'] = decoded.returncode == 0
            row['encoding'] = match[1].decode()
            row['disassembly'] = decoded.stdout.decode('utf-8', 'replace').strip()
            require(decoded.returncode == 0, 'Host encoding failed its disassembly round trip')
        return row
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(test, [(target, instr) for target in ['gfx1013', 'gfx1030'] for instr in INSTRUCTIONS]))
    result = dict(schema='ps5-host-opcode-matrix-v1', llvm_mc_sha256=sha(args.llvm_mc),
                  host_encoding_is_not_console_support=True, persistent_caches_enabled=False,
                  native_execution=False, CI=False, records=rows)
    (args.out / 'results.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(cases=len(rows), host_accepted=sum(row['host_assembly_accepted'] for row in rows),
                          all_capabilities_unchanged=True, hardware_execution=False)))


if __name__ == '__main__':
    main()
