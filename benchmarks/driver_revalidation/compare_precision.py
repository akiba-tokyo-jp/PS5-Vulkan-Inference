#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare complete float-control vectors, keeping NaN payload rules explicit."""
from array import array
import argparse, hashlib, json, re, sys
from pathlib import Path

def rows(text,prefix):
    return [dict(re.findall(r'(\w+)=([^ ]+)',v)) for v in text.splitlines() if v.startswith(prefix+' ')]

def parse(log,vectors):
    text=log.read_text(); data=vectors.read_bytes()
    assert text.splitlines()[-1]=='END status=passed failures=0'
    assert not rows(text,'FAIL')
    complete,=rows(text,'PRECISION_COMPLETE'); samples=rows(text,'PRECISION')
    assert len(samples)==int(complete['variants'])*2*9
    assert len(data)==int(complete['bytes'])==sum(int(v['scalars'])*4 for v in samples)
    assert all(v['mismatches']=='0' for v in rows(text,'HMIX'))
    waves=rows(text,'HEXEC'); assert len(waves)==int(complete['variants'])*2
    assert all(int(v['actual_wave'])==(32 if int(v['id'])%2 else 64) for v in waves)
    return data,samples,dict(variants=int(complete['variants']),wave_variants=int(complete['wave_variants']),scalar_count=len(data)//4,strict_CPU_reference_scalars=sum(int(v['scalars']) for v in samples if v['strict_CPU_reference']=='1'),unsupported=rows(text,'PRECISION_SKIP'),log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),vector_sha256=hashlib.sha256(data).hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arm in ['control','candidate']:
        p.add_argument('--'+arm+'-log',type=Path,required=True); p.add_argument('--'+arm+'-vectors',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True); a=p.parse_args()
    control,cr,cs=parse(a.control_log,a.control_vectors); candidate,br,bs=parse(a.candidate_log,a.candidate_vectors)
    assert cr==br and len(control)==len(candidate) and cs['unsupported']==bs['unsupported']
    mismatches=0; payload_changes=0; first=[]
    if control!=candidate:
        av,bv=array('I'),array('I'); av.frombytes(control); bv.frombytes(candidate)
        if sys.byteorder!='little': av.byteswap(); bv.byteswap()
        for i,(x,y) in enumerate(zip(av,bv)):
            if x==y: continue
            if (x&0x7fffffff)>0x7f800000 and (y&0x7fffffff)>0x7f800000: payload_changes+=1
            else:
                mismatches+=1
                if len(first)<16: first.append(i)
    covered=cs['variants']>0 and cs['scalar_count']>0
    result=dict(schema='ps5-explicit-float-control-revalidation-v1',control=cs,candidate=bs,supported_vectors_compared=covered,all_raw_bits_equal=control==candidate,numeric_or_classification_mismatches=mismatches,NaN_payload_only_changes=payload_changes,first_mismatch_indices=first,passed=covered and mismatches==0,all_possible_float_modes_or_operand_pairs_proven=False,CI=False)
    with a.out.open('x') as f: json.dump(result,f,indent=2); f.write('\n')
    print(json.dumps(dict(passed=result['passed'],compared_scalars=cs['scalar_count'],raw_bits_equal=result['all_raw_bits_equal'],numeric_mismatches=mismatches,NaN_payload_only_changes=payload_changes,CI=False)))
    raise SystemExit(0 if result['passed'] else 2)
