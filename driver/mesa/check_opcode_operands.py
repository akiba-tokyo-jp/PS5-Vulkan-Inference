#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare exact operand forms in installed host assemblers; never run GPU bytes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
from build_checks import require
from build_idle_marker import sha
from check_opcode_matrix import INSTRUCTIONS

VARIANTS = [
    ('add-scalar-source', 'v_add_f32 v0, s1, v2', 'existing_supported_path'),
    ('add-inline-one', 'v_add_f32 v0, 1.0, v2', 'existing_supported_path'),
    ('add-literal', 'v_add_f32 v0, 0x3f800001, v2', 'existing_supported_path'),
    ('add-e64-scalar-second', 'v_add_f32_e64 v0, v1, s2', 'existing_supported_path'),
    ('fma-neg-abs', 'v_fma_f32 v0, -v1, |v2|, v3', 'existing_precision_contract'),
    ('fma-scalar-acc', 'v_fma_f32 v0, v1, v2, s3', 'existing_precision_contract'),
    ('fma-inline-acc', 'v_fma_f32 v0, v1, v2, 0', 'existing_precision_contract'),
    ('half-widen-high', 'v_cvt_f32_f16 v0, v1 src0_sel:WORD_1', 'exact_form_unqualified'),
    ('mixed-two-half', 'v_fma_mix_f32 v0, v1, v2, v3 op_sel_hi:[1,1,0]', 'exact_precision_contract_unqualified'),
    ('mixed-clamp', 'v_fma_mix_f32 v0, v1, v2, v3 op_sel_hi:[1,0,0] clamp', 'exact_precision_contract_unqualified'),
    ('packed-op-sel', 'v_pk_fma_f16 v0, v1, v2, v3 op_sel_lo:[1,0,1] op_sel_hi:[0,1,0]', 'distinct_precision_contract_unqualified'),
    ('packed-neg', 'v_pk_fma_f16 v0, v1, v2, v3 neg_lo:[1,0,0] neg_hi:[0,1,0]', 'distinct_precision_contract_unqualified'),
    ('unsigned-dot-zero-acc', 'v_dot4_u32_u8 v0, v1, v2, 0', 'upstream_negative_keep_excluded'),
    ('unsigned-dot-clamp', 'v_dot4_u32_u8 v0, v1, v2, v3 clamp', 'upstream_negative_keep_excluded'),
    ('signed-dot-scalar-acc', 'v_dot4_i32_i8 v0, v1, v2, s3', 'console_unknown_keep_excluded'),
    ('signed-dot-zero-acc', 'v_dot4_i32_i8 v0, v1, v2, 0', 'console_unknown_keep_excluded'),
    ('half-dot-zero-acc', 'v_dot2_f32_f16 v0, v1, v2, 0', 'console_unknown_keep_excluded'),
    ('half-dot-clamp', 'v_dot2_f32_f16 v0, v1, v2, v3 clamp', 'console_unknown_keep_excluded'),
    ('bf16-convert-high', 'v_cvt_f32_bf16 v0, v1 op_sel:[1]', 'not_exposed_keep_excluded'),
    ('mfma-vgpr-form', 'v_mfma_f32_16x16x4f32 v[0:3], v4, v5, v[0:3]', 'not_exposed_keep_excluded'),
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--llvm-mc', type=Path, action='append', default=[])
    p.add_argument('--clang-assembler', type=Path, action='append', default=[])
    p.add_argument('--llvm-objdump', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    require(not args.out.exists(), 'Operand matrix requires fresh output')
    args.out.mkdir(parents=True)
    require(args.llvm_mc or args.clang_assembler, 'At least one assembler is required')
    require(not args.clang_assembler or args.llvm_objdump, 'Clang object checks require an explicit host disassembler')
    tools = [dict(path=t.resolve(), kind=kind, sha256=sha(t), version='\n'.join(subprocess.check_output([str(t), '--version'], text=True).splitlines()[:3]))
             for kind, paths in [('llvm-mc', args.llvm_mc), ('clang-integrated', args.clang_assembler)] for t in paths]
    def one(item):
        number, target, form = item
        name, assembly, disposition = form
        clang = tools[number]['kind'] == 'clang-integrated'
        object_path = args.out.resolve() / ('tool%d-%s-%s.o' % (number, target, name))
        command = [str(tools[number]['path']), '-target' if clang else '-triple=amdgcn-amd-amdhsa']
        if clang: command += ['amdgcn-amd-amdhsa']
        command += ['-mcpu=' + target]
        encoded = subprocess.run(command + (['-x', 'assembler', '-c', '-', '-o', str(object_path)] if clang else ['--show-encoding']), input=(assembly + '\n').encode(), capture_output=True)
        (args.out / ('tool%d-%s-%s.private.log' % (number, target, name))).write_bytes(encoded.stdout + encoded.stderr)
        row = dict(tool=number, target=target, form=name, assembly=assembly, console_disposition=disposition,
                   host_assembly_accepted=encoded.returncode == 0, hardware_execution=False, capability_enabled=False)
        if encoded.returncode == 0:
            if clang:
                decoded = subprocess.run([str(args.llvm_objdump.resolve()), '-d', '--mcpu=' + target, str(object_path)], capture_output=True)
                row.update(object_sha256=sha(object_path), disassembler_sha256=sha(args.llvm_objdump))
            else:
                match = re.search(rb'encoding: \[([^\]]+)\]', encoded.stdout)
                require(match is not None, 'Accepted assembly lacks exact encoding')
                decoded = subprocess.run(command + ['--disassemble'], input=match[1].replace(b',', b' ') + b'\n', capture_output=True)
                row['encoding'] = match[1].decode()
            require(decoded.returncode == 0, 'Accepted encoding fails host disassembly')
            row.update(disassembly=decoded.stdout.decode().replace(str(object_path), '<host-object>').replace(object_path.as_posix(), '<host-object>').strip(), host_disassembly_accepted=True)
        else:
            row['host_rejection'] = encoded.stderr.decode('utf-8', 'replace').strip()
        return row
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(one, [(n, t, f) for n in range(len(tools)) for t in ['gfx1013', 'gfx1030'] for f in INSTRUCTIONS + VARIANTS]))
    fingerprints = [{k:v for k,v in t.items() if k != 'path'} for t in tools]
    summary = dict(exact_operand_target_tool_cases=len(rows), accepted_and_disassembled=sum(r['host_assembly_accepted'] for r in rows),
                   capability_changes=0, hardware_execution=False)
    (args.out / 'results.json').write_text(json.dumps(dict(summary=summary, tools=fingerprints, records=rows), indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
