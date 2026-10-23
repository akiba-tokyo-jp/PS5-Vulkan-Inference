#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual CPU checks for the complete-archive C/C++ compiler identity gate."""
from pathlib import Path
import tempfile
import unittest
from build_checks import BuildInputError
from build_provenance import ControlInputSnapshot,capture_compilers,digest,canonical_command


class Drivers(unittest.TestCase):
    def setUp(self):
        base=Path(__file__).resolve().parents[2]/'.local/compiler-driver-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)
        self.c=self.root/'clang.exe'
        self.cpp=self.root/'clang++.exe'
        self.c.write_bytes(b'one compiler binary')
        self.cpp.write_bytes(self.c.read_bytes())

    def tearDown(self):
        self.temp.cleanup()

    def test_single_and_sibling_drivers_share_binary_identity(self):
        single=ControlInputSnapshot()
        paired=ControlInputSnapshot()
        self.assertEqual(capture_compilers([self.c],single),
                         capture_compilers([self.c,self.cpp],paired))
        self.assertEqual(len(paired.manifest()),2)
        paired.verify()

    def test_distinct_driver_invocations_remain_semantic_inputs(self):
        roots={'toolchain':self.root}
        c=canonical_command([str(self.c),'-c','unit.c'],self.root,roots)
        cpp=canonical_command([str(self.cpp),'-c','unit.c'],self.root,roots)
        self.assertNotEqual(digest(c),digest(cpp))

    def test_different_binary_rejected(self):
        self.cpp.write_bytes(b'another toolchain')
        with self.assertRaises(BuildInputError):
            capture_compilers([self.c,self.cpp],ControlInputSnapshot())

    def test_unrelated_driver_name_rejected(self):
        other=self.root/'gcc.exe'
        other.write_bytes(self.c.read_bytes())
        with self.assertRaises(BuildInputError):
            capture_compilers([self.c,other],ControlInputSnapshot())

    def test_different_directories_rejected(self):
        other=self.root/'other'/'clang++.exe'
        other.parent.mkdir()
        other.write_bytes(self.c.read_bytes())
        with self.assertRaises(BuildInputError):
            capture_compilers([self.c,other],ControlInputSnapshot())

    def test_empty_relative_and_missing_rejected(self):
        for paths in [[],[Path('clang.exe')],[self.root/'missing.exe']]:
            with self.subTest(paths=paths),self.assertRaises(BuildInputError):
                capture_compilers(paths,ControlInputSnapshot())

    def test_each_driver_remains_guarded_against_mutation(self):
        for changed in [self.c,self.cpp]:
            self.c.write_bytes(b'one compiler binary')
            self.cpp.write_bytes(self.c.read_bytes())
            snapshot=ControlInputSnapshot()
            capture_compilers([self.c,self.cpp],snapshot)
            changed.write_bytes(b'changed after capture')
            with self.subTest(driver=changed.name),self.assertRaises(BuildInputError):
                snapshot.verify()


if __name__=='__main__':
    unittest.main()
