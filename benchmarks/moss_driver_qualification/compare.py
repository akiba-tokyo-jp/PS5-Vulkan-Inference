#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline driver-only MOSS comparison; no console/API/CI operation.

Consumes the existing service benchmark's private summaries, PNGs and complete
engine captures. Publishes selected counters only, never prompts or raw logs.
"""
import argparse
import json
import math
from pathlib import Path
import statistics
import struct
import zlib


def png(path):
    data = path.read_bytes()
    assert 0 < len(data) < 16*1024*1024 and data[:8] == b'\x89PNG\r\n\x1a\n'
    at, compressed, header, ended = 8, bytearray(), None, False
    while at < len(data):
        n, = struct.unpack('>I', data[at:at+4])
        kind, body = data[at+4:at+8], data[at+8:at+8+n]
        crc, = struct.unpack('>I', data[at+8+n:at+12+n])
        assert zlib.crc32(kind+body)&0xffffffff == crc
        if kind == b'IHDR':
            assert header is None
            header = struct.unpack('>IIBBBBB', body)
        if kind == b'IDAT':
            compressed.extend(body)
        at += n+12
        if kind == b'IEND':
            assert n == 0
            ended = True
            break
    assert ended and at == len(data) and header and header[:3] == (1024, 1024, 8)
    assert header[3] in (2, 6) and header[4:] == (0, 0, 0)
    channels = 3 if header[3] == 2 else 4
    expected = 1024*(1+1024*channels)
    decoder = zlib.decompressobj()
    scanlines = decoder.decompress(compressed, expected+1)
    assert decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data and len(scanlines) == expected
    assert all(scanlines[i*(1024*channels+1)] <= 4 for i in range(1024))
    return header, scanlines, data


def engine_rows(path):
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            rows.append(value)
    starts = [i for i, r in enumerate(rows) if r.get('event') == 'engine_configured']
    assert starts
    return rows[starts[-1]:]


def parse(directory, engine):
    summary = json.loads((directory/'summary.private.json').read_text(encoding='utf-8'))
    assert summary['count'] == 5 and summary['warmup_count'] == 1 and summary['automatic_retries'] == 0
    times = summary['seconds']
    assert len(times) == 5 and all(math.isfinite(t) and t > 0 for t in times)
    images = [png(directory/(f'{i:02d}-'+('warmup' if i == 0 else 'warm')+'.png')) for i in range(6)]
    same_scanlines = all(x[:2] == images[0][:2] for x in images)
    rows = engine_rows(engine)
    results = [r for r in rows if r.get('event') == 'generation_result']
    assert len(results) == 6
    counters = []
    fields = ['actual_steps', 'q4_matrix_recorded_f32acc', 'q4_matrix_recorded_f16acc',
              'q4_matrix_accumulation_invalid', 'finite_checked_dit_outputs',
              'finite_checked_vae_outputs', 'nonfinite_values', 'moss_lora_used_tensors',
              'moss_lora_skipped_tensors', 'owned_direct_data_reserved_bytes',
              'owned_direct_data_used_bytes', 'owned_direct_data_peak_used_bytes',
              'owned_direct_data_free_bytes', 'cpu_clip_shared_direct_live_bytes']
    for r in results:
        assert r['success'] and r['gpu_used'] and r['width'] == r['height'] == 1024 and r['seed'] == 20261020
        assert r['sampler'] == 'euler' and r['cfg_scale'] == 1 and r['flow_shift'] == 5
        assert r['custom_sigmas'] == [1, .910, .717, .024, 0] and r['custom_sigmas_second_flow_shift'] is False
        assert r['actual_steps'] == r['finite_checked_dit_outputs'] == 4 and r['finite_checked_vae_outputs'] >= 1
        assert r['q4_matrix_recorded_f32acc'] == 672 and r['q4_matrix_recorded_f16acc'] == r['q4_matrix_accumulation_invalid'] == r['nonfinite_values'] == 0
        assert r['moss_lora_application_verified'] and r['moss_lora_used_tensors'] == 504 and r['moss_lora_skipped_tensors'] == 0
        assert r['moss_f32_accumulation'] and not r['owned_direct_data_fault_retained'] and r['cpu_clip_shared_direct_live_bytes'] == 0
        assert r['owned_direct_data_reserved_bytes'] == 10*1024**3
        assert r['owned_direct_data_used_bytes']+r['owned_direct_data_free_bytes'] == r['owned_direct_data_reserved_bytes']
        counters.append({k: r[k] for k in fields})
    used = [r['owned_direct_data_used_bytes'] for r in counters[1:]]
    public = dict(status='passed', process_launches=1, warm_samples=5, warmup_samples=1,
                  warm_generation_seconds=times, warm_median_seconds=statistics.median(times),
                  cold_generation_seconds=results[0]['seconds_including_initial_model_load'],
                  repeated_lossless_scanlines_identical=same_scanlines,
                  generation_counters=counters,
                  warm_owned_pool_usage_stable=len(set(used)) == 1,
                  warm_owned_pool_usage_range_bytes=max(used)-min(used),
                  GPU_VRAM_counter_available=False, CPU_peak_and_pool_are_not_additive=True,
                  application_source_changed=False)
    return public, images


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arm in ('control', 'candidate'):
        p.add_argument('--'+arm+'-dir', type=Path, required=True)
        p.add_argument('--'+arm+'-engine', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    control, ci = parse(a.control_dir, a.control_engine)
    candidate, bi = parse(a.candidate_dir, a.candidate_engine)
    scanline_equal = all(x[:2] == y[:2] for x, y in zip(ci, bi))
    byte_equal = all(x[2] == y[2] for x, y in zip(ci, bi))
    result = dict(schema='ps5-MOSS-driver-qualification-v1', model='MOSS-Image',
                  width=1024, height=1024, steps=4, seed=20261020, sampler='euler', cfg_scale=1,
                  flow_shift=5, sigmas=[1, .910, .717, .024, 0],
                  control=control, candidate=candidate,
                  all_six_A_B_lossless_scanlines_equal=scanline_equal, all_six_A_B_PNG_bytes_equal=byte_equal,
                  independent_performance_pairs=1, performance_evidence='exploratory_single_process_per_arm',
                  historical_WAI_117_600_seconds_used_as_control=False, CI=False)
    result['warm_median_change_percent'] = 100*(candidate['warm_median_seconds']/control['warm_median_seconds']-1)
    result['passed'] = scanline_equal and control['repeated_lossless_scanlines_identical'] and candidate['repeated_lossless_scanlines_identical']
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({k: result[k] for k in ['passed', 'all_six_A_B_lossless_scanlines_equal', 'warm_median_change_percent']}))
    print(json.dumps({arm: result[arm]['warm_generation_seconds'] for arm in ['control', 'candidate']}))
    assert result['passed'], 'MOSS driver regression failed; preserve evidence and restore the original artifact'


if __name__ == '__main__':
    main()
