#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual real-Git patch checks for nested Windows private staging paths."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_plan import patch_commands

ROOT=Path(__file__).resolve().parents[2]


class PatchPaths(unittest.TestCase):
    def setUp(self):
        base=ROOT/'.local/manual-patch-paths'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def prepare(self,patch_directory):
        target=self.root/'target'
        target.mkdir()
        source=target/'unit.c'
        source.write_bytes(b'int old_value;\n')
        patch_directory.mkdir(parents=True,exist_ok=True)
        patch=patch_directory/'captured-source.patch'
        patch.write_bytes(b'--- a/unit.c\n+++ b/unit.c\n@@ -1 +1 @@\n-int old_value;\n+int new_value;\n')
        return source,patch,patch_commands(target.relative_to(ROOT).as_posix(),patch)

    def test_check_and_apply_use_identical_process_local_policy(self):
        check,apply=patch_commands('relative/directory','input.patch')
        self.assertEqual(check[:4],['git','-c','core.longpaths=true','apply'])
        self.assertEqual(check[:4]+check[5:],apply)
        self.assertEqual(check[4],'--check')

    def test_real_short_patch(self):
        source,patch,(check,apply)=self.prepare(self.root/'patches')
        subprocess.run(check,cwd=ROOT,check=True,capture_output=True)
        self.assertEqual(source.read_bytes(),b'int old_value;\n')
        subprocess.run(apply,cwd=ROOT,check=True,capture_output=True)
        self.assertEqual(source.read_bytes(),b'int new_value;\n')

    @unittest.skipUnless(os.name=='nt','Windows Git path-limit regression')
    def test_real_long_patch_without_persisting_git_configuration(self):
        directory=self.root
        for index in range(7):
            directory/=str(index)+'-captured-control-inputs-directory'
        source,patch,(check,apply)=self.prepare(directory)
        self.assertGreater(len(str(patch)),260)
        config=['git','config','--local','--get','core.longpaths']
        before=subprocess.run(config,cwd=ROOT,capture_output=True)
        legacy=subprocess.run(['git','-c','core.longpaths=false','apply','--check',
            '--directory',source.parent.relative_to(ROOT).as_posix(),str(patch)],
            cwd=ROOT,capture_output=True)
        self.assertNotEqual(legacy.returncode,0)
        self.assertIn(b'filename too long',legacy.stderr.lower())
        subprocess.run(check,cwd=ROOT,check=True,capture_output=True)
        subprocess.run(apply,cwd=ROOT,check=True,capture_output=True)
        self.assertEqual(source.read_bytes(),b'int new_value;\n')
        after=subprocess.run(config,cwd=ROOT,capture_output=True)
        self.assertEqual((before.returncode,before.stdout),(after.returncode,after.stdout))


if __name__=='__main__':
    unittest.main()
