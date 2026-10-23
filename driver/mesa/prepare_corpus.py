#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare independent compute fixtures and validate SPIR-V on the PC only."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
from build_checks import require,atomic_directory_output
from pc_models.corpus_paths import safe_component,case_output


def pack(kind, values):
    values = list(values)
    return struct.pack('<' + str(len(values)) + kind, *values)


def reference(case):
    validate_case(case)
    kind = case['kind']
    if kind.startswith('gemm-'):
        m, n, k = (case[name] for name in ['m', 'n', 'k'])
        left = [((i * 13) % 31 - 15) / 16 for i in range(m * k)]
        right = [((i * 7) % 29 - 14) / 16 for i in range(k * n)]
        output = [sum(left[row*k + col] * right[col*n + column] for col in range(k))
                  for row in range(m) for column in range(n)]
        storage = 'e' if kind == 'gemm-fp16-fp32' else 'f'
        return pack(storage, left), pack(storage, right), pack('f', output), (m*n+63)//64
    if kind == 'synthetic-q4-matvec':
        m, k = case['m'], case['k']
        values = [(i * 11) % 16 for i in range(m * k)]
        words = [sum(values[i+j] << (4*j) for j in range(min(8, len(values)-i)))
                 for i in range(0, len(values), 8)]
        vector = [((i * 7) % 17 - 8) / 16 for i in range(k)]
        output = [sum((values[row*k+col]-8)*vector[col] for col in range(k)) for row in range(m)]
        return pack('I', words), pack('f', vector), pack('f', output), (m+63)//64
    if kind == 'reduce-u32':
        count = case['count']
        values = [(i * 1664525 + 1013904223) & 0xffffffff for i in range(count)]
        output = [sum(values[i:i+64]) & 0xffffffff for i in range(0, count, 64)]
        return pack('I', values), pack('I', [0]), pack('I', output), (count+63)//64
    require(kind == 'strided-u32', 'Unsupported corpus operation')
    count, length, stride = (case[name] for name in ['count', 'n', 'k'])
    values = [(i * 1664525 + 1013904223) & 0xffffffff for i in range(length)]
    output = [values[(i*stride) % length] ^ 0x9e3779b9 for i in range(count)]
    return pack('I', values), pack('I', [0]), pack('I', output), (count+63)//64


def validate_case(case):
    kind=case.get('kind')
    require(isinstance(kind,str) and kind in {'gemm-fp32','gemm-fp16-fp32','synthetic-q4-matvec','reduce-u32','strided-u32'},
            'Unsupported corpus operation')
    def size(name,maximum):
        value=case.get(name)
        require(type(value)==int and 0<value<=maximum,'Invalid bounded corpus dimension: '+name)
        return value
    if kind.startswith('gemm-'):
        m,n,k=(size(name,512) for name in ['m','n','k'])
        require(m*n*k<=64*1024*1024,'Corpus arithmetic budget exceeded')
    elif kind=='synthetic-q4-matvec':
        m,k=size('m',4096),size('k',65536)
        require(size('n',1)==1 and m*k<=4*1024*1024,'Unsupported quantized matvec extent')
    elif kind=='reduce-u32':
        size('count',1024*1024)
    else:
        size('count',1024*1024)
        size('n',1024*1024)
        size('k',0xffffffff)


@atomic_directory_output
def main(args):
    require(not args.out.exists(), 'Use a fresh corpus output directory')
    corpus = json.loads(args.corpus.read_text())
    require(corpus['schema'] == 'ps5-independent-driver-corpus-v1', 'Unknown corpus schema')
    require(type(corpus.get('cases'))==list and 0<len(corpus['cases'])<=1024 and
            all(type(case)==dict for case in corpus['cases']),'Invalid bounded corpus inventory')
    ids = [case['id'] for case in corpus['cases']]
    require(all(safe_component(identifier) for identifier in ids),'Invalid corpus case path component')
    require(len(ids) == len(set(ids)), 'Duplicate corpus case')
    require(all(safe_component(case.get('shader')) and case['shader'].endswith('.comp')
                for case in corpus['cases']),'Invalid corpus shader path component')
    # Validate every case and resolved destination before any compiler/data work.
    for case in corpus['cases']:
        validate_case(case)
        case_output(args.out,case['id'])
        case_output(args.corpus.parent,case['shader'])
    args.out.mkdir(parents=True)
    shaders = {}
    for name in sorted({case['shader'] for case in corpus['cases']}):
        require(Path(name).name == name and name.endswith('.comp'), 'Invalid corpus shader path')
        source = case_output(args.corpus.parent,name)
        output = args.out / (name + '.spv')
        compiled = subprocess.run([str(args.glslc), '--target-env=vulkan1.2', '-O',
                                   str(source), '-o', str(output)], capture_output=True)
        require(compiled.returncode == 0, compiled.stderr.decode(errors='replace'))
        validated = subprocess.run([str(args.spirv_val), '--target-env', 'vulkan1.2', str(output)],
                                   capture_output=True)
        require(validated.returncode == 0, validated.stderr.decode(errors='replace'))
        shaders[name] = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                             spirv_sha256=hashlib.sha256(output.read_bytes()).hexdigest())
    results = []
    for case in corpus['cases']:
        inputs = reference(case)
        output = case_output(args.out,case['id'])
        output.mkdir()
        hashes = {}
        for filename, body in zip(['input-a.bin', 'input-b.bin', 'reference.bin'], inputs[:3]):
            (output / filename).write_bytes(body)
            hashes[filename] = dict(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        results.append(dict(case=case, dispatch_groups=inputs[3], files=hashes,
                            push_constants=[case.get(name, 0) for name in ['m', 'n', 'k', 'count']],
                            output_dtype='u32' if case['kind'].endswith('u32') else 'fp32',
                            cpu_reference='prepared', native_status='prohibited-pending'))
    result = dict(schema='ps5-independent-corpus-prepared-v1', cases=results, shaders=shaders,
                  compiler_sha256=hashlib.sha256(args.glslc.read_bytes()).hexdigest(),
                  validator_sha256=hashlib.sha256(args.spirv_val.read_bytes()).hexdigest(),
                  driver_loaded=False, GPU_execution=False, console_execution=False, CI=False)
    (args.out / 'manifest.private.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(prepared_cases=len(results), compiled_validated_shaders=len(shaders),
                         cpu_references=True, GPU_execution=False, console_execution=False, CI=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, default=Path(__file__).parent / 'corpus/corpus.json')
    for name in ['glslc', 'spirv-val', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    main(parser.parse_args())
