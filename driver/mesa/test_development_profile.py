# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import unittest
from build_checks import BuildInputError
from build_development_profile import selection
from patch_plan import validate


class DevelopmentProfiles(unittest.TestCase):
    def setUp(self):
        self.folder=Path(__file__).parent

    def test_every_profile_is_explicit_and_has_safety_followups(self):
        profiles=json.loads((self.folder/'development_profiles.json').read_text())['profiles']
        for name in profiles:
            patches,defines=selection(name)
            self.assertIn('0016-ps5-limit-reused-command-capacity.patch',patches)
            self.assertIn('0014-ps5-checked-cleanup-adapter-contract.patch',patches)
            self.assertIn('0011-ps5-keep-persistent-caches-disabled.patch',patches)
            self.assertNotIn('RADV_PS5_EXPERIMENT_TELEMETRY=1',defines)

    def test_telemetry_is_a_distinct_explicit_define(self):
        plain,base=selection('offline-integrated-control')
        observed,defines=selection('offline-integrated-control',True)
        self.assertEqual(plain,observed)
        self.assertEqual(defines,base+['RADV_PS5_EXPERIMENT_TELEMETRY=1'])

    def test_unknown_profile_rejected(self):
        with self.assertRaises(BuildInputError):
            selection('automatic-latest')

    def test_required_capacity_fix_cannot_be_omitted(self):
        patches,_=selection('offline-integrated-control')
        patches.remove('0016-ps5-limit-reused-command-capacity.patch')
        registry=json.loads((self.folder/'patch_lifecycle.json').read_text())
        with self.assertRaises(BuildInputError):
            validate(registry,self.folder/'patches',patches)


if __name__=='__main__':
    unittest.main()
