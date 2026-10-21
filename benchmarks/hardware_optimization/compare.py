#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare supplied independent native summaries offline; no console or CI."""
import argparse
import json
import math
from pathlib import Path
import statistics


def compare(control, candidate, orders):
    assert len(control)==len(candidate)==len(orders)==5, 'Five independent launch pairs required'
    assert orders in (list(('AB','BA','AB','BA','AB')),list(('BA','AB','BA','AB','BA')))
    all_runs=control+candidate
    assert len({v['log_sha256'] for v in all_runs})==10
    assert all(v['all_outputs_exact'] and v['actual_wave_sizes_verified'] and not v['forbidden_instructions'] for v in all_runs)
    assert all(len(v['cases']) in (12,14) for v in all_runs)
    batches={v.get('dispatches_per_timing_sample',16) for v in all_runs}
    assert len(batches)==1 and batches<=set((16,64,256)), 'Do not pool different dispatch batches'
    result=[]
    for j,c in enumerate(control[0]['cases']):
        if c['mode']=='half_encoding_numeric':continue
        b=candidate[0]['cases'][j]
        identity=['id','mode','local','requested_wave','actual_wave']
        assert all(c[k]==b[k] for k in identity)
        for values,first in ((control,c),(candidate,b)):
            assert all(v['cases'][j]['machine_code_sha256']==first['machine_code_sha256'] and
                       v['cases'][j]['statistics']==first['statistics'] for v in values)
        for n in ['128','256']:
            times=[]
            for values in (control,candidate):
                per=[]
                for v in values:
                    w=v['cases'][j]['warm'][n]
                    assert w['samples']==5 and len(w['GPU_ns_per_dispatch_samples'])==5
                    per.append(w['GPU_ns_per_dispatch_median'])
                assert all(math.isfinite(t) and t>0 for t in per)
                times.append(per)
            a_times,b_times=times
            ratios=[y/x for x,y in zip(a_times,b_times)]
            logs=[math.log(x) for x in ratios];mean=statistics.mean(logs)
            radius=2.776445*statistics.stdev(logs)/math.sqrt(5)
            result.append(dict(mode=c['mode'],local=c['local'],wave=c['actual_wave'],n=int(n),
                control_GPU_ns_per_dispatch_by_launch=a_times,candidate_GPU_ns_per_dispatch_by_launch=b_times,
                paired_percent_changes=[100*(r-1) for r in ratios],
                paired_geometric_change_percent=100*math.expm1(mean),
                paired_log_ratio_95_percent_CI=[100*math.expm1(mean-radius),100*math.expm1(mean+radius)],
                control_statistics=c['statistics'],candidate_statistics=b['statistics'],
                control_code_bytes=c['machine_code_bytes'],candidate_code_bytes=b['machine_code_bytes']))
    return dict(schema='ps5-hardware-repeated-AB-v2',independent_launch_pairs=5,orders=orders,
        warm_samples_per_launch_per_shape=5,dispatches_per_sample=next(iter(batches)),
        all_outputs_exact=True,verified_output_scalars=sum(v['verified_output_scalars'] for v in all_runs),
        ISA_and_resources_identical_within_arm_across_launches=True,
        uncertainty='Student t interval for five paired log median ratios, df=4; not multiplicity-adjusted or tail/clock proof',
        input_log_sha256=[v['log_sha256'] for v in all_runs],rows=result,performance_adopted=False,CI=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--control-summary',type=Path,nargs=5,required=True)
    p.add_argument('--candidate-summary',type=Path,nargs=5,required=True)
    p.add_argument('--orders',nargs=5,choices=['AB','BA'],required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    v=compare(*[[json.loads(q.read_text()) for q in paths] for paths in (a.control_summary,a.candidate_summary)],a.orders)
    with a.out.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(dict(independent_launch_pairs=5,all_outputs_exact=True,verified_output_scalars=v['verified_output_scalars'],performance_adopted=False,CI=False)))
