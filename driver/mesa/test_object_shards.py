# SPDX-License-Identifier: MIT
"""CPU partition/output-proof checks; never execute the actual driver compiler."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from build_checks import BuildInputError
from build_idle_marker import PIN,ROOT
from build_members import select_object_shard,object_path,compiled_object_records,verify_compiled_replacements,output_fields
from build_provenance import ControlInputSnapshot
from cache_identity import compiler_inputs
import build_standalone_artifact as standalone


class Shards(unittest.TestCase):
    def selection(self,count=704):
        keys=[('member-%03d.o'%i,0) for i in range(count-2)]+[('duplicate.o',0),('duplicate.o',1)]
        return {key:dict(control=key) for key in reversed(keys)}

    def args(self,**changes):
        return argparse.Namespace(**dict(dict(objects_only=True,rebuild_all=True,
                        object_shard_count=4,object_shard_index=0),**changes))

    def test_complete_strided_coverage_without_overlap_for_every_supported_count(self):
        whole=self.selection()
        for count in range(2,9):
            union=set()
            for index in range(count):
                selected,meta=select_object_shard(whole,self.args(object_shard_count=count,object_shard_index=index))
                self.assertEqual(list(selected),sorted(whole)[index::count])
                self.assertFalse(set(selected)&union)
                union.update(selected)
                self.assertEqual(meta,dict(count=count,index=index,total_member_occurrences=704))
            self.assertEqual(union,set(whole))

    def test_ordinary_build_defaults_preserve_whole_sorted_selection(self):
        whole=self.selection(5)
        selected,meta=select_object_shard(whole,argparse.Namespace())
        self.assertEqual(list(selected),sorted(whole))
        self.assertIsNone(meta)

    def test_bad_shard_arguments_fail_closed(self):
        cases=[dict(rebuild_all=False),dict(object_shard_count=None),dict(object_shard_index=None),
               dict(object_shard_count=1),dict(object_shard_count=9),dict(object_shard_count=True),
               dict(object_shard_count=2.0),dict(object_shard_index=True),dict(object_shard_index=-1),
               dict(object_shard_index=4),dict(objects_only='yes'),dict(objects_only=False),
               dict(objects_only=False,object_shard_count=None),dict(objects_only=False,object_shard_index=None)]
        for change in cases:
            with self.subTest(change=change),self.assertRaises(BuildInputError):
                select_object_shard(self.selection(),self.args(**change))
        with self.assertRaises(BuildInputError): select_object_shard(self.selection(3),self.args())

    def test_duplicate_occurrence_output_names_are_explicit(self):
        root=Path('output')
        self.assertEqual(object_path(root,('same.o',0)),root/'same.o')
        self.assertEqual(object_path(root,('same.o',2)),root/'occurrence-2/same.o')

    def fixture(self):
        base=ROOT/'.local/object-shard-checks'
        base.mkdir(parents=True,exist_ok=True)
        return tempfile.TemporaryDirectory(dir=base)

    def test_object_records_bind_exact_bytes_and_final_control_checks(self):
        with self.fixture() as directory:
            root=Path(directory)
            keys={('same.o',0):{},('same.o',1):{}}
            objects=[object_path(root,key) for key in sorted(keys)]
            for index,obj in enumerate(objects):
                obj.parent.mkdir(parents=True,exist_ok=True)
                obj.write_bytes(b'\x7fELF'+bytes([index+1])*8)
            controls=ControlInputSnapshot()
            records=compiled_object_records(keys,objects,controls)
            for key,obj,record in zip(sorted(keys),objects,records):
                self.assertEqual(record,dict(member=list(key),sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),bytes=12))
            controls.verify()
            objects[0].write_bytes(b'\x7fELFchanged!')
            with self.assertRaises(BuildInputError): controls.verify()
            objects[0].write_bytes(b'not ELF')
            with self.assertRaises(BuildInputError): compiled_object_records(keys,objects,ControlInputSnapshot())

    def test_selected_replacement_cannot_silently_remain_unchanged_or_swap(self):
        with self.fixture() as directory:
            root=Path(directory)
            selected={('same.o',0):{},('same.o',1):{}}
            objects=[object_path(root,key) for key in sorted(selected)]
            for index,obj in enumerate(objects):
                obj.parent.mkdir(parents=True,exist_ok=True)
                obj.write_bytes(b'\x7fELF'+bytes([index+1]))
            after={key:hashlib.sha256(obj.read_bytes()).hexdigest() for key,obj in zip(sorted(selected),objects)}
            verify_compiled_replacements(after,selected,objects)
            unchanged=dict(after)
            unchanged[('same.o',0)]=hashlib.sha256(b'old object').hexdigest()
            with self.assertRaises(BuildInputError): verify_compiled_replacements(unchanged,selected,objects)
            swapped={('same.o',0):after[('same.o',1)],('same.o',1):after[('same.o',0)]}
            with self.assertRaises(BuildInputError): verify_compiled_replacements(swapped,selected,objects)
            with self.assertRaises(BuildInputError): verify_compiled_replacements(after,selected,objects[:1])

    def test_objects_schema_is_not_a_completed_cache_or_profile_input(self):
        row=dict(member=['same.o',0],sha256='a'*64,bytes=64)
        fields=output_fields(dict(count=2,index=0,total_member_occurrences=2),[row])
        self.assertEqual(fields['schema'],'ps5-selected-mesa-objects-v1')
        self.assertIsNone(fields['archive_sha256'])
        self.assertIsNone(fields['changed_members'])
        self.assertEqual(fields['compiled_objects'],[row])
        with self.assertRaises(BuildInputError): compiler_inputs(dict(fields,mesa_commit=PIN,source_checkout_modified=False))
        with self.assertRaises(BuildInputError): output_fields(fields['object_shard'],[row],'b'*64,[])
        with self.fixture() as directory:
            root=Path(directory)
            body=json.dumps(fields).encode()
            (root/'profile.private.json').write_bytes(body)
            with patch.object(standalone,'checked_process',side_effect=AssertionError('Object shard reached an artifact tool')):
                with self.assertRaises(BuildInputError):
                    standalone.bind_profile(root,'object-only',hashlib.sha256(body).hexdigest(),'a'*40,
                                            ControlInputSnapshot(),root/'never.exe')


if __name__=='__main__': unittest.main()
