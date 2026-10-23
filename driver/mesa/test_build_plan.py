#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual dependency and overlay fixtures, without compiler or GPU execution."""
from pathlib import Path
import hashlib
import tempfile
import unittest
from unittest.mock import patch
from build_checks import BuildInputError
from build_plan import changed_paths,dependency_report,make_dependencies,overlay_command,select_closure,source_entries,validate_compile_command
from build_idle_marker import members
from build_members import replace_occurrences
from test_build_checks import archive_member


class Plan(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parent

    def test_existing_and_new_headers(self):
        for old in ['a/src/amd/new.h','/dev/null']:
            self.assertEqual(changed_paths('--- '+old+'\n+++ b/src/amd/new.h\n'),{'src/amd/new.h'})

    def test_escaping_and_rename_rejected(self):
        for old,new in [('a/other.h','b/src/amd/new.h'),('a/src/amd/../../escape.h','b/src/amd/../../escape.h'),
                        ('a/src/amd/file.h','/dev/null')]:
            with self.assertRaises(BuildInputError):
                changed_paths('--- '+old+'\n+++ '+new+'\n')

    def test_valid_dependency_record(self):
        value=dependency_report('a.o: #deps 2, deps mtime 1 (VALID)\n    a.c\n    shared.h\n',self.root)
        self.assertEqual(value[self.root/'a.o'],{self.root/'a.c',self.root/'shared.h'})

    def test_stale_and_truncated_records_rejected(self):
        for value in ['a.o: #deps 1, deps mtime 1 (STALE)\n    a.h\n',
                      'a.o: #deps 2, deps mtime 1 (VALID)\n    a.h\n','    a.h\n']:
            with self.assertRaises(BuildInputError):
                dependency_report(value,self.root)

    def test_make_dependencies_continuations_and_escapes(self):
        with patch.object(Path,'is_file',return_value=True):
            result=make_dependencies('C:/build/a.o: first.h \\\r\n name\\ with\\ spaces.h '
                                     'hash\\#tag.h cash$$name.h colon\\:name.h\n',self.root)
        self.assertEqual(result,{(self.root/path).resolve() for path in
                                 ['first.h','name with spaces.h','hash#tag.h','cash$name.h','colon:name.h']})

    def test_make_dependencies_windows_paths(self):
        with patch.object(Path,'is_file',return_value=True):
            result=make_dependencies('C:/build/a.o: C:/source/a.h C:\\source\\b.h\n',self.root)
        self.assertEqual(result,{Path('C:/source/a.h').resolve(),Path('C:/source/b.h').resolve()})

    def test_make_dependencies_reject_incomplete_or_multiple_rules(self):
        for value in ['no-rule','a.o:','a.o: a.h\nb.o: b.h','a.o: # incomplete']:
            with patch.object(Path,'is_file',return_value=True),self.assertRaises(BuildInputError):
                make_dependencies(value,self.root)

    def test_make_dependencies_reject_missing_file(self):
        with patch.object(Path,'is_file',return_value=False),self.assertRaises(BuildInputError):
            make_dependencies('a.o: missing.h',self.root)

    def mapped(self):
        return {(name+'.o',0):dict(source=self.root/('src/amd/'+name+'.c'),output=self.root/(name+'.o'))
                for name in ['a','b']}

    def test_header_rebuild_closure(self):
        mapped=self.mapped()
        deps={self.root/'a.o':{self.root/'src/amd/shared.h'},self.root/'b.o':set()}
        selected=select_closure(mapped,{'src/amd/shared.h'},self.root,deps)
        self.assertEqual(set(selected),{('a.o',0)})

    def test_missing_header_report_rejected(self):
        for deps in [None,{}]:
            with self.assertRaises(BuildInputError):
                select_closure(self.mapped(),{'src/amd/shared.h'},self.root,deps)

    def test_source_and_complete_selection(self):
        mapped=self.mapped()
        self.assertEqual(set(select_closure(mapped,{'src/amd/a.c'},self.root,None)),{('a.o',0)})
        self.assertEqual(set(select_closure(mapped,{'src/amd/a.c'},self.root,None,True)),set(mapped))

    def test_unmapped_source_rejected(self):
        with self.assertRaises(BuildInputError):
            select_closure(self.mapped(),{'src/amd/missing.c'},self.root,None)

    def test_overlay_include_precedes_original(self):
        command=['clang','-Isrc/amd','-I','generated','-c','x.c','-o','x.o']
        value=overlay_command(command,self.root,self.root,self.root/'overlay')
        self.assertEqual(value[1:4],['-I',str(self.root/'overlay/src/amd'),'-Isrc/amd'])

    def test_forced_includes_and_response_files_rejected(self):
        for flags in [['-include','shared.h'],['-includeshared.h'],['-include-pch','shared.pch'],
                      ['-imacros','macros.h'],['-imacrosmacros.h'],['@hidden.rsp'],
                      ['--config','hidden.cfg'],['--config=hidden.cfg']]:
            command=['clang',*flags,'-c','a.c','-o','a.o']
            with self.subTest(flags=flags),self.assertRaises(BuildInputError):
                validate_compile_command(command)
            with self.subTest(overlay=flags),self.assertRaises(BuildInputError):
                overlay_command(command,self.root,self.root,self.root/'overlay')

    def test_unsafe_unselected_entry_rejected_before_closure(self):
        entry=dict(directory=str(self.root),file='unrelated.c',
                   arguments=['clang','-include','hidden.h','-c','unrelated.c','-o','unrelated.o'])
        with self.assertRaises(BuildInputError):
            source_entries([entry],{('selected.o',0):'not-related'},None)

    def test_include_warning_is_not_a_forced_include(self):
        validate_compile_command(['clang','-Wmissing-include-dirs','-Iinc','-c','a.c','-o','a.o'])

    def test_duplicate_member_rejected(self):
        entry=dict(directory=str(self.root),file='a.c',arguments=['clang','-c','a.c','-o','a.o'])
        with self.assertRaises(BuildInputError):
            source_entries([entry],{('a.o',0):'x',('a.o',1):'y'},None)

    def test_duplicate_occurrences_are_mapped_by_reference_digest(self):
        base=Path(__file__).resolve().parents[2]/'.local/manual-build-checks'
        base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as directory:
            root=Path(directory)
            entries=[]
            reference={}
            for index in range(2):
                folder=root/str(index)
                folder.mkdir()
                body=b'\x7fELF'+bytes([index])
                (folder/'same.o').write_bytes(body)
                reference[('same.o',index)]=hashlib.sha256(body).hexdigest()
                entries.append(dict(directory=str(folder),file='source.c',
                    arguments=['clang','-c','source.c','-o','same.o']))
            mapped=source_entries(entries,reference,None)
            self.assertEqual(set(mapped),set(reference))

    def test_replacement_preserves_other_duplicate(self):
        base=Path(__file__).resolve().parents[2]/'.local/manual-build-checks'
        base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as directory:
            root=Path(directory)
            original=root/'base.a'
            original.write_bytes(b'!<arch>\n'+archive_member('same.o/',b'\x7fELFfirst')+
                                 archive_member('same.o/',b'\x7fELFsecond'))
            obj=root/'replacement.o'
            obj.write_bytes(b'\x7fELFchanged')
            with patch('build_members.run') as indexer:
                replace_occurrences(original,root/'new.a',{('same.o',1):obj},'ar')
                indexer.assert_called_once()
            after=members(root/'new.a',with_content=True)
            self.assertEqual(after[('same.o',0)],b'\x7fELFfirst')
            self.assertEqual(after[('same.o',1)],b'\x7fELFchanged')


if __name__=='__main__':
    unittest.main()
