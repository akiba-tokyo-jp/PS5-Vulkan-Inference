#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual dependency isolation, drift and work-scaling checks."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from build_checks import BuildInputError
from build_provenance import file_digest
from dependency_snapshot import unit_paths,verify_dependencies


class Dependencies(unittest.TestCase):
    def setUp(self):
        base=Path(__file__).resolve().parents[2]/'.local/dependency-snapshot-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)
        self.files=[]
        for index in range(20):
            path=self.root/(str(index)+'.h')
            path.write_bytes(('input '+str(index)).encode())
            self.files.append(path)
        self.snapshot={str(path):file_digest(path) for path in self.files}

    def tearDown(self):
        self.temp.cleanup()

    def test_unit_checks_hash_only_its_dependencies(self):
        with patch('dependency_snapshot.file_digest',wraps=file_digest) as hasher:
            self.assertEqual(verify_dependencies(self.snapshot,self.files[:3]),3)
            self.assertEqual(hasher.call_count,3)

    def test_global_boundary_catches_other_unit_changes(self):
        self.files[-1].write_bytes(b'changed outside this unit')
        verify_dependencies(self.snapshot,self.files[:3])
        with self.assertRaises(BuildInputError):
            verify_dependencies(self.snapshot)

    def test_later_unit_catches_its_input_changed_before_compile(self):
        self.files[-1].write_bytes(b'changed before later unit')
        with self.assertRaises(BuildInputError):
            verify_dependencies(self.snapshot,[self.files[-1]])

    def test_relevant_change_during_compile_rejected(self):
        verify_dependencies(self.snapshot,self.files[:3])
        self.files[1].write_bytes(b'changed during compiler invocation')
        with self.assertRaises(BuildInputError):
            verify_dependencies(self.snapshot,self.files[:3])

    def test_missing_and_uncaptured_inputs_rejected(self):
        with self.assertRaises(BuildInputError):
            verify_dependencies(self.snapshot,[self.root/'not-captured.h'])
        self.files[0].unlink()
        with self.assertRaises(BuildInputError):
            verify_dependencies(self.snapshot,[self.files[0]])

    def test_overlay_and_new_patch_headers_are_prechecked(self):
        source=self.root/'source'
        overlay=self.root/'overlay'
        for directory in [source,overlay]:
            directory.mkdir()
            (directory/'source.c').write_bytes(b'source')
            (directory/'old.h').write_bytes(b'header')
        (overlay/'new.h').write_bytes(b'new header')
        item=dict(source=source/'source.c',dependencies={source/'old.h',self.files[0]})
        paths=unit_paths(item,overlay/'source.c',source,overlay,{'new.h'})
        self.assertEqual(paths,{source/'source.c',source/'old.h',overlay/'source.c',
            overlay/'old.h',overlay/'new.h',self.files[0]})

    def test_newly_discovered_dependency_is_captured_then_guarded(self):
        fresh=self.root/'new-dependency.h'
        fresh.write_bytes(b'first observed bytes')
        self.snapshot[str(fresh)]=file_digest(fresh)
        verify_dependencies(self.snapshot,[fresh])
        fresh.write_bytes(b'drift on stabilization pass')
        with self.assertRaises(BuildInputError):
            verify_dependencies(self.snapshot,[fresh])


if __name__=='__main__':
    unittest.main()
