#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual CPU-only checks, also required to pass under python -O."""
from pathlib import Path
import tempfile
import unittest

from build_checks import BuildInputError, fresh_output, output_directory, require
from build_idle_marker import members


def archive_member(name, content):
    header = ('%-16s%-12s%-6s%-6s%-8s%-10s`\n' %
              (name, '0', '0', '0', '100644', len(content))).encode('ascii')
    return header+content+(b'\n' if len(content)%2 else b'')


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_root = Path(__file__).resolve().parents[2]/'.local/manual-build-checks'
        cls.temp_root.mkdir(parents=True, exist_ok=True)

    def test_explicit_guard(self):
        with self.assertRaises(BuildInputError):
            require(False, 'must fail in every Python mode')

    def test_output_boundaries(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            root = Path(directory)
            for path in [root, root/'..'/'escape', root/'present']:
                if path.name == 'present':
                    path.mkdir()
                with self.assertRaises(BuildInputError):
                    fresh_output(path, root)

    def test_publish_only_success(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            root = Path(directory)
            final = root/'complete'
            with output_directory(final, root) as stage:
                stage.mkdir()
                (stage/'receipt').write_text('complete')
                self.assertFalse(final.exists())
            self.assertEqual((final/'receipt').read_text(), 'complete')

    def test_failure_never_publishes(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            root = Path(directory)
            final = root/'failed'
            with self.assertRaises(RuntimeError):
                with output_directory(final, root) as stage:
                    stage.mkdir()
                    (stage/'partial-archive').write_bytes(b'partial')
                    raise RuntimeError('compiler stub failed')
            self.assertFalse(final.exists())
            self.assertTrue((stage/'FAILED.private.json').exists())

    def test_malformed_archives(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            path = Path(directory)/'fixture.a'
            valid = b'!<arch>\n'+archive_member('part.o/', b'\x7fELFfirst')
            for content in [b'', valid[:-1], b'!<arch>\n'+b'x'*60,
                            b'!<arch>\n'+archive_member('part.o/', b'not ELF')]:
                path.write_bytes(content)
                with self.assertRaises((BuildInputError, ValueError)):
                    members(path)

    def test_duplicate_member_occurrences_retained(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            path = Path(directory)/'fixture.a'
            path.write_bytes(b'!<arch>\n'+archive_member('part.o/', b'\x7fELFfirst')+
                             archive_member('part.o/', b'\x7fELFsecond'))
            result = members(path)
            self.assertEqual(set(result), {('part.o',0),('part.o',1)})
            self.assertNotEqual(result[('part.o',0)],result[('part.o',1)])


if __name__ == '__main__':
    unittest.main()
