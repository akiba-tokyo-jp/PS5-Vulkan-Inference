# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import unittest
from build_checks import BuildInputError
from patch_plan import validate


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).parent
        self.value = json.loads((self.root / 'patch_lifecycle.json').read_text())
        self.snapshot = '0001-ps5-validate-completion-snapshot.patch'
        self.q01 = '0002-ps5-monotonic-sync.patch'
        self.q02 = '0003-ps5-batch-completion-scan.patch'

    def check_plan(self, names, value=None):
        return validate(value or self.value, self.root / 'patches', names)

    def test_control_and_runtime_chain(self):
        self.assertEqual(len(self.check_plan([self.snapshot])), 1)
        self.assertEqual(len(self.check_plan([self.snapshot, self.q01, self.q02])), 3)

    def test_missing_reordered_duplicate_unknown(self):
        for names in [[self.q02], [self.snapshot, self.q02, self.q01],
                      [self.snapshot, self.snapshot], ['unknown.patch']]:
            with self.subTest(names=names), self.assertRaises(BuildInputError):
                self.check_plan(names)

    def test_conflicts(self):
        with self.assertRaises(BuildInputError):
            self.check_plan([self.snapshot, '0001-ps5-select-half-before-f32-conversion.patch',
                             '0001-ps5-combine-half-select-late-licm.patch'])

    def test_digest_and_cycle(self):
        bad = copy.deepcopy(self.value)
        bad['patches'][self.snapshot]['sha256'] = '0' * 64
        with self.assertRaises(BuildInputError):
            self.check_plan([self.snapshot], bad)
        bad = copy.deepcopy(self.value)
        bad['patches'][self.snapshot]['requires'] = [self.q02]
        with self.assertRaises(BuildInputError):
            self.check_plan([self.snapshot], bad)


if __name__ == '__main__':
    unittest.main()
