#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual canonical input identity checks; no native execution."""
from pathlib import Path
import hashlib
import tempfile
import unittest
import os
from unittest.mock import patch
from build_checks import BuildInputError,output_directory
from build_provenance import ControlInputSnapshot,UNSUPPORTED_COMPILER_ENV,canonical_command,canonical_path,digest,prefix_maps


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


class ControlInputs(unittest.TestCase):
    def setUp(self):
        base=Path(__file__).resolve().parents[2]/'.local/manual-build-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_read_bytes_and_manifest_are_captured_before_consumption(self):
        path=self.root/'change.patch'
        original=b'original patch bytes\n'
        path.write_bytes(original)
        snapshot=ControlInputSnapshot()
        captured=snapshot.read(path,'source-patch')
        snapshot.add(path,'another-role')
        snapshot.verify()
        self.assertEqual(captured,original)
        self.assertEqual(snapshot.sha256(path),hashlib.sha256(original).hexdigest())
        self.assertEqual(snapshot.manifest()[str(path.resolve())]['roles'],['another-role','source-patch'])
        path.write_bytes(b'changed after capture\n')
        self.assertEqual(captured,original)
        self.assertEqual(snapshot.sha256(path),hashlib.sha256(original).hexdigest())
        with self.assertRaises(BuildInputError):
            snapshot.verify()

    def test_each_control_input_role_rejects_content_mutation(self):
        roles=['source-patch','compile-database','dependency-report','compiler-executable',
               'archiver-executable','build-tool-source']
        paths={role:self.root/(role+'.input') for role in roles}
        for changed in roles:
            snapshot=ControlInputSnapshot()
            for role,path in paths.items():
                path.write_bytes(('original '+role).encode())
                snapshot.add(path,role)
            snapshot.verify()
            paths[changed].write_bytes(('mutated '+changed).encode())
            with self.subTest(role=changed),self.assertRaises(BuildInputError):
                snapshot.verify()

    def test_missing_or_deleted_input_rejected(self):
        path=self.root/'compiler.exe'
        snapshot=ControlInputSnapshot()
        with self.assertRaises(BuildInputError):
            snapshot.add(path,'compiler-executable')
        path.write_bytes(b'compiler')
        snapshot.add(path,'compiler-executable')
        path.unlink()
        with self.assertRaises(BuildInputError):
            snapshot.verify()

    def test_added_or_removed_build_tool_rejected(self):
        tools=self.root/'tools'
        tools.mkdir()
        original=tools/'build.py'
        original.write_text('original\n')
        snapshot=ControlInputSnapshot()
        snapshot.build_tools(tools)
        snapshot.verify()
        extra=tools/'new.py'
        extra.write_text('new\n')
        with self.assertRaises(BuildInputError):
            snapshot.verify()
        extra.unlink()
        original.unlink()
        with self.assertRaises(BuildInputError):
            snapshot.verify()

    def test_control_drift_keeps_failed_staging_private(self):
        control=self.root/'compile_commands.json'
        control.write_text('original command\n')
        snapshot=ControlInputSnapshot()
        snapshot.read(control,'compile-database')
        final=self.root/'prepared'
        with self.assertRaises(BuildInputError):
            with output_directory(final,self.root) as stage:
                stage.mkdir()
                (stage/'partial-object').write_bytes(b'not published')
                control.write_text('changed command\n')
                snapshot.verify()
        self.assertFalse(final.exists())
        self.assertTrue((stage/'partial-object').is_file())
        self.assertTrue((stage/'FAILED.private.json').is_file())

    def test_compiler_environment_overrides_rejected_before_use(self):
        for name in UNSUPPORTED_COMPILER_ENV:
            with self.subTest(name=name),patch.dict(os.environ,{name:'unreviewed-override'}),self.assertRaises(BuildInputError):
                ControlInputSnapshot()

    def test_compiler_environment_drift_rejected(self):
        snapshot=ControlInputSnapshot()
        with patch.dict(os.environ,{'CPATH':'unreviewed-override'}),self.assertRaises(BuildInputError):
            snapshot.verify()

    def test_unrelated_environment_never_read(self):
        class Environment:
            accessed=[]
            def get(self,name):
                self.accessed.append(name)
                if name not in UNSUPPORTED_COMPILER_ENV:
                    raise AssertionError('Unrelated environment was read')
                return None
        environment=Environment()
        with patch('build_provenance.os.environ',environment):
            snapshot=ControlInputSnapshot()
            snapshot.verify()
            self.assertEqual(snapshot.manifest(),{})
        self.assertEqual(set(environment.accessed),set(UNSUPPORTED_COMPILER_ENV))


if __name__=='__main__':
    unittest.main()
