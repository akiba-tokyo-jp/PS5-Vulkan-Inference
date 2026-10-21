#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare complete expanded native LLM outputs offline, preserving quality gates."""
import argparse, hashlib, importlib.util, json, math, statistics
from pathlib import Path

spec=importlib.util.spec_from_file_location('original_llm_comparator',Path(__file__).resolve().parent.parent/'llm_vulkan_qualification/compare.py')
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)

def parse(log,vectors):
    text=log.read_text(); raw=vectors.read_bytes()
    assert text.splitlines()[-1]=='END status=passed failures=0 inference_uncertain=0'
    assert not q.rows(text,'FAIL') and not q.rows(text,'NATIVE_FAULT')
    assert q.rows(text,'CACHE')==[{'persistent_disabled':'1','before_backend_initialization':'1'}]
    model,=q.rows(text,'MODEL'); config,=q.rows(text,'CONFIG'); ready,=q.rows(text,'MODEL_READY'); placement,=q.rows(text,'PLACEMENT_PROOF')
    assert int(ready['offloaded'])==int(ready['total'])>0
    assert int(placement['GPU_MUL_MAT'])>0 and placement['CPU_MUL_MAT']==placement['unknown_MUL_MAT']=='0'
    count,warmup,nv,prefill,decode,context=[int(config[k]) for k in ['GPU_rounds','warmup_rounds','vocabulary','prefill_tokens','decode_tokens','context']]
    assert count==3 and warmup==1 and context>=prefill+decode
    samples=q.rows(text,'LLM_SAMPLE'); assert len(samples)==count+1
    assert [v['phase'] for v in samples]==['warmup']*warmup+['warm']*(count-warmup)+['CPU_reference']
    assert all(v['finite']=='1' and int(v['KV_max'])==prefill+decode-1 for v in samples)
    round_bytes=nv*(decode+1)*4
    assert len(raw)==round_bytes*(count+1) and all(int(v['vector_bytes'])==round_bytes for v in samples)
    q.floats(raw)
    first=raw[:round_bytes]; assert all(raw[i*round_bytes:(i+1)*round_bytes]==first for i in range(count))
    assert len({v['tokens_fnv64'] for v in samples[:count]})==1
    gpu,cpu=map(q.floats,[first,raw[count*round_bytes:]])
    difference=math.fsum((float(x)-float(y))**2 for x,y in zip(gpu,cpu))
    cpu_norm=math.fsum(float(v)**2 for v in cpu); gpu_norm=math.fsum(float(v)**2 for v in gpu)
    error=dict(maximum_absolute=max(abs(float(x)-float(y)) for x,y in zip(gpu,cpu)),normalized_RMSE=math.sqrt(difference/cpu_norm),cosine_similarity=math.fsum(float(x)*float(y) for x,y in zip(gpu,cpu))/math.sqrt(cpu_norm*gpu_norm),scalar_count=len(gpu),teacher_forced_equal_contexts=True)
    error['passed']=error['maximum_absolute']<=.5 and error['normalized_RMSE']<=.01 and error['cosine_similarity']>=.999
    warm=samples[warmup:count]
    performance=dict(prefill_tokens_per_second=prefill*1e9/statistics.median(int(v['prefill_ns']) for v in warm),decode_tokens_per_second=decode*1e9/statistics.median(int(v['decode_ns']) for v in warm),warm_observations=len(warm),independent_processes=1,interpretation='exploratory client regression; not production throughput qualification')
    public=dict(configuration=config,model=model,full_offload_layers=int(ready['offloaded']),placement=placement,CPU_reference=error,performance=performance,persistent_cache_disabled=True,full_GPU_round_repeat_equality=True,log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),vector_sha256=hashlib.sha256(raw).hexdigest(),saved_scalar_count=len(raw)//4)
    return public,raw[:count*round_bytes],samples[0]['tokens_fnv64']

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arm in ['control','candidate']:
        p.add_argument('--'+arm+'-log',type=Path,required=True); p.add_argument('--'+arm+'-vectors',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True); a=p.parse_args()
    control,cv,ct=parse(a.control_log,a.control_vectors); candidate,bv,bt=parse(a.candidate_log,a.candidate_vectors)
    assert control['configuration']==candidate['configuration'] and control['model']==candidate['model']
    assert control['full_offload_layers']==candidate['full_offload_layers']
    exact=cv==bv and ct==bt
    result=dict(schema='ps5-expanded-native-LLM-driver-revalidation-v1',llama_commit='04f7226a2c12c7f382c545a6db5a034266aa53cb',control=control,candidate=candidate,GPU_A_B_exact_equal=exact,compared_GPU_scalars=len(cv)//4,CPU_reference_limits=dict(maximum_absolute=.5,normalized_RMSE=.01,minimum_cosine=.999),production_quality_proven=False,CI=False)
    result['passed']=exact and control['CPU_reference']['passed'] and candidate['CPU_reference']['passed']
    with a.out.open('x') as f: json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps(dict(passed=result['passed'],GPU_A_B_exact_equal=exact,compared_GPU_scalars=result['compared_GPU_scalars'],control_CPU_NRMSE=control['CPU_reference']['normalized_RMSE'],candidate_CPU_NRMSE=candidate['CPU_reference']['normalized_RMSE'],CI=False)))
    raise SystemExit(0 if result['passed'] else 2)
