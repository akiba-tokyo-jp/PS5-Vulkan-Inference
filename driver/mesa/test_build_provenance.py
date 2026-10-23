#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual canonical input identity checks; no native execution."""
from pathlib import Path
import unittest
from build_provenance import canonical_command,canonical_path,digest,prefix_maps


class Provenance(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parent

    def test_identity_is_order_independent(self):
        self.assertEqual(digest(dict(a=1,b=2)),digest(dict(b=2,a=1)))

    def test_changed_semantics_changes_identity(self):
        self.assertNotEqual(digest(dict(flag='-DFEATURE=1')),digest(dict(flag='-DFEATURE=0')))

    def test_generated_source_uses_longest_root(self):
        roots=dict(work=self.root,generated=self.root/'build')
        self.assertEqual(canonical_path(self.root/'build/x.h',roots),'generated/x.h')

    def test_output_locations_do_not_change_compile_identity(self):
        left=['clang','-Iinc','-c','a.c','-o','first.o','-MF','first.d','-DNDEBUG']
        right=['clang','-Iinc','-c','a.c','-o','other.o','-MF','other.d','-DNDEBUG']
        roots=dict(source=self.root)
        self.assertEqual(canonical_command(left,self.root,roots),canonical_command(right,self.root,roots))

    def test_optimization_flags_are_retained(self):
        roots=dict(source=self.root)
        left=canonical_command(['clang','-c','a.c','-O2'],self.root,roots)
        right=canonical_command(['clang','-c','a.c','-O3'],self.root,roots)
        self.assertNotEqual(left,right)

    def test_real_prefixes_have_stable_destinations(self):
        maps=prefix_maps(self.root,self.root/'overlay',self.root/'build',self.root/'sdk')
        self.assertIn('-fdebug-compilation-dir=/ps5-driver-build',maps)
        self.assertEqual(sum(x.endswith('=/ps5-driver-source') for x in maps),2)


if __name__=='__main__':
    unittest.main()
