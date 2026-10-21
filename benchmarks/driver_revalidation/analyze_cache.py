#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Review isolated cache restart evidence offline, without activating a cache."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def rows(text, prefix):
    return [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in text.splitlines()
            if line.startswith(prefix + ' ')]


def parse(folder, phase):
    log = folder / 'probe.private.log'
    text = log.read_text()
    assert text.splitlines()[-1] == 'END status=passed failures=0'
    assert not rows(text, 'FAIL')
    identity, = rows(text, 'CACHE_ID')
    start, = rows(text, 'CACHE_START')
    serialized, = rows(text, 'CACHE_SERIALIZED')
    invalid, = rows(text, 'CACHE_INVALID_ID')
    feedback, = rows(text, 'CACHE_FEEDBACK')
    pipelines = rows(text, 'CACHE_PIPELINE')
    assert start['phase'] == serialized['phase'] == feedback['phase'] == phase
    assert serialized['header_matches'] == invalid['rejected_payload'] == invalid['empty_cache_data_exact'] == '1'
    assert int(invalid['serialized_bytes']) == int(invalid['empty_serialized_bytes']) >= int(invalid['header_bytes']) >= 32
    assert len(pipelines) == int(feedback['calls']) > 0
    assert [int(row['index']) for row in pipelines] == list(range(1, len(pipelines) + 1))
    assert all(row['result'] == '0' for row in pipelines)
    assert sum(int(row['feedback_valid']) for row in pipelines) == int(feedback['valid'])
    assert sum(int(row['application_cache_hit']) for row in pipelines) == int(feedback['application_hits'])
    matrix, numeric = rows(text, 'HMEASURE'), rows(text, 'HMIX')
    assert len(matrix) == 176 and len(numeric) == 16
    assert all(row['mismatches'] == '0' for row in matrix + numeric)
    data = (folder / 'pipeline-cache.private.bin').read_bytes()
    assert len(data) >= 32 and data[16:32].hex() == identity['uuid']
    return dict(identity=identity, start=start, serialized=serialized, invalid_identity=invalid,
                feedback=feedback, pipeline_feedback=pipelines,
                log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
                pipeline_file_bytes=len(data), pipeline_file_sha256=hashlib.sha256(data).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--case-suffix', default='a01')
    args = parser.parse_args()
    profiles = {}
    for name in ['control', 'cumulative']:
        assert re.fullmatch(r'a[0-9]{2}', args.case_suffix)
        cold = parse(args.evidence_root / f'reval-cache-{name}-cold-{args.case_suffix}/startup-minimal', 'cold')
        restart = parse(args.evidence_root / f'reval-cache-{name}-restart-{args.case_suffix}/startup-minimal', 'restart')
        assert cold['identity'] == restart['identity']
        assert cold['start']['input_bytes'] == '0'
        assert int(restart['start']['input_bytes']) == cold['pipeline_file_bytes']
        assert cold['pipeline_file_sha256'] == restart['pipeline_file_sha256']
        assert len(cold['pipeline_feedback']) == len(restart['pipeline_feedback'])
        additional_hits = [int(b['index']) for a, b in zip(cold['pipeline_feedback'], restart['pipeline_feedback'])
                           if a['application_cache_hit'] == '0' and b['application_cache_hit'] == '1']
        profiles[name] = dict(cold=cold, restart=restart, same_profile_restart_input_exact=True,
                              incompatible_UUID_rejected=True,
                              restart_additional_application_hit_indices=additional_hits,
                              nonempty_cache_imported=int(restart['start']['imported_serialized_bytes']) > 32,
                              independent_processes_per_phase=1,
                              cache_speedup_statistically_qualified=False)
    separated = profiles['control']['cold']['identity']['uuid'] != profiles['cumulative']['cold']['identity']['uuid']
    result = dict(schema='ps5-isolated-cache-revalidation-v1', profiles=profiles,
                  compiler_profile_cache_UUIDs_differ=separated,
                  production_cache_release_gate_passed=separated and all(
                      record['nonempty_cache_imported'] and record['restart_additional_application_hit_indices']
                      for record in profiles.values()),
                  production_cache_activated=False,
                  disk_cache_requested=True, disk_cache_speedup_separately_qualified=False, CI=False)
    with args.out.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(dict(compiler_profile_cache_UUIDs_differ=separated,
                          production_cache_release_gate_passed=result['production_cache_release_gate_passed'],
                          production_cache_activated=False, CI=False)))


if __name__ == '__main__':
    main()
