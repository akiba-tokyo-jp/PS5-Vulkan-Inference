# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import unittest
from build_checks import BuildInputError
from capability_profile import header, validate


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(Path(__file__).with_name('ps5_capabilities.json').read_text())

    def test_identity_stable_and_evidence_distinct(self):
        self.assertEqual(validate(self.profile), validate(copy.deepcopy(self.profile)))
        self.assertNotEqual(self.profile['traits']['active_compute_units']['evidence'],
                            self.profile['traits']['shader_engines']['evidence'])
        self.assertIn('SELECTED_HARDWARE_REVISION', header(self.profile))

    def test_negative_and_unknown_traits_remain_guarded(self):
        for name in ['accelerated_dot_product', 'flat_scratch', 'bf16_matrix',
                     'mfma_wmma', 'independent_async_compute', 'hardware_busy_and_bandwidth_counters']:
            value = copy.deepcopy(self.profile)
            value['traits'][name]['value'] = True
            with self.subTest(name=name), self.assertRaises(BuildInputError):
                validate(value)

    def test_revision_and_contract_mismatch(self):
        for field in ['profile', 'profile_revision', 'schema']:
            value = dict(self.profile, **{field: 'unrecognized'})
            with self.subTest(field=field), self.assertRaises(BuildInputError):
                validate(value)


if __name__ == '__main__':
    unittest.main()
