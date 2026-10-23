# SPDX-License-Identifier: MIT
from pathlib import Path
import os
import struct
import tempfile
import unittest
from build_checks import BuildInputError
from build_provenance import ControlInputSnapshot,capture_compilers
from toolchain_closure import pe_imports


def PE(imports=()):
    data=bytearray(0x600)
    data[:2]=b'MZ'
    struct.pack_into('<I',data,60,0x80)
    data[0x80:0x84]=b'PE\0\0'
    struct.pack_into('<HH',data,0x84,0x8664,1)
    struct.pack_into('<H',data,0x94,240)
    optional=0x98
    struct.pack_into('<H',data,optional,0x20b)
    struct.pack_into('<I',data,optional+108,16)
    if imports:
        struct.pack_into('<II',data,optional+112+8,0x1000,(len(imports)+1)*20)
    section=optional+240
    struct.pack_into('<IIII',data,section+8,0x400,0x1000,0x400,0x200)
    for index,name in enumerate(imports):
        offset=0x100+index*64
        struct.pack_into('<I',data,0x200+index*20+12,0x1000+offset)
        encoded=name.encode()+b'\0'
        data[0x200+offset:0x200+offset+len(encoded)]=encoded
    return bytes(data)


class Closure(unittest.TestCase):
    def setUp(self):
        base=Path(__file__).resolve().parents[2]/'.local/toolchain-closure-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)
        self.bin=self.root/'bin'
        self.bin.mkdir()
        self.driver=self.bin/'clang.exe'
        self.driver.write_bytes(PE(['libbackend.dll','KERNEL32.dll']))
        (self.bin/'clang++.exe').write_bytes(self.driver.read_bytes())
        (self.bin/'libbackend.dll').write_bytes(PE())
        self.header=self.root/'lib/clang/23/include/fixture.h'
        self.header.parent.mkdir(parents=True)
        self.header.write_text('int resource;\n')
        (self.bin/'target.cfg').write_text('-fno-inline\n')

    def tearDown(self):
        self.temp.cleanup()

    def test_import_parser_and_sibling_identity(self):
        self.assertEqual(pe_imports(self.driver.read_bytes()),{'libbackend.dll','kernel32.dll'})
        self.assertEqual(capture_compilers([self.driver],ControlInputSnapshot()),
                         capture_compilers([self.driver,self.bin/'clang++.exe'],ControlInputSnapshot()))

    def test_actual_backend_dll_resource_and_config_change_identity(self):
        initial=capture_compilers([self.driver],ControlInputSnapshot())
        for path in [self.bin/'libbackend.dll',self.header,self.bin/'target.cfg']:
            original=path.read_bytes()
            path.write_bytes(original+b'changed')
            self.assertNotEqual(initial,capture_compilers([self.driver],ControlInputSnapshot()))
            path.write_bytes(original)

    def test_wrapper_resolves_versioned_implementation(self):
        wrapper=PE()+('clang-23'.encode('utf-16-le'))
        self.driver.write_bytes(wrapper)
        (self.bin/'clang-target-wrapper.exe').write_bytes(wrapper)
        (self.bin/'clang-target-wrapper.sh').write_text('# Public wrapper source reference fixture.\n')
        (self.bin/'clang-23.exe').write_bytes(PE(['libbackend.dll']))
        snapshot=ControlInputSnapshot()
        capture_compilers([self.driver],snapshot)
        self.assertIn('bin/clang-23.exe',snapshot.compiler_toolchain_closure['files_sha256'])
        self.assertIn('bin/libbackend.dll',snapshot.compiler_toolchain_closure['files_sha256'])

    def test_missing_local_non_system_dll_rejected(self):
        (self.bin/'libbackend.dll').unlink()
        with self.assertRaises(BuildInputError):
            capture_compilers([self.driver],ControlInputSnapshot())

    def test_new_resource_version_rejected(self):
        snapshot=ControlInputSnapshot()
        capture_compilers([self.driver],snapshot)
        path=self.root/'lib/clang/24/include/new.h'
        path.parent.mkdir(parents=True)
        path.write_text('new resource\n')
        with self.assertRaises(BuildInputError):
            snapshot.verify(compile_step=True)

    def test_compile_step_metadata_and_global_full_content(self):
        snapshot=ControlInputSnapshot()
        capture_compilers([self.driver],snapshot)
        snapshot.verify(compile_step=True)
        path=self.bin/'libbackend.dll'
        original_stat=path.stat()
        body=bytearray(path.read_bytes())
        body[-1]^=1
        path.write_bytes(body)
        os.utime(path,ns=(original_stat.st_atime_ns,original_stat.st_mtime_ns))
        # Same metadata can pass the explicitly limited per-unit check.
        snapshot.verify(compile_step=True)
        with self.assertRaises(BuildInputError):
            snapshot.verify()

    def test_inventory_addition_and_metadata_drift_rejected(self):
        snapshot=ControlInputSnapshot()
        capture_compilers([self.driver],snapshot)
        self.header.write_text('changed resource\n')
        with self.assertRaises(BuildInputError):
            snapshot.verify(compile_step=True)
        snapshot=ControlInputSnapshot()
        capture_compilers([self.driver],snapshot)
        (self.header.parent/'new.h').write_text('new resource\n')
        with self.assertRaises(BuildInputError):
            snapshot.verify(compile_step=True)

    def test_malformed_PE_rejected(self):
        for data in [b'MZ',b'MZ'+bytes(100)]:
            with self.assertRaises(BuildInputError):
                pe_imports(data)


if __name__=='__main__':
    unittest.main()
