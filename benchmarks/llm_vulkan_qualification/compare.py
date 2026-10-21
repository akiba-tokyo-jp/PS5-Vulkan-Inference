#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline comparison of native PS5 LLM logs and complete logit readbacks.

CPU-reference gates are declared before measurement: NRMSE <= 1%, cosine >=
0.999 and maximum absolute logit error <= 0.5. The stricter driver-delta gate
is exact equality of all GPU vectors and greedy tokens between both arms.
This program performs numerical comparison, not learned host inference.
"""
import argparse
from array import array
import json
import math
from pathlib import Path
import re
import statistics
import sys


def rows(text, prefix):
    return [dict(re.findall(r'(\w+)=([^ ]+)', s)) for s in text.splitlines() if s.startswith(prefix+' ')]


def floats(data):
    values = array('f')
    values.frombytes(data)
    if sys.byteorder != 'little':
        values.byteswap()
    assert values.itemsize == 4 and all(map(math.isfinite, values))
    return values


def parse(log, vector_path):
    text = log.read_text(encoding='utf-8')
    assert 'code=llm-vulkan-qualification-v1 ' in text
    assert text.splitlines()[-1] == 'END status=passed failures=0 inference_uncertain=0'
    assert not any(s.startswith(('FAIL ', 'NATIVE_FAULT ')) for s in text.splitlines())
    cache=rows(text,'CACHE')
    if cache:assert cache==[{'persistent_disabled':'1','before_backend_initialization':'1'}]
    model, = rows(text, 'MODEL')
    assert model['bytes'] == '19077344' and model['sha256'] == '66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739'
    config, = rows(text, 'CONFIG')
    assert config['prefill_tokens'] == '64' and config['decode_tokens'] == '32' and config['context'] == '128'
    placement, = rows(text, 'PLACEMENT_PROOF')
    assert int(placement['GPU_MUL_MAT']) > 0 and placement['CPU_MUL_MAT'] == placement['unknown_MUL_MAT'] == '0'
    ready, = rows(text, 'MODEL_READY')
    assert int(ready['offloaded']) == int(ready['total']) > 0
    samples = rows(text, 'LLM_SAMPLE')
    assert len(samples) == 8 and [s['phase'] for s in samples] == ['warmup']*2+['warm']*5+['CPU_reference']
    assert all(s['finite'] == '1' and s['KV_max'] == '95' for s in samples)
    assert len({s['tokens_fnv64'] for s in samples[:7]}) == 1
    nv = int(config['vocabulary'])
    round_bytes = nv*33*4
    assert all(int(s['vector_bytes']) == round_bytes for s in samples)
    data = vector_path.read_bytes()
    assert len(data) == 8*round_bytes
    floats(data)  # Check every saved scalar, including every warmup and CPU row.
    first = data[:round_bytes]
    assert all(data[i*round_bytes:(i+1)*round_bytes] == first for i in range(7))
    gpu, cpu = [floats(x) for x in [first, data[7*round_bytes:]]]
    squared_error = math.fsum((float(a)-float(b))**2 for a, b in zip(gpu, cpu))
    cpu_norm = math.fsum(float(x)**2 for x in cpu)
    gpu_norm = math.fsum(float(x)**2 for x in gpu)
    assert cpu_norm > 0 and gpu_norm > 0
    dot = math.fsum(float(a)*float(b) for a, b in zip(gpu, cpu))
    cpu_error = dict(maximum_absolute=max(abs(float(a)-float(b)) for a, b in zip(gpu, cpu)),
                     normalized_RMSE=math.sqrt(squared_error/cpu_norm),
                     cosine_similarity=dot/math.sqrt(cpu_norm*gpu_norm),
                     scalar_count=len(gpu), teacher_forced_equal_contexts=True)
    cpu_error['passed'] = cpu_error['maximum_absolute'] <= .5 and cpu_error['normalized_RMSE'] <= .01 and cpu_error['cosine_similarity'] >= .999
    def argmax(values, start):
        return max(range(nv), key=lambda i: values[start+i])
    cpu_error['greedy_argmax_agreement'] = sum(argmax(gpu, i*nv) == argmax(cpu, i*nv) for i in range(33))
    cpu_error['greedy_argmax_positions'] = 33
    warm = samples[2:7]
    perf = dict(prefill_ns=[int(s['prefill_ns']) for s in warm], decode_ns=[int(s['decode_ns']) for s in warm],
                decode_calls_ns=[int(s['decode_calls_ns']) for s in warm])
    assert all(x > 0 for key in perf for x in perf[key])
    perf.update(prefill_tokens_per_second=64e9/statistics.median(perf['prefill_ns']),
                decode_tokens_per_second=32e9/statistics.median(perf['decode_ns']))
    public = dict(status='passed', warm_samples=5, warmup_samples=2, process_launches=1,
                  model_load_ns=int(ready['load_ns']), offloaded_layers=int(ready['offloaded']),
                  placement={k: int(v) for k, v in placement.items()},
                  memory_snapshots=[{k: int(v) if v.isdigit() else v for k, v in row.items()} for row in rows(text, 'MEMORY')],
                  configuration={k: int(v) if v.isdigit() else v for k, v in config.items()},
                  performance=perf, CPU_reference=cpu_error, numeric_vectors_per_round=33,
                  saved_scalar_count=len(data)//4, full_GPU_repeat_equality=True)
    public['persistent_cache_disabled']=bool(cache)
    return public, data[:7*round_bytes], samples[0]['tokens_fnv64']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arm in ('control', 'candidate'):
        p.add_argument('--'+arm+'-log', type=Path, required=True)
        p.add_argument('--'+arm+'-vectors', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    control, cv, ct = parse(a.control_log, a.control_vectors)
    candidate, bv, bt = parse(a.candidate_log, a.candidate_vectors)
    assert control['configuration'] == candidate['configuration']
    assert control['offloaded_layers'] == candidate['offloaded_layers']
    exact = cv == bv and ct == bt
    result = dict(schema='ps5-native-vulkan-LLM-qualification-v1',
                  llama_commit='04f7226a2c12c7f382c545a6db5a034266aa53cb',
                  model='stories15M-q4_0.gguf',
                  model_sha256='66967fbece6dbe97886593fdbb73589584927e29119ec31f08090732d1861739',
                  control=control, candidate=candidate, GPU_A_B_exact_equal=exact,
                  compared_GPU_scalars=len(cv)//4,
                  CPU_reference_limits=dict(maximum_absolute=.5, normalized_RMSE=.01, minimum_cosine=.999),
                  production_model_qualified=False, independent_performance_pairs=1,
                  performance_evidence='exploratory_single_process_per_arm', CI=False)
    result['passed'] = exact and control['CPU_reference']['passed'] and candidate['CPU_reference']['passed']
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({k: result[k] for k in ['passed', 'GPU_A_B_exact_equal', 'compared_GPU_scalars']}))
    print(json.dumps({arm: result[arm]['performance'] for arm in ['control', 'candidate']}, indent=2))
    assert result['passed'], 'LLM qualification failed; preserve both artifacts and restore the original service'


if __name__ == '__main__':
    main()
