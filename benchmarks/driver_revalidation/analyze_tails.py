#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare a predeclared 15-pair series offline; no console, deployment or CI."""
import argparse, hashlib, importlib.util, json, math, statistics
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('qualification_summary',BASE/'vulkan_qualification/summarize.py')
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
TAILS={'dispatch.0.wall_ns.p95','dispatch.1.wall_ns.p95','copies.16.gpu_ns.p95','reference_gemm.0.wall_ns.p95','reference_gemm.0.gpu_ns.p95','reference_gemm.2.wall_ns.p95'}

def beta_fraction(a,b,x):
    c=1.; d=1-(a+b)*x/(a+1); tiny=1e-300
    if abs(d)<tiny: d=tiny
    d=1/d; h=d
    for m in range(1,401):
        for value in [m*(b-m)*x/((a+2*m-1)*(a+2*m)),-(a+m)*(a+b+m)*x/((a+2*m)*(a+2*m+1))]:
            d=1+value*d
            if abs(d)<tiny: d=tiny
            c=1+value/c
            if abs(c)<tiny: c=tiny
            d=1/d; delta=d*c; h*=delta
        if abs(delta-1)<3e-15: return h
    raise ArithmeticError('Incomplete beta fraction did not converge')

def beta(a,b,x):
    if x==0: return 0.
    if x==1: return 1.
    factor=math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log1p(-x))
    if x<(a+1)/(a+b+2): return factor*beta_fraction(a,b,x)/a
    return 1-factor*beta_fraction(b,a,1-x)/b

def t_quantile(probability,degrees):
    assert .5<probability<1 and degrees>0
    lo,hi=0.,1.
    def cdf(t): return 1-.5*beta(degrees/2,.5,degrees/(degrees+t*t))
    while cdf(hi)<probability: hi*=2
    for _ in range(90):
        middle=(lo+hi)/2
        if cdf(middle)<probability: lo=middle
        else: hi=middle
    return (lo+hi)/2

def parse(path):
    text=path.read_text()
    assert text.splitlines()[-1]=='END status=passed failures=0'
    assert 'native_owner_permit=1' in text and not q.records(text,'FAIL')
    samples,copies,gemms=[q.records(text,prefix) for prefix in ['SAMPLE','COPY','GEMM']]
    assert len(samples)==321 and len(copies)==412 and len(gemms)==309
    assert all(v['mismatches']=='0' for v in samples+copies+gemms)
    assert all(0<int(v['gpu_ns'])<=int(v['wall_ns'])+100000 for v in samples+copies+gemms)
    stress=q.records(text,'STRESS')
    assert len(stress)==2 and all(v['error']==v['pending']=='0' and int(v['submissions'])>0 for v in stress)
    assert len(q.records(text,'TIMEOUT'))==4 and all(v['result']=='2' for v in q.records(text,'TIMEOUT'))
    assert 'FRAGMENTATION allocated=24 holes=12 reallocated=12 retained=0 status=passed ' in text
    result={}
    for group,values,key,identities in [('dispatch',samples,'case',['0','1','2']),('copies',copies,'copies',['1','16','128','512']),('reference_gemm',gemms,'mode',['0','1','2'])]:
        result[group]={}
        for identity in identities:
            warm=[v for v in values if v[key]==identity and v['phase']=='warm']
            assert len(warm)==101
            result[group][identity]={metric:q.distribution([int(v[metric]) for v in warm]) for metric in ['wall_ns','gpu_ns']}
    fences=q.records(text,'FENCE_POLL'); assert len(fences)==107
    assert all(v['queries']=='10000' and v['result']=='0' for v in fences)
    result['fence_poll_per_call_equivalent_ns']=q.distribution([int(v['wall_ns'])/10000 for v in fences if v['phase']=='warm'])
    assert result['fence_poll_per_call_equivalent_ns']['n']==101
    assert len(q.records(text,'HMEASURE'))==176 and all(v['mismatches']=='0' for v in q.records(text,'HMEASURE'))
    assert len(q.records(text,'HMIX'))==16 and all(v['mismatches']=='0' for v in q.records(text,'HMIX'))
    result['input_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    return result

def compare(control,candidate,focus=TAILS,orders=None):
    assert len(control)==len(candidate)==15
    assert len({v['input_sha256'] for v in control+candidate})==30
    assert focus and isinstance(focus,set)
    if orders is None:
        orders=['AB' if i%2==0 else 'BA' for i in range(15)]
    assert len(orders)==15 and all(order in ('AB','BA') for order in orders)
    critical=t_quantile(.975,14); focused=t_quantile(1-.05/(2*len(focus)),14); all_metrics=t_quantile(1-.05/84,14)
    paths=[['fence_poll_per_call_equivalent_ns',kind] for kind in ['median','p95']]
    for group,keys in [('dispatch',['0','1','2']),('copies',['1','16','128','512']),('reference_gemm',['0','1','2'])]:
        paths += [[group,key,metric,kind] for key in keys for metric in ['wall_ns','gpu_ns'] for kind in ['median','p95']]
    rows=[]
    for path in paths:
        def extract(v):
            for part in path: v=v[part]
            return v
        a=list(map(extract,control)); b=list(map(extract,candidate))
        logs=[math.log(y/x) for x,y in zip(a,b)]; mean=statistics.mean(logs); se=statistics.stdev(logs)/math.sqrt(15)
        def interval(t): return [100*math.expm1(mean-t*se),100*math.expm1(mean+t*se)]
        name='.'.join(path); ci=interval(critical); simultaneous=interval(focused if name in focus else all_metrics); full_family=interval(all_metrics)
        rows.append(dict(metric=name,control_launch_values=a,candidate_launch_values=b,paired_geometric_change_percent=100*math.expm1(mean),ordinary_95_percent_CI=ci,simultaneous_95_percent_CI=simultaneous,simultaneous_family_size=len(focus) if name in focus else 42,all_42_simultaneous_95_percent_CI=full_family,all_42_simultaneous_noninferior_within_5_percent=full_family[1]<=5,all_42_simultaneous_regression_above_5_percent=full_family[0]>5,predeclared_followup_metric=name in focus,predeclared_tail=name in TAILS and name in focus,ordinary_noninferior_within_5_percent=ci[1]<=5,simultaneous_noninferior_within_5_percent=simultaneous[1]<=5,simultaneous_regression_above_5_percent=simultaneous[0]>5))
    assert focus<=set(row['metric'] for row in rows)
    return dict(schema='ps5-current-driver-tail-revalidation-v1',independent_pairs=15,orders=orders,warm_observations_per_condition_per_launch=101,noninferiority_margin_percent=5,predeclared_followup_metrics=sorted(focus),critical_values=dict(ordinary=critical,predeclared_family=focused,predeclared_family_size=len(focus),all_42_metrics=all_metrics),all_functional_checks_passed=True,metrics=rows,input_log_sha256=[v['input_sha256'] for v in control+candidate],CI=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--control',type=Path,nargs=15,required=True); p.add_argument('--candidate',type=Path,nargs=15,required=True); p.add_argument('--out',type=Path,required=True)
    p.add_argument('--focus-key',choices=['cumulative','fma','licm'],default='cumulative')
    a=p.parse_args()
    prior=BASE.parent/'docs/experiments/hardware-source-integration-results.json'
    focus=set(json.loads(prior.read_text())['inconclusive_generic_noninferiority_metrics'][a.focus_key]); assert len(focus)=={'cumulative':6,'fma':13,'licm':7}[a.focus_key]
    result=compare(list(map(parse,a.control)),list(map(parse,a.candidate)),focus)
    result.update(followup_profile=a.focus_key,focus_record_sha256=hashlib.sha256(prior.read_bytes()).hexdigest())
    with a.out.open('x') as f: json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(dict(metrics=len(result['metrics']),unresolved_predeclared_metrics=[r['metric'] for r in result['metrics'] if r['predeclared_followup_metric'] and not r['simultaneous_noninferior_within_5_percent']],regressions=[r['metric'] for r in result['metrics'] if r['all_42_simultaneous_regression_above_5_percent']],CI=False)))
