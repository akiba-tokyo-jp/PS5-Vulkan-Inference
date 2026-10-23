#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Focused coordinator proofs; never compile or execute GPU/native driver code."""
import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import build_complete_archive as complete
from build_checks import BuildInputError
from build_idle_marker import ROOT, PIN, members


def h(data):
    return hashlib.sha256(data).hexdigest()


def elf(tag=b'test'):
    data=bytearray(64)
    data[:7]=b'\x7fELF\x02\x01\x01'
    struct.pack_into('<HHI',data,16,1,62,1)
    struct.pack_into('<H',data,52,64)
    return bytes(data)+tag


class CompleteArchive(unittest.TestCase):
    def setUp(self):
        self.local=(ROOT/'.local').resolve()
        self.local.mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='complete-tests-',dir=self.local)
        self.root=Path(self.temp.name).resolve()
        self.assertTrue(self.root.is_relative_to(self.local))
        self.keys=[('a.o',0),('b.o',0),('a.o',1),('c.o',0)]
        self.control=self.root/'input.txt'
        self.control.write_bytes(b'fixed input')
        self.common=dict(mesa_commit=PIN,base_archive_sha256='a'*64,patches=[dict(name='control.patch',sha256='b'*64)],
            experimental_defines=[],dependency_report_sha256='c'*64,downstream_revision='d'*40,
            compiler_sha256='e'*64,archiver_sha256='f'*64,compile_database_sha256='1'*64)

    def tearDown(self):
        self.assertTrue(self.root.resolve().is_relative_to(self.local))
        self.temp.cleanup()

    def shard(self,index=0):
        directory=self.root/('shard'+str(index))
        directory.mkdir()
        prepared=directory.with_name('.'+directory.name+'.partial-'+'0'*32)
        expected=complete.partition(self.keys,2,index)
        records=[]
        controls={str(self.control):dict(sha256=h(self.control.read_bytes()),roles=['source-patch'])}
        for member in expected:
            path=complete.object_path(directory,member)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(elf(str(member).encode()))
            records.append(dict(member=list(member),sha256=h(path.read_bytes()),bytes=path.stat().st_size))
            controls[str(prepared/path.relative_to(directory))]=dict(sha256=h(path.read_bytes()),roles=['compiled-object'])
        source=directory/'source/src/unit.c'
        source.parent.mkdir(parents=True)
        source.write_bytes(b'int unit;')
        manifest=dict(schema='ps5-selected-mesa-objects-v1',rebuild_all=True,archive_sha256=None,changed_members=None,
            object_shard=dict(count=2,index=index,total_member_occurrences=len(self.keys)),
            **{k:v for k,v in self.common.items() if k in ['mesa_commit','base_archive_sha256','patches','experimental_defines','dependency_report_sha256']},
            fresh_compiler_dependencies=True,source_checkout_modified=False,console_execution=False,CI=False,
            dependency_verification='global-boundaries-and-per-unit-actual-closure',dependency_file_hash_checks=7,
            compiled_objects=records,rebuilt_members=[list(k) for k in expected],
            dependency_closure_passes={name+'#'+str(occ):1 for name,occ in expected},
            dependency_snapshot_sha256={str(prepared/'source/src/unit.c'):h(source.read_bytes())},
            preparation_output_directory=str(prepared),
            provenance=dict(**{k:v for k,v in self.common.items() if k in ['downstream_revision','compiler_sha256','archiver_sha256','compile_database_sha256']},
                downstream_tracked_dirty=False,downstream_diff_sha256=h(b''),complete_dependency_inventory=True,
                control_inputs_captured_before_use=True,control_inputs_sha256=controls,console_execution=False,CI=False))
        return directory,manifest,expected

    def validate(self,directory,manifest,expected,index=0):
        return complete.validate_shard(directory,manifest,expected,index,2,len(self.keys),self.common)

    def test_strided_partitions_are_disjoint_complete(self):
        for count in [2,3,4]:
            pieces=[dict.fromkeys(complete.partition(self.keys,count,i)) for i in range(count)]
            self.assertEqual(set(complete.exact_union(self.keys,pieces)),set(self.keys))
            self.assertEqual(complete.partition(self.keys,count,0),sorted(self.keys)[::count])

    def test_parallelism_is_bounded_without_bool_aliases(self):
        for count,workers in [(1,1),(5,1),(2,0),(2,3),(True,1),(2,True)]:
            with self.subTest(count=count,workers=workers),self.assertRaises(BuildInputError):
                complete.parallelism(count,workers)
        for count in [2,3,4]:
            for workers in range(1,count+1): complete.parallelism(count,workers)

    def test_actual_objects_and_relocated_input_proofs_pass(self):
        pieces=[]
        for i in range(2):
            directory,manifest,expected=self.shard(i)
            objects,proofs=self.validate(directory,manifest,expected,i)
            self.assertTrue(proofs)
            self.assertEqual(list(objects),expected)
            pieces.append(objects)
        union=complete.exact_union(self.keys,pieces)
        self.assertEqual(union[('a.o',1)].parent.name,'occurrence-1')

    def test_partition_missing_duplicate_reordered_or_extra_rejected(self):
        directory,manifest,expected=self.shard()
        for records in [manifest['compiled_objects'][:-1],manifest['compiled_objects']*2,
                        list(reversed(manifest['compiled_objects'])),manifest['compiled_objects']+[dict(member=['extra.o',0])]]:
            value=copy.deepcopy(manifest);value['compiled_objects']=records
            with self.subTest(records=len(records)),self.assertRaises(BuildInputError): self.validate(directory,value,expected)

    def test_all_identity_fields_are_bound(self):
        directory,manifest,expected=self.shard()
        for name in ['mesa_commit','base_archive_sha256','patches','experimental_defines','dependency_report_sha256']:
            value=copy.deepcopy(manifest);value[name]='different'
            with self.subTest(field=name),self.assertRaises(BuildInputError): self.validate(directory,value,expected)
        for name in ['downstream_revision','compiler_sha256','archiver_sha256','compile_database_sha256']:
            value=copy.deepcopy(manifest);value['provenance'][name]='different'
            with self.subTest(field=name),self.assertRaises(BuildInputError): self.validate(directory,value,expected)

    def test_dirty_or_unproved_source_is_rejected(self):
        directory,manifest,expected=self.shard()
        for name,bad in [('downstream_tracked_dirty',True),('downstream_diff_sha256','a'*64),
                         ('complete_dependency_inventory',False),('control_inputs_captured_before_use',False),
                         ('console_execution',True),('CI',True)]:
            value=copy.deepcopy(manifest);value['provenance'][name]=bad
            with self.subTest(field=name),self.assertRaises(BuildInputError): self.validate(directory,value,expected)

    def test_only_explicit_completed_objects_schema_is_admitted(self):
        directory,manifest,expected=self.shard()
        for name,bad in [('schema','ps5-selected-mesa-members-v2'),('rebuild_all',False),
                         ('archive_sha256','a'*64),('changed_members',[]),('source_checkout_modified',True),
                         ('console_execution',True),('CI',True)]:
            value=copy.deepcopy(manifest);value[name]=bad
            with self.subTest(field=name),self.assertRaises(BuildInputError): self.validate(directory,value,expected)
        value=copy.deepcopy(manifest);del value['archive_sha256']
        with self.assertRaises(BuildInputError): self.validate(directory,value,expected)
        (directory/'FAILED.private.json').write_text('{}')
        with self.assertRaises(BuildInputError): self.validate(directory,manifest,expected)

    def test_incomplete_closure_and_shard_metadata_rejected(self):
        directory,manifest,expected=self.shard()
        for name,bad in [('fresh_compiler_dependencies',False),('dependency_file_hash_checks',0),
                         ('dependency_closure_passes',{}),('dependency_snapshot_sha256',{}),
                         ('object_shard',dict(count=2,index=False,total_member_occurrences=4))]:
            value=copy.deepcopy(manifest);value[name]=bad
            with self.subTest(field=name),self.assertRaises(BuildInputError): self.validate(directory,value,expected)

    def test_changed_object_bytes_or_length_rejected(self):
        directory,manifest,expected=self.shard()
        obj=complete.object_path(directory,expected[0]);original=obj.read_bytes()
        obj.write_bytes(original+b'x')
        with self.assertRaises(BuildInputError): self.validate(directory,manifest,expected)
        obj.write_bytes(original[:-1]+bytes([original[-1]^1]))
        with self.assertRaises(BuildInputError): self.validate(directory,manifest,expected)

    def test_elf_class_endian_machine_and_relocation_type_checked(self):
        directory,manifest,expected=self.shard()
        obj=complete.object_path(directory,expected[0]);original=obj.read_bytes()
        for offset,bad in [(0,0),(4,1),(5,2),(16,2),(18,3),(52,32)]:
            changed=bytearray(original);changed[offset]=bad;obj.write_bytes(changed)
            record=dict(bytes=len(changed),sha256=h(changed))
            with self.subTest(offset=offset),self.assertRaises(BuildInputError): complete.check_object(obj,record)

    def test_dependency_content_drift_rejected_after_rename(self):
        directory,manifest,expected=self.shard()
        (directory/'source/src/unit.c').write_bytes(b'changed')
        with self.assertRaises(BuildInputError): self.validate(directory,manifest,expected)

    def test_external_control_content_drift_rejected(self):
        directory,manifest,expected=self.shard()
        self.control.write_bytes(b'drifted')
        with self.assertRaises(BuildInputError): self.validate(directory,manifest,expected)

    def test_unknown_preparation_prefix_is_not_relocated(self):
        directory,manifest,expected=self.shard()
        for prefix in [str(self.root/'other'),str(directory),str(directory.with_name('.different.partial-'+'0'*32))]:
            value=copy.deepcopy(manifest);value['preparation_output_directory']=prefix
            with self.subTest(prefix=prefix),self.assertRaises(BuildInputError): self.validate(directory,value,expected)

    def test_overlapping_or_incomplete_union_rejected(self):
        with self.assertRaises(BuildInputError): complete.exact_union(self.keys,[{self.keys[0]:1},{self.keys[0]:2}])
        with self.assertRaises(BuildInputError): complete.exact_union(self.keys,[{self.keys[0]:1}])

    def test_archive_order_and_every_compiled_body_checked(self):
        paths={}
        for index,member in enumerate(self.keys):
            path=self.root/(str(index)+'.o');path.write_bytes(elf(str(index).encode()));paths[member]=path
        before={k:h(paths[k].read_bytes()) for k in self.keys}
        complete.validate_archive(before,dict(before),paths)
        with self.assertRaises(BuildInputError): complete.validate_archive(before,dict(reversed(list(before.items()))),paths)
        changed=dict(before);changed[self.keys[0]]=before[self.keys[1]]
        with self.assertRaises(BuildInputError): complete.validate_archive(before,changed,paths)

    def test_archive_change_during_member_parse_is_rejected(self):
        archive=self.root/'candidate.a';archive.write_bytes(b'first archive bytes')
        def changed(_):
            archive.write_bytes(b'changed archive bytes')
            return {}
        with patch.object(complete,'members',side_effect=changed):
            with self.assertRaises(BuildInputError): complete.verified_archive(archive,{}, {})

    def test_verified_archive_digest_is_not_recaptured_after_later_checks(self):
        archive=self.root/'candidate.a';archive.write_bytes(b'verified bytes')
        source=self.root/'consolidated';source.mkdir()
        with patch.object(complete,'members',return_value={}):
            _,verified=complete.verified_archive(archive,{}, {})
        complete.verify_output_files(archive,verified,source,{})
        archive.write_bytes(b'changed during later shard checks')
        with self.assertRaises(BuildInputError): complete.verify_output_files(archive,verified,source,{})

    def test_consolidated_source_drift_and_extra_or_missing_files_rejected(self):
        archive=self.root/'candidate.a';archive.write_bytes(b'verified archive')
        verified=h(archive.read_bytes())
        source=self.root/'consolidated';source.mkdir()
        target=source/'unit.c';target.write_bytes(b'int unit;')
        inventory={'unit.c':h(target.read_bytes())}
        complete.verify_output_files(archive,verified,source,inventory)
        target.write_bytes(b'int drift;')
        with self.assertRaises(BuildInputError): complete.verify_output_files(archive,verified,source,inventory)
        target.write_bytes(b'int unit;')
        extra=source/'extra.c';extra.write_bytes(b'int extra;')
        with self.assertRaises(BuildInputError): complete.verify_output_files(archive,verified,source,inventory)
        extra.unlink();target.unlink()
        with self.assertRaises(BuildInputError): complete.verify_output_files(archive,verified,source,inventory)

    def test_disk_preflight_requires_four_gib(self):
        with patch.object(complete.shutil,'disk_usage',return_value=SimpleNamespace(free=complete.MIN_FREE_BYTES-1)):
            with self.assertRaises(BuildInputError): complete.enough_space(self.root)
        with patch.object(complete.shutil,'disk_usage',return_value=SimpleNamespace(free=complete.MIN_FREE_BYTES)):
            self.assertEqual(complete.enough_space(self.root),complete.MIN_FREE_BYTES)

    def test_short_sibling_outputs_are_fresh_and_not_reused(self):
        paths=complete.fresh_shards(self.root,2,'123456789abc')
        self.assertTrue(all(path.parent==self.root for path in paths))
        paths[0].mkdir()
        with self.assertRaises(BuildInputError): complete.fresh_shards(self.root,2,'123456789abc')

    def test_failed_subprocess_waits_for_all_and_keeps_exit_evidence(self):
        returns=[SimpleNamespace(returncode=1,stdout=b'failed',stderr=b'error'),SimpleNamespace(returncode=0,stdout=b'done',stderr=b'')]
        with patch.object(complete.subprocess,'run',side_effect=returns) as launch:
            with self.assertRaises(BuildInputError): complete.launch_shards([['shard0'],['shard1']],self.root,1)
            self.assertEqual(launch.call_count,2)
        exits=json.loads((self.root/'shard-exits.private.json').read_text())
        self.assertEqual([r['returncode'] for r in exits],[1,0])
        self.assertTrue((self.root/'shard-0.private.log').is_file())
        self.assertFalse((self.root/'libvulkan_radeon.complete.a').exists())

    def test_sources_consolidate_only_with_identical_overlaps(self):
        first,_,_=self.shard(0);second,_,_=self.shard(1)
        collected=complete.collect_sources([first,second],self.root/'merged')
        self.assertEqual(collected,{'src/unit.c':h(b'int unit;')})
        (second/'source/src/unit.c').write_bytes(b'conflict')
        with self.assertRaises(BuildInputError): complete.collect_sources([first,second],self.root/'conflict')

    def test_launch_error_still_gathers_other_shards(self):
        with patch.object(complete.subprocess,'run',side_effect=[OSError('unavailable'),
            SimpleNamespace(returncode=0,stdout=b'done',stderr=b'')]) as launch:
            with self.assertRaises(BuildInputError): complete.launch_shards([['missing'],['second']],self.root,1)
            self.assertEqual(launch.call_count,2)
        exits=json.loads((self.root/'shard-exits.private.json').read_text())
        self.assertIsNone(exits[0]['returncode'])
        self.assertEqual(exits[1]['returncode'],0)

    def test_member_names_cannot_escape_known_shard(self):
        for value in [['../a.o',0],['a/b.o',0],['C:a.o',0],['a.o',True],['a.o',-1]]:
            with self.subTest(value=value),self.assertRaises(BuildInputError): complete.key(value)


if __name__=='__main__':
    unittest.main()
