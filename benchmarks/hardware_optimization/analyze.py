#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Analyze one supplied native hardware log. Does not launch or access a GPU."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import struct
import subprocess


def analyze(path, llvm_mc, private_out):
    raw=path.read_bytes(); text=raw.decode('utf-8')
    assert text.rstrip().endswith('END status=passed failures=0'), 'Native run did not pass'
    assert 'GPU_calls=0' in text and 'native_owner_permit=1' in text
    cases={}; measurements=[]; current_words={}; stats={}; numeric=[]
    for line in text.splitlines():
        if line.startswith('HCASE '):
            v=dict(re.findall(r'(\w+)=([^ ]+)',line))
            cases[int(v['id'])]=dict(mode=v['mode'],local=int(v['local']),requested_wave=int(v['requested_wave']))
        elif line.startswith('HEXEC '):
            v=dict(re.findall(r'(\w+)=([^ ]+)',line));cases[int(v['id'])]['actual_wave']=int(v['actual_wave'])
        elif line.startswith('HSTAT '):
            m=re.fullmatch(r'HSTAT id=(\d+) name="([^"]+)" value=(\d+)',line)
            assert m,line
            stats.setdefault(int(m[1]),{})[m[2]]=int(m[3])
        elif line.startswith('HISA '):
            m=re.fullmatch(r'HISA id=(\d+) word=(\d+) data=([0-9a-f ]+)',line)
            assert m,line
            words=current_words.setdefault(int(m[1]),[])
            assert len(words)==int(m[2]),'Missing or duplicate binary chunk'
            words.extend(int(x,16) for x in m[3].split())
        elif line.startswith('HMEASURE '):
            v=dict(re.findall(r'(\w+)=([^ ]+)',line))
            v={k:int(value) if k!='phase' else value for k,value in v.items()}
            assert v['mismatches']==0 and 0<v['GPU_ns']<=v['wall_ns']+100000
            measurements.append(v)
        elif line.startswith('HMIX '):
            v={k:int(value) for k,value in re.findall(r'(\w+)=([^ ]+)',line)}
            assert v['mismatches']==0 and v['outputs']==65536
            numeric.append(v)
    assert len(cases) in (12,14) and len(measurements)==176, (len(cases),len(measurements))
    if len(cases)==14:
        assert len(numeric)==16 and {(v['wave'],v['test']) for v in numeric}=={(w,t) for w in (32,64) for t in range(8)}
    private_out.mkdir(exist_ok=False,parents=True)
    selected=[]
    for ident,case in cases.items():
        assert case['actual_wave']==case['requested_wave']
        words=current_words[ident]
        binary=b''.join(struct.pack('<I',x) for x in words)
        (private_out/f'{ident}.isa.bin').write_bytes(binary)
        proc=subprocess.run([str(llvm_mc),'--disassemble','--triple=amdgcn','--mcpu=gfx1030',
            '--mattr=+wavefrontsize'+str(case['actual_wave'])],
            input=' '.join(f'0x{x:02x}' for x in binary).encode(),capture_output=True)
        (private_out/f'{ident}.asm.private.txt').write_bytes(proc.stdout)
        (private_out/f'{ident}.warnings.private.txt').write_bytes(proc.stderr)
        assert proc.returncode==0 and not proc.stderr,proc.stderr.decode()[-2000:]
        assembly=proc.stdout.decode()
        instructions=re.findall(r'^\s*((?:s|v|global|buffer|flat|scratch|ds)_[\w]+)\b',assembly,re.M)
        forbidden=[x for x in instructions if x.startswith(('v_dot','v_wmma','v_mfma','scratch_'))]
        assert not forbidden,forbidden
        counts={name:instructions.count(name) for name in sorted(set(instructions))}
        warm={}
        for n in (128,256):
            if case['mode']=='half_encoding_numeric':continue
            rows=[v for v in measurements if v['id']==ident and v['n']==n and v['phase']=='warm']
            assert len(rows)==5 and len({v['batch'] for v in rows})==1
            assert rows[0]['batch'] in (16,64,256)
            per=[v['GPU_ns']/v['batch'] for v in rows]
            warm[str(n)]=dict(samples=len(rows),GPU_ns_per_dispatch_median=statistics.median(per),
                              GPU_ns_per_dispatch_samples=per,
                              dense_equivalent_GFLOPS=2*n*n*n/statistics.median(per))
        selected.append(dict(id=ident,**case,statistics=stats.get(ident,{}),
            machine_code_bytes=len(binary),machine_code_sha256=hashlib.sha256(binary).hexdigest(),
            opcode_counts=counts,warm=warm))
    return dict(schema='ps5-hardware-fixture-observation-v1',log_sha256=hashlib.sha256(raw).hexdigest(),
        cases=selected,verified_output_scalars=sum(v['n']**2 for v in measurements),
        dispatches_per_timing_sample=next(v['batch'] for v in measurements if v['phase']=='warm'),
        all_outputs_exact=True,actual_wave_sizes_verified=True,forbidden_instructions=[],
        host_disassembler='gfx1030 decoder matching compatibility profile; not independent silicon proof',
        quantized_fixture='Synthetic fixed-scale nibbles, not GGML Q4_0',
        half_encoding_numeric_checks=numeric,
        half_encoding_verified_scalars=sum(v['outputs'] for v in numeric),
        exceptional_value_modes='Default shader modes; strict IEEE diagnostic, NaN payload equality excluded',
        performance_adopted=False,CI=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--log',type=Path,required=True);p.add_argument('--llvm-mc',type=Path,required=True)
    p.add_argument('--private-out',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();v=analyze(a.log,a.llvm_mc,a.private_out)
    with a.out.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2);f.write('\n')
    print(json.dumps(dict(cases=len(v['cases']),verified_output_scalars=v['verified_output_scalars'],
        all_outputs_exact=True,forbidden_instructions=0,performance_adopted=False,CI=False)))
