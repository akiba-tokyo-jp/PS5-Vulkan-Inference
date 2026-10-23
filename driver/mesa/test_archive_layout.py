# SPDX-License-Identifier: MIT
import unittest
from archive_layout import require_same_member_layout
from build_checks import BuildInputError


class ArchiveLayout(unittest.TestCase):
    def fixture(self):
        return {('first.o',0):'first',('duplicate.o',0):'duplicate-one',
                ('middle.o',0):'middle',('duplicate.o',1):'duplicate-two'}

    def test_identical_ordered_layouts_accept(self):
        before=self.fixture()
        require_same_member_layout(before,dict(before))
        require_same_member_layout(tuple(before),list(before))
        require_same_member_layout({}, {})

    def test_reordered_distinct_names_reject_despite_equal_key_sets(self):
        before=self.fixture()
        keys=list(before)
        keys[0],keys[1]=keys[1],keys[0]
        after={key:before[key] for key in keys}
        self.assertEqual(before.keys(),after.keys())
        with self.assertRaises(BuildInputError): require_same_member_layout(before,after)

    def test_duplicate_occurrence_permutation_rejects(self):
        before=self.fixture()
        keys=list(before)
        keys[1],keys[3]=keys[3],keys[1]
        after={key:before[key] for key in keys}
        self.assertEqual(before.keys(),after.keys())
        with self.assertRaises(BuildInputError): require_same_member_layout(before,after)

    def test_changed_duplicate_position_rejects_with_valid_occurrence_numbers(self):
        before=self.fixture()
        after={('first.o',0):'first',('middle.o',0):'middle',
               ('duplicate.o',0):'one',('duplicate.o',1):'two'}
        self.assertEqual(before.keys(),after.keys())
        with self.assertRaises(BuildInputError): require_same_member_layout(before,after)

    def test_missing_extra_and_renamed_member_reject(self):
        before=self.fixture()
        missing=dict(list(before.items())[:-1])
        extra=dict(before)
        extra[('duplicate.o',2)]='extra'
        renamed=dict(before)
        renamed[('renamed.o',0)]=renamed.pop(('first.o',0))
        for after in [missing,extra,renamed]:
            with self.assertRaises(BuildInputError): require_same_member_layout(before,after)

    def test_malformed_or_unordered_inventory_rejects(self):
        for bad in [set(self.fixture()),['first.o'],[('first.o',True)],
                    [('first.o',1)],[('',0)],[('first.o',0),('first.o',0)]]:
            with self.assertRaises(BuildInputError): require_same_member_layout(bad,bad)

    def test_contents_are_checked_by_separate_caller_invariants(self):
        before=self.fixture()
        after={key:'changed-body' for key in before}
        require_same_member_layout(before,after)
        self.assertNotEqual(before,after)


if __name__=='__main__': unittest.main()
