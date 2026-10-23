#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare bounded future numeric fixtures and check CPU references only."""
import argparse
import json
import math
from pathlib import Path
import random
import struct
from build_checks import require


def f32(value):
    try:
        return struct.unpack('<f', struct.pack('<f', value))[0]
    except OverflowError:
        return math.copysign(math.inf, value)


def half_reference(bits):
    sign, exponent, fraction = bits >> 15, bits >> 10 & 31, bits & 1023
    if exponent == 31:
        return math.nan if fraction else math.copysign(math.inf, -1 if sign else 1)
    value = math.ldexp(fraction if exponent == 0 else 1024 + fraction, -24 if exponent == 0 else exponent - 25)
    return math.copysign(value, -1 if sign else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    require(not args.out.exists(), 'Reference output must be fresh')
    args.out.mkdir(parents=True)
    for bits in range(65536):
        a, b = half_reference(bits), struct.unpack('<e', struct.pack('<H', bits))[0]
        require(math.isnan(a) and math.isnan(b) or struct.pack('<f', a) == struct.pack('<f', b), 'Half reference mismatch')
    selected = []
    accumulators = [0, 1, 0x7fffffff, 0xffffffff]
    count = 0
    for a in range(256):
        for b in range(256):
            av = bytes([a, a ^ 0x55, a ^ 0xaa, a ^ 0xff])
            bv = bytes([b ^ 0xff, b ^ 0xaa, b ^ 0x55, b])
            for signed in (False, True):
                for accum in accumulators:
                    expected = (accum + sum(int.from_bytes(av[i:i+1], 'little', signed=signed) * int.from_bytes(bv[i:i+1], 'little', signed=signed) for i in range(4))) & 0xffffffff
                    def decode(x): return x - 256 if signed and x & 128 else x
                    actual = (accum + sum(decode(x) * decode(y) for x, y in zip(av, bv))) & 0xffffffff
                    require(actual == expected, 'Packed dot reference mismatch')
                    if a in (0, 127, 128, 255) and b in (0, 127, 128, 255) and accum == 0:
                        selected.append(dict(reference='signed-dot4' if signed else 'unsigned-dot4', a_le_hex=av.hex(), b_le_hex=bv.hex(), accumulator=accum, expected_u32=expected, console_support_qualified=False))
                    count += 1
    rng = random.Random(0xC12)
    half_inputs = [0, 0x8000, 1, 0x8001, 0x3c00, 0xbc00, 0x7bff, 0xfbff, 0x7c00, 0xfc00, 0x7e00]
    half_dot = []
    for case in range(4096):
        v = [half_inputs[(case + i) % len(half_inputs)] if case < 32 else rng.randrange(65536) for i in range(4)]
        a, b, c, d = map(half_reference, v)
        value = f32(f32(a * b) + f32(c * d))
        half_dot.append(dict(input_half_bits=v, expected_f32_bits=None if math.isnan(value) else struct.pack('<f', value).hex(), expected_nan=math.isnan(value)))
    # This contract intentionally states a sequential F32 reference. It does not
    # assert the rounding/accumulation semantics of any unsupported GPU dot form.
    result = dict(schema='ps5-cpu-instruction-references-v1', half_conversion_crosschecks=65536,
        packed_dot_cpu_crosschecks=count, sequential_half_dot_references_prepared=len(half_dot),
        half_dot_reference_contract='F16 widening, two separately rounded F32 products, F32 add; GPU dot equivalence unqualified',
        hardware_execution=False, capability_changes=0, limited_future_cases=selected[:32] + half_dot[:32],
        future_execution_requires_fresh_owner_authorization=True, upstream_unsigned_dot_negative_retained=True,
        unsupported_ISA_remains_disabled=True)
    (args.out / 'references.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k.endswith('crosschecks') or k.endswith('prepared')}))


if __name__ == '__main__':
    main()
