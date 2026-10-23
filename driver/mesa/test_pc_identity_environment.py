#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Manual CPU regressions for direct identity-checker environment enforcement."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from build_checks import BuildInputError
from build_provenance import UNSUPPORTED_COMPILER_ENV
import check_pc_identity_matrix as matrix


class IdentityEnvironment(unittest.TestCase):
    def setUp(self):
        base=Path(__file__).resolve().parents[2]/'.local/manual-build-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)
        self.clean={name:'' for name in UNSUPPORTED_COMPILER_ENV}

    def tearDown(self):
        self.temp.cleanup()

    def test_overrides_rejected_before_first_compiler_invocation(self):
        for name in ('CPATH','CCC_OVERRIDE_OPTIONS'):
            secret='private-override-value-not-for-diagnostics'
            args=argparse.Namespace(clang=self.root/'never-invoked-clang.exe',out=self.root/name)
            with self.subTest(name=name),patch.dict(os.environ,self.clean|{name:secret}), \
                    patch.object(matrix.subprocess,'run') as run, \
                    self.assertRaises(BuildInputError) as raised:
                matrix.check(args)
            run.assert_not_called()
            self.assertIn(name,str(raised.exception))
            self.assertNotIn(secret,str(raised.exception))
            self.assertFalse(args.out.exists())
            self.assertFalse(list(self.root.rglob('result.private.json')))

    def test_environment_drift_rejected_after_process_before_consumption(self):
        for name in ('CPATH','CCC_OVERRIDE_OPTIONS'):
            secret='private-drift-value-not-for-diagnostics'
            command=['clang','-c','fixture.c']
            def process_finished(*args,**kwargs):
                os.environ[name]=secret
                return subprocess.CompletedProcess(command,0,b'private output',b'')
            with self.subTest(name=name),patch.dict(os.environ,self.clean), \
                    patch.object(matrix.subprocess,'run',side_effect=process_finished) as run, \
                    self.assertRaises(BuildInputError) as raised:
                matrix.guarded_run(command)
            run.assert_called_once_with(command,capture_output=True)
            self.assertIn(name,str(raised.exception))
            self.assertNotIn(secret,str(raised.exception))

    def test_clean_guard_preserves_command_and_process_result(self):
        command=['clang','-c','fixture.c']
        expected=subprocess.CompletedProcess(command,0,b'CPU result',b'')
        with patch.dict(os.environ,self.clean), \
                patch.object(matrix.subprocess,'run',return_value=expected) as run:
            self.assertIs(matrix.guarded_run(command),expected)
        run.assert_called_once_with(command,capture_output=True)


if __name__=='__main__':
    unittest.main()
