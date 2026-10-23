# SPDX-License-Identifier: MIT
"""Validate the explicit PS5 profile without inventing GPU capabilities."""
import argparse
import hashlib
import json
from pathlib import Path

from build_checks import require

EVIDENCE = {'upstream-console-observation', 'upstream-derived-model', 'public-specification',
            'provisional-model', 'upstream-native-abi', 'historical-downstream-bounded-observation',
            'source-implementation', 'upstream-negative-observation',
            'not-exposed-no-positive-qualification', 'not-implemented', 'unavailable'}


def validate(value):
    require(value.get('schema') == 'ps5-hardware-profile-v1' and
            value.get('profile') == 'original-ps5-compat-v1' and
            value.get('profile_revision') == 1, 'Unsupported PS5 hardware profile')
    traits = value['traits']
    for name, trait in traits.items():
        require(trait.get('evidence') in EVIDENCE, 'Unknown capability evidence class: ' + name)
    for name in ['accelerated_dot_product', 'flat_scratch', 'bf16_matrix',
                 'mfma_wmma', 'independent_async_compute']:
        require(traits[name]['value'] is False, 'An unqualified feature cannot be enabled: ' + name)
    for name, expected in [('page_bytes', 16384), ('address32_hi', 2),
                           ('gpu_address_bits', 47), ('timestamp_frequency_khz', 100000)]:
        require(traits[name]['value'] == expected, 'Inconsistent PS5 platform trait: ' + name)
    require(traits['hardware_busy_and_bandwidth_counters']['value'] is None,
            'Unavailable hardware counters cannot be reported as measured utilization')
    canonical = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(canonical).hexdigest()


def header(value):
    validate(value)
    return '''/* SPDX-License-Identifier: MIT */
#ifndef RADV_PS5_CAPABILITIES_H
#define RADV_PS5_CAPABILITIES_H
#define RADV_PS5_CAPABILITY_PROFILE_REVISION 1
#if defined(RADV_PS5_SELECTED_HARDWARE_REVISION) && RADV_PS5_SELECTED_HARDWARE_REVISION != 1
#error "The selected PS5 hardware revision has no qualified compatibility profile"
#endif
/* Public topology values are provisional scheduling inputs, not new measurements. */
#define RADV_PS5_PROFILE_ACTIVE_CU 36
#define RADV_PS5_PROFILE_SHADER_ENGINES 2
#define RADV_PS5_PROFILE_CLOCK_KHZ 100000
#define RADV_PS5_PROFILE_EXTERNAL_REV 0x28
#define RADV_PS5_PROFILE_GFX1013_REV 0x82
#define RADV_PS5_PROFILE_GB_ADDR_CONFIG 0x00100044
_Static_assert(RADV_PS5_PAGE_BYTES == 16384, "PS5 page contract changed");
_Static_assert(RADV_PS5_ADDRESS32_HI == 2, "PS5 shader address window changed");
_Static_assert(RADV_PS5_GPU_ADDRESS_LIMIT == (UINT64_C(1) << 47), "PS5 GPU address contract changed");
#endif
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', type=Path, default=Path(__file__).with_name('ps5_capabilities.json'))
    args = parser.parse_args()
    print(json.dumps(dict(profile_sha256=validate(json.loads(args.profile.read_text())), console_execution=False)))
