#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual full-header dependency mode checks; no GPU or console."""
import unittest
from build_checks import BuildInputError
from build_plan import full_dependency_command


class FullDependencies(unittest.TestCase):
    def test_incomplete_mode_is_replaced_and_output_is_unique(self):
        old=['clang','-MMD','-MP','-MF','old.d','-c','unit.c','-o','unit.o']
        new=full_dependency_command(old,'complete.d')
        self.assertNotIn('-MMD',new)
        self.assertNotIn('-MP',new)
        self.assertEqual(new.count('-MD'),1)
        self.assertEqual(new.count('-MF'),1)
        self.assertEqual(new[-3:],['-MD','-MF','complete.d'])
        self.assertEqual(new[:5],['clang','-c','unit.c','-o','unit.o'])

    def test_missing_joined_and_multiple_outputs_are_normalized(self):
        for command in [['clang','-c','unit.c'],
                        ['clang','-MD','-MFold.d','-c','unit.c'],
                        ['clang','-MD','-MF','a.d','-MFb.d','-c','unit.c']]:
            with self.subTest(command=command):
                new=full_dependency_command(command,'new.d')
                self.assertEqual(new.count('-MD'),1)
                self.assertEqual(new.count('-MF'),1)
                self.assertEqual(new[-1],'new.d')

    def test_dependency_only_and_forwarded_modes_rejected(self):
        for flag in ['-M','-MM','-MG','-dependency-file','-dependency-target',
                     '-Wp,-MMD,old.d','-Wp,-MFold.d']:
            with self.subTest(flag=flag),self.assertRaises(BuildInputError):
                full_dependency_command(['clang',flag,'-c','unit.c'],'new.d')

    def test_target_and_semantic_flags_retained(self):
        command=['clang','--target=x86_64-sie-ps5','-isystem','sdk','-DNDEBUG','-O2',
                 '-MT','unit.o','-c','unit.c','-o','unit.o']
        self.assertEqual(full_dependency_command(command,'new.d')[:-3],command)

    def test_truncated_output_option_rejected(self):
        with self.assertRaises(BuildInputError):
            full_dependency_command(['clang','-MF'],'new.d')


if __name__=='__main__':
    unittest.main()
