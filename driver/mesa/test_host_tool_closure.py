# SPDX-License-Identifier: MIT
"""CPU-only PE fixtures and owned Windows aliases; no native tool is run."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from build_checks import BuildInputError, output_directory
from build_idle_marker import ROOT
from build_provenance import ControlInputSnapshot, capture_compilers
import build_development_profile as development
import build_standalone_artifact as standalone
import host_tool_closure as host
from test_toolchain_closure import PE


class HostClosure(unittest.TestCase):
    def setUp(self):
        base=ROOT/'.local/host-tool-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name).resolve()
        self.bin=self.root/'bin'
        self.bin.mkdir()
        self.nm=self.bin/'llvm-nm.exe'
        self.nm.write_bytes(PE(['libc++.dll','kernel32.dll']))
        self.first=self.bin/'libc++.dll'
        self.first.write_bytes(PE(['libLLVM-23.dll']))
        self.second=self.bin/'libLLVM-23.dll'
        self.second.write_bytes(PE(['ntdll.dll']))
        self.archive=self.root/'input.a'
        self.archive.write_bytes(b'bounded inspected archive fixture')
        self.success=subprocess.CompletedProcess([],0,'fixture.o:\n0000 T accepted\n','')

    def tearDown(self):
        self.temp.cleanup()

    def test_transitive_images_captured_before_first_NM_use(self):
        controls=ControlInputSnapshot()
        def inspect(command,**options):
            for path in (self.nm,self.first,self.second,self.archive):
                self.assertIn(path,controls.files)
            self.assertEqual(command,[str(self.nm),'--defined-only','--extern-only',str(self.archive)])
            self.assertEqual(options['cwd'],self.bin)
            self.assertEqual(options['env']['PATH'],str(self.bin))
            return self.success
        with patch.object(host.subprocess,'run',side_effect=inspect):
            result,proof=host.inspect_symbols(self.nm,self.archive,controls)
        self.assertEqual(result,self.success)
        self.assertEqual(set(proof['PE_images_sha256']),{str(path) for path in (self.nm,self.first,self.second)})
        self.assertEqual(proof['system_DLL_imports_unhashed'],['kernel32.dll','ntdll.dll'])
        self.assertFalse(proof['Windows_system_search_qualified'])
        self.assertFalse(proof['arbitrary_runtime_loaded_plugins_qualified'])

    def test_missing_unknown_or_non_PE_imports_rejected_before_use(self):
        for data in (PE(['missing.dll']),b'not a PE executable'):
            self.nm.write_bytes(data)
            with self.subTest(data=data[:2]),patch.object(host.subprocess,'run') as run,self.assertRaises(BuildInputError):
                host.inspect_symbols(self.nm,self.archive,ControlInputSnapshot())
            run.assert_not_called()
        self.nm.write_bytes(PE(['libc++.dll']))
        self.second.write_bytes(b'not a PE DLL')
        with patch.object(host.subprocess,'run') as run,self.assertRaises(BuildInputError):
            host.inspect_symbols(self.nm,self.archive,ControlInputSnapshot())
        run.assert_not_called()

    def test_each_tool_or_transitive_DLL_drift_before_use_rejected(self):
        for path in (self.nm,self.first,self.second):
            original=path.read_bytes()
            controls=ControlInputSnapshot()
            tool=host.capture_tool(self.nm,controls)
            path.write_bytes(original+b'changed')
            with self.subTest(path=path.name),patch.object(host.subprocess,'run') as run,self.assertRaises(BuildInputError):
                host.checked_tool(tool,[],controls,input_files=[self.archive],text=True)
            run.assert_not_called()
            path.write_bytes(original)

    def test_tool_DLL_and_inspected_input_post_call_drift_rejected(self):
        for path in (self.nm,self.first,self.second,self.archive):
            original=path.read_bytes()
            def mutate(*args,**kwargs):
                path.write_bytes(original+b'changed')
                return self.success
            with self.subTest(path=path.name),patch.object(host.subprocess,'run',side_effect=mutate),self.assertRaises(BuildInputError):
                host.inspect_symbols(self.nm,self.archive,ControlInputSnapshot())
            path.write_bytes(original)

    def test_empty_adjacent_namespace_insertion_before_and_after_use_rejected(self):
        package=self.root/'package'
        package.mkdir()
        native=package/'native.exe'
        native.write_bytes(PE(['libc++.dll']))
        for during in (False,True):
            controls=ControlInputSnapshot()
            tool=host.capture_tool(native,controls,cwd=self.bin)
            self.assertEqual(tool.proof['DLL_namespaces_sha256'][str(package)],{})
            injected=package/'new.dll'
            def mutate(*args,**kwargs):
                injected.write_bytes(PE())
                return self.success
            if not during: injected.write_bytes(PE())
            with self.subTest(during=during),patch.object(host.subprocess,'run',side_effect=mutate) as run,self.assertRaises(BuildInputError):
                host.checked_tool(tool,[],controls)
            if not during: run.assert_not_called()
            injected.unlink()

    def test_cwd_environment_and_executable_overrides_rejected(self):
        controls=ControlInputSnapshot()
        tool=host.capture_tool(self.nm,controls)
        for options in (dict(cwd=self.root),dict(env={}),dict(executable='other.exe'),dict(shell=True)):
            with self.subTest(options=options),patch.object(host.subprocess,'run') as run,self.assertRaises(BuildInputError):
                host.checked_tool(tool,[],controls,**options)
            run.assert_not_called()

    def test_development_adapter_call_records_closure_and_rejects_DLL_mutation(self):
        for drift in (False,True):
            controls=ControlInputSnapshot()
            original=self.second.read_bytes()
            def inspect(*args,**kwargs):
                self.assertIn(self.second,controls.files)
                if drift: self.second.write_bytes(original+b'changed')
                return self.success
            with self.subTest(drift=drift),patch.object(host.subprocess,'run',side_effect=inspect):
                if drift:
                    with self.assertRaises(BuildInputError):
                        development.adapter_symbols(self.nm,self.archive,'fixture.o',controls)
                else:
                    symbols,proof=development.adapter_symbols(self.nm,self.archive,'fixture.o',controls)
                    self.assertEqual(symbols,{'accepted'})
                    self.assertEqual(proof['executable'],str(self.nm))
            self.second.write_bytes(original)

    def test_no_published_output_after_host_tool_drift_or_failure(self):
        for drift in (False,True):
            final=self.root/('output-'+str(drift))
            original=self.second.read_bytes()
            def fail(*args,**kwargs):
                if drift: self.second.write_bytes(original+b'changed')
                return subprocess.CompletedProcess([],1,'','failed')
            with self.subTest(drift=drift),self.assertRaises(BuildInputError):
                with output_directory(final,ROOT) as stage:
                    stage.mkdir()
                    with patch.object(host.subprocess,'run',side_effect=fail):
                        host.inspect_symbols(self.nm,self.archive,ControlInputSnapshot())
            self.assertFalse(final.exists())
            self.assertTrue((stage/'FAILED.private.json').is_file())
            self.second.write_bytes(original)

    def test_compiler_semantic_identity_unchanged_by_separate_host_capture(self):
        driver=self.bin/'clang.exe'
        driver.write_bytes(PE(['libc++.dll']))
        before=capture_compilers([driver],ControlInputSnapshot())
        controls=ControlInputSnapshot()
        host.capture_tool(self.nm,controls)
        self.assertEqual(before,capture_compilers([driver],controls))
        self.assertEqual(controls.compiler_toolchain_closure['schema'],'local-clang-toolchain-closure-v1')

    def builder_fixture(self):
        dlls=self.root/'toolchain/msys-clang64/clang64/bin'
        dlls.mkdir(parents=True)
        (dlls/'libc++.dll').write_bytes(PE())
        package=self.root/'package'
        package.mkdir()
        native=package/'native.exe'
        native.write_bytes(PE(['libc++.dll']))
        clang=self.bin/'clang.exe'
        clang.write_bytes(PE())
        (self.bin/'ld.lld.exe').write_bytes(PE())
        return argparse.Namespace(workspace_root=self.root,clang=clang,native_tool=native,out=self.root)

    def test_builder_uses_captured_canonical_cwd_and_checks_empty_native_namespace(self):
        args=self.builder_fixture()
        controls=ControlInputSnapshot()
        proof=standalone.capture_builder_tools(args,controls)
        self.assertEqual(proof['native-packager']['DLL_namespaces_sha256'][str(args.native_tool.parent)],{})
        def inspect(command,**options):
            self.assertEqual(options['cwd'],args.host_dll_root)
            return subprocess.CompletedProcess([],0,b'local build only',b'')
        with patch.object(host.subprocess,'run',side_effect=inspect):
            standalone.run_builder(args,['bound-child-PowerShell'],controls,proof)
        (args.native_tool.parent/'inserted.dll').write_bytes(PE())
        with patch.object(host.subprocess,'run') as run,self.assertRaises(BuildInputError):
            standalone.run_builder(args,['bound-child-PowerShell'],controls,proof)
        run.assert_not_called()

    def test_builder_rejects_cwd_changed_after_capture(self):
        args=self.builder_fixture()
        controls=ControlInputSnapshot()
        proof=standalone.capture_builder_tools(args,controls)
        args.host_dll_root=self.bin
        with patch.object(host.subprocess,'run') as run,self.assertRaises(BuildInputError):
            standalone.run_builder(args,['bound-child-PowerShell'],controls,proof)
        run.assert_not_called()

    @unittest.skipUnless(os.name=='nt','Owned junction semantics require Windows')
    def test_owned_alias_retarget_invokes_captured_tool_input_and_cwd(self):
        import _winapi
        alias=self.root/'alias'
        replacement=self.root/'replacement'
        replacement.mkdir()
        for path in self.bin.iterdir():
            (replacement/path.name).write_bytes(path.read_bytes()+b'replacement')
        (self.bin/'input.a').write_bytes(b'original archive')
        (replacement/'input.a').write_bytes(b'replacement archive')
        try:
            _winapi.CreateJunction(str(self.bin),str(alias))
        except PermissionError:
            self.skipTest('The sandbox denies owned junction creation')
        try:
            controls=ControlInputSnapshot()
            tool=host.capture_tool(alias/'llvm-nm.exe',controls,cwd=alias,search_directories=[alias])
            original_input=(alias/'input.a').resolve()
            controls.add(original_input,'host-tool-inspected-input')
            os.rmdir(alias)
            _winapi.CreateJunction(str(replacement),str(alias))
            def inspect(command,**options):
                self.assertEqual(command[0],str(self.nm))
                self.assertEqual(command[-1],str(self.bin/'input.a'))
                self.assertEqual(options['cwd'],self.bin)
                self.assertEqual(options['env']['PATH'],str(self.bin))
                self.assertNotEqual(Path(command[0]).read_bytes(),(alias/'llvm-nm.exe').read_bytes())
                return self.success
            with patch.object(host.subprocess,'run',side_effect=inspect):
                host.checked_tool(tool,[],controls,input_files=[original_input])
        finally:
            self.assertTrue(alias.is_relative_to(self.root))
            os.rmdir(alias)


if __name__=='__main__': unittest.main()
