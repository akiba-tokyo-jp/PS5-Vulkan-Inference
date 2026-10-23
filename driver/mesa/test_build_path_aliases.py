#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Owned Windows junction fixtures for captured compiler path semantics."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from build_checks import BuildInputError
from build_idle_marker import ROOT
from build_plan import absolute,dependency_build_directory,dependency_report,make_dependencies


@unittest.skipUnless(os.name=='nt','Real Windows junction semantics require Windows')
class BuildPathAliases(unittest.TestCase):
    def setUp(self):
        import _winapi
        self.allowed=(ROOT/'.local').resolve()
        self.allowed.mkdir(exist_ok=True)
        self.root=Path(tempfile.mkdtemp(prefix='path-alias-',dir=self.allowed)).resolve()
        self.logical=self.root/'logical'
        self.physical=self.root/'archived'
        (self.physical/'build/gpu/radv').mkdir(parents=True)
        self.logical.mkdir()
        try:
            _winapi.CreateJunction(str(self.physical/'build'),str(self.logical/'build'))
        except PermissionError:
            self.assertTrue(self.root.is_relative_to(self.allowed))
            shutil.rmtree(self.root)
            self.skipTest('This execution sandbox denies task-owned Windows junction creation')
        self.build=self.logical/'build/gpu/radv'
        self.db=self.build/'compile_commands.json'
        self.db.write_text('[]\n')
        self.vendor=self.logical/'vendor'
        self.vendor.mkdir()
        (self.vendor/'helper.h').write_text('#define VALUE 41\n')
        (self.build/'generated.h').write_text('#define GENERATED 1\n')
        self.entries=[dict(directory=str(self.build))]

    def tearDown(self):
        # The temporary root and junction target are both owned fixture paths.
        self.assertTrue(self.root.is_relative_to(self.allowed))
        self.assertEqual((self.logical/'build').resolve(),self.physical/'build')
        os.rmdir(self.logical/'build')
        shutil.rmtree(self.root)

    def test_parent_paths_preserve_logical_source_and_physical_generated_files(self):
        self.assertNotEqual(self.build,self.build.resolve())
        self.assertEqual(absolute('../../../vendor/helper.h',self.build),self.vendor/'helper.h')
        self.assertEqual(absolute('generated.h',self.build),self.physical/'build/gpu/radv/generated.h')
        self.assertEqual((self.build/'../../../vendor/helper.h').read_text(),'#define VALUE 41\n')

    def test_canonical_database_retains_declared_logical_directory(self):
        self.assertEqual(dependency_build_directory(self.entries,self.db.resolve()),self.build)
        self.assertFalse(absolute('../../../vendor/helper.h',self.db.resolve().parent).is_file())

    def test_lexical_dot_components_are_normalized_before_alias_resolution(self):
        entries=self.entries+[dict(directory=str(self.build/'.'))]
        self.assertEqual(dependency_build_directory(entries,self.db.resolve()),self.build)

    def test_multiple_logical_aliases_are_not_guessed(self):
        entries=self.entries+[dict(directory=str(self.build.resolve()))]
        with self.assertRaises(BuildInputError):dependency_build_directory(entries,self.db)

    def test_unrelated_build_directory_is_rejected(self):
        with self.assertRaises(BuildInputError):dependency_build_directory([dict(directory=str(self.vendor))],self.db)

    def test_empty_relative_or_missing_declarations_are_rejected(self):
        for entries in ([],[{}],[dict(directory='relative/build')],[dict(directory=None)]):
            with self.subTest(entries=entries),self.assertRaises(BuildInputError):
                dependency_build_directory(entries,self.db)

    def test_captured_report_mixed_paths_include_generated_dependencies(self):
        directory=dependency_build_directory(self.entries,self.db.resolve())
        text='unit.o: #deps 3, deps mtime 1 (VALID)\n    ../../../vendor/helper.h\n    generated.h\n    '+str(self.vendor/'helper.h').replace('\\','/')+'\n'
        # The parser correctly rejects duplicated aliases instead of hiding count drift.
        with self.assertRaises(BuildInputError):dependency_report(text,directory)
        text='unit.o: #deps 2, deps mtime 1 (VALID)\n    ../../../vendor/helper.h\n    generated.h\n'
        parsed=dependency_report(text,directory)
        self.assertEqual(parsed[absolute('unit.o',directory)],{self.vendor/'helper.h',absolute('generated.h',directory)})

    def test_fresh_make_dependencies_use_the_same_logical_working_directory(self):
        self.assertEqual(make_dependencies('unit.o: ../../../vendor/helper.h generated.h\n',self.build),
                         {self.vendor/'helper.h',absolute('generated.h',self.build)})

    def test_actual_pc_compiler_and_os_open_agree_on_logical_relative_paths(self):
        clang=ROOT.parents[1]/'toolchain/llvm-mingw-20261006-ucrt-x86_64/bin/clang.exe'
        self.assertTrue(clang.is_file(),'Expected installed PC compiler for this manual qualification')
        wrong=self.physical/'vendor'
        wrong.mkdir()
        (wrong/'helper.h').write_text('#error A physical alias must not select this header\n')
        (self.vendor/'unit.c').write_text('#include "helper.h"\n#include "generated.h"\nint proof = VALUE + GENERATED;\n')
        process=subprocess.run([str(clang),'-I../../../vendor','-I.','-c','../../../vendor/unit.c','-o','unit.o'],
                               cwd=self.build,capture_output=True)
        self.assertEqual(process.returncode,0,process.stderr.decode(errors='replace'))
        self.assertEqual((self.build/'unit.o').read_bytes()[:2],b'\x64\x86')


if __name__=='__main__':
    unittest.main()
