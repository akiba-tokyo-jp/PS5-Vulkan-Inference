#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CPU-only ABI 3 standalone link admission; no native builder is executed."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from build_checks import BuildInputError, output_directory
from build_idle_marker import PIN, ROOT
from build_provenance import ControlInputSnapshot, UNSUPPORTED_COMPILER_ENV, digest
from cache_identity import BEFORE_NAME, DEPENDENCY, PATCH_NAME, RELATIVE, identity_source, prepare as prepare_cache
from platform_contract import ABI, REQUIRED, REQUIRED_SYMBOLS, SCHEMA
import build_standalone_artifact as standalone
from test_toolchain_closure import PE


def sha(data):
    return hashlib.sha256(data).hexdigest()


def archive(objects):
    result=bytearray(b'!<arch>\n')
    for name,body in objects:
        encoded=name.encode()
        payload=encoded+body
        header=(('#1/'+str(len(encoded))).ljust(16)+'0'.ljust(12)+'0'.ljust(6)+
                '0'.ljust(6)+'100644'.ljust(8)+str(len(payload)).ljust(10)+'`\n').encode()
        result+=header+payload
        if len(payload)%2: result+=b'\n'
    return bytes(result)


class StandaloneAdmission(unittest.TestCase):
    def setUp(self):
        base=ROOT/'.local/manual-build-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)
        (self.root/'llvm-nm.exe').write_bytes(PE(['backend.dll','kernel32.dll']))
        (self.root/'nm.exe').write_bytes(PE(['backend.dll','kernel32.dll']))
        (self.root/'backend.dll').write_bytes(PE())
        self.clean=patch.dict(os.environ,{name:'' for name in UNSUPPORTED_COMPILER_ENV})
        self.clean.start()
        self.profile='offline-fixture-control'
        self.revision='a'*40
        self.source='/* MIT CPU admission fixture, not compiled native code. */\nradv_device_get_cache_uuid(void)\n{\n   _mesa_blake3_final(&ctx, blake3);\n}\n'
        body=bytearray(64)
        body[:6]=b'\x7fELF\x02\x01'
        struct.pack_into('<HH',body,16,1,62)
        self.body=bytes(body)
        self.objects=[(standalone.MEMBER,self.body)]+[('fixture-%03d.o'%i,self.body) for i in range(703)]
        self.archive=archive(self.objects)
        self.source_inputs={RELATIVE:self.source,**{name:'/* SPDX-License-Identifier: MIT */\n'+name+'\n' for name in standalone.ADAPTER_SOURCES}}
        inputs=dict(schema='ps5-compile-input-identity-v1',base_archive_sha256='b'*64,
            compiler_sha256='c'*64,profile=self.profile,defines=[],
            patched_sources_sha256={name:sha(text.encode()) for name,text in self.source_inputs.items()},
            dependency_inputs_sha256={'mesa/'+name:sha(text.encode()) for name,text in self.source_inputs.items()},
            commands=[['compiler/clang.exe','--target=x86_64-sie-ps5','-c',DEPENDENCY]])
        self.first=dict(schema='ps5-selected-mesa-members-v2',mesa_commit=PIN,source_checkout_modified=False,
            fresh_compiler_dependencies=True,base_archive_sha256='b'*64,archive_sha256=sha(self.archive),
            experimental_defines=[],patches=[dict(name='runtime.patch',sha256='d'*64)],
            provenance=dict(complete_dependency_inventory=True,compiler_sha256='c'*64,
                downstream_revision=self.revision,downstream_tracked_dirty=False,
                compile_database='/old/.partial-no-longer-present/compile_commands.json',
                source_input_identity_sha256=digest(inputs),compiler_inputs=inputs))
        self.adapter=dict(schema=SCHEMA,abi=ABI,capabilities=sorted(REQUIRED),object_sha256=sha(self.body),
            address32_hi=2,page_bytes=16384,gpu_address_bits=47,persistent_cache_policy='disabled',
            source_sha256={name:sha(self.source_inputs[name].encode()) for name in standalone.ADAPTER_SOURCES})
        self.write_json(self.root/'first-stage/manifest.private.json',self.first)
        caps=json.loads((standalone.HERE/'ps5_capabilities.json').read_text(encoding='utf-8'))
        preparation,generated=prepare_cache(self.first,self.profile,caps,digest(self.adapter),self.source,
            sha((self.root/'first-stage/manifest.private.json').read_bytes()))
        changed=identity_source(self.source,preparation['cache_identity_sha256'])
        self.final=copy.deepcopy(self.first)
        self.final['patches'].append(dict(name=PATCH_NAME,sha256=sha(generated.encode())))
        final_inputs=self.final['provenance']['compiler_inputs']
        final_inputs['patched_sources_sha256'][RELATIVE]=sha(changed.encode())
        final_inputs['dependency_inputs_sha256'][DEPENDENCY]=sha(changed.encode())
        self.final['provenance']['source_input_identity_sha256']=digest(final_inputs)
        self.write_json(self.root/'second-stage/manifest.private.json',self.final)
        for stage in ('first-stage','second-stage'):
            (self.root/stage/'libvulkan_radeon.experimental.a').write_bytes(self.archive)
            for name,text in self.source_inputs.items():
                path=self.root/stage/'source'/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(changed if stage=='second-stage' and name==RELATIVE else text,encoding='utf-8',newline='\n')
        self.write_json(self.root/'generic-adapter.private.json',self.adapter)
        self.write_json(self.root/'cache-identity/manifest.private.json',preparation)
        (self.root/'cache-identity'/BEFORE_NAME).write_text(self.source,encoding='utf-8',newline='\n')
        (self.root/'cache-identity'/PATCH_NAME).write_text(generated,encoding='utf-8',newline='\n')
        self.value=dict(schema='ps5-offline-development-build-v1',mesa_pin=PIN,profile=self.profile,
            first_stage_archive_sha256=sha(self.archive),final_archive_sha256=sha(self.archive),
            static_patch_names=['runtime.patch'],defines=[],cache_identity_sha256=preparation['cache_identity_sha256'],
            persistent_caches_enabled=False,application_relinked=False,profile_activated=False,
            console_access=False,native_execution=False,CI=False)
        self.write_profile()
        self.symbol_text=standalone.MEMBER+':\n'+''.join('0000 T '+name+'\n' for name in sorted(REQUIRED_SYMBOLS))

    def tearDown(self):
        self.clean.stop()
        self.temp.cleanup()

    @staticmethod
    def write_json(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')

    def write_profile(self):
        self.write_json(self.root/'profile.private.json',self.value)
        self.expected=sha((self.root/'profile.private.json').read_bytes())

    def bind(self,**changes):
        values=dict(directory=self.root,profile_name=self.profile,expected_profile_hash=self.expected,
                    expected_revision=self.revision,controls=ControlInputSnapshot(),nm=self.root/'llvm-nm.exe')
        values.update(changes)
        with patch.object(standalone.subprocess,'run',return_value=subprocess.CompletedProcess([],0,self.symbol_text,'')):
            return standalone.bind_profile(**values)

    def test_complete_profile_uses_actual_completed_paths_despite_stale_manifest_paths(self):
        value=self.bind()
        self.assertEqual(value['archive'],self.root/'second-stage/libvulkan_radeon.experimental.a')
        self.assertEqual(value['generic_ABI'],3)
        self.assertTrue(value['cache_identity']['cache_identity_inputs_verified'])

    def test_wrong_profile_digest_name_or_source_revision_rejected(self):
        for change in (dict(expected_profile_hash='0'*64),dict(profile_name='another'),dict(expected_revision='0'*40)):
            with self.subTest(change=change),self.assertRaises(BuildInputError): self.bind(**change)

    def test_completed_archive_tamper_rejected(self):
        (self.root/'second-stage/libvulkan_radeon.experimental.a').write_bytes(self.archive+b'changed')
        with self.assertRaises(BuildInputError): self.bind()

    def test_compiled_source_drift_rejected_before_symbol_tool(self):
        path=self.root/'second-stage/source'/next(iter(standalone.ADAPTER_SOURCES))
        path.write_text('changed\n')
        with patch.object(standalone.subprocess,'run') as process,self.assertRaises(BuildInputError):
            standalone.bind_profile(self.root,self.profile,self.expected,self.revision,ControlInputSnapshot(),self.root/'nm.exe')
        process.assert_not_called()

    def test_abi2_or_wrong_adapter_source_inventory_rejected(self):
        for change in (dict(abi=2),dict(source_sha256={'../escape.c':'0'*64})):
            self.write_json(self.root/'generic-adapter.private.json',dict(self.adapter,**change))
            with self.subTest(change=change),self.assertRaises(BuildInputError): self.bind()

    def test_weak_or_unrelated_member_exports_do_not_pass(self):
        for symbol_type,member in (('W',standalone.MEMBER),('T','another.o')):
            self.symbol_text=member+':\n'+''.join('0000 '+symbol_type+' '+name+'\n' for name in REQUIRED_SYMBOLS)
            with self.subTest(kind=symbol_type,member=member),self.assertRaises(BuildInputError): self.bind()

    def test_disabled_cache_and_no_execution_profile_flags_required(self):
        for field in ('persistent_caches_enabled','application_relinked','profile_activated','console_access','native_execution','CI'):
            self.value[field]=True
            self.write_profile()
            with self.subTest(field=field),self.assertRaises(BuildInputError): self.bind()
            self.value[field]=False

    def test_generated_patch_or_source_proof_tamper_rejected(self):
        path=self.root/'cache-identity'/PATCH_NAME
        original=path.read_bytes()
        path.write_bytes(original+b'unrelated change')
        with self.assertRaises(BuildInputError): self.bind()
        path.write_bytes(original)
        (self.root/'cache-identity'/BEFORE_NAME).write_text(self.source+'changed\n')
        with self.assertRaises(BuildInputError): self.bind()

    def test_post_tool_source_drift_rejected(self):
        controls=ControlInputSnapshot()
        def drift(*args,**kwargs):
            (self.root/'second-stage/source'/RELATIVE).write_text('changed\n')
            return subprocess.CompletedProcess([],0,self.symbol_text,'')
        with patch.object(standalone.subprocess,'run',side_effect=drift),self.assertRaises(BuildInputError):
            standalone.bind_profile(self.root,self.profile,self.expected,self.revision,controls,self.root/'nm.exe')

    def test_fixture_staging_preserves_original_sources_and_captures_extras(self):
        for kind in ('minimal','corpus'):
            destination=self.root/kind
            controls=ControlInputSnapshot()
            standalone.stage_fixture(kind,destination,controls)
            original=(standalone.HERE/'standalone_corpus_native.c' if kind=='corpus' else ROOT/'benchmarks/vulkan_minimal/main.c')
            self.assertEqual((destination/'main.c').read_bytes(),original.read_bytes())
            if kind=='corpus':
                self.assertEqual((destination/'corpus_runner.c').read_bytes(),(standalone.HERE/'corpus/corpus_runner.c').read_bytes())
            (destination/'unexpected.h').write_text('unreviewed\n')
            with self.assertRaises(BuildInputError): controls.verify()

    def test_corpus_bridge_declares_every_original_vulkan_call(self):
        import re
        original=(standalone.HERE/'corpus/corpus_runner.c').read_text()
        bridge=(standalone.HERE/'standalone_corpus_native.c').read_text()
        calls=set(re.findall(r'\bvk([A-Z]\w*)\s*\(',original))
        declared=set(re.findall(r'X\((\w+)\)',bridge))|{'CreateInstance'}
        self.assertLessEqual(calls,declared)
        self.assertIn('vk_icdGetInstanceProcAddr',bridge)

    def test_builder_command_is_fixed_local_only_and_unknown_modes_rejected(self):
        args=argparse.Namespace(powershell=self.root/'pwsh.exe',workspace_root=self.root,sdk_root=self.root,
            clang=self.root/'clang.exe',vulkan_headers=self.root,glslang=self.root/'glslang.exe',
            native_tool=self.root/'packager.exe',cleanroom_libc=self.root/'libc.prx',fixture='corpus',host_dll_root=self.root)
        command=[str(x) for x in standalone.builder_command(args,self.root/'driver.a',self.root/'fixture',self.root/'out')]
        self.assertIn('-NonInteractive',command)
        self.assertIn('-RadvArchive',command)
        self.assertIn('-SourceDirectory',command)
        self.assertEqual(command[command.index('-HostDllRoot')+1],str(self.root))
        for flag in ('-WorkspaceRoot','-OutDir','-SdkRoot','-Clang','-RadvArchive','-VulkanHeaders',
                     '-Glslang','-NativeTool','-CleanroomLibc','-SourceDirectory','-HostDllRoot'):
            self.assertTrue(Path(command[command.index(flag)+1]).is_absolute(),flag)
        self.assertTrue(Path(command[0]).is_absolute())
        self.assertTrue(Path(command[command.index('-File')+1]).is_absolute())
        for flag in ('-CompileOnly','-Deploy','-Run','-Network','-ExtraArchives','-LinkDefinitions'):
            self.assertNotIn(flag,command)
        required=[]
        for option in ('profile-build','workspace-root','sdk-root','clang','vulkan-headers','glslang','native-tool',
                       'cleanroom-libc','powershell','out','profile','expected-profile-sha256','expected-build-revision'):
            required+=['--'+option,'fixture']
        required+=['--fixture','corpus']
        for option in ('--deploy','--run','--network','--ci','--source-directory','--extra-archives','--compile-only'):
            with self.subTest(option=option),patch('sys.stderr'),self.assertRaises(SystemExit):
                standalone.parser().parse_args(required+[option])

    def test_failed_local_tool_retains_private_logs_without_publication(self):
        final=self.root/'unpublished'
        with self.assertRaises(BuildInputError):
            with output_directory(final,ROOT) as stage:
                stage.mkdir()
                failure=subprocess.CompletedProcess([],1,b'partial local build',b'link admission failed')
                with patch.object(standalone.subprocess,'run',return_value=failure):
                    standalone.checked_process(['local-builder'],ControlInputSnapshot(),log_directory=stage)
        self.assertFalse(final.exists())
        self.assertEqual((stage/'build.stderr.private.txt').read_bytes(),b'link admission failed')
        self.assertTrue((stage/'FAILED.private.json').is_file())

    def test_sdk_drift_missing_inventory_and_path_escape_rejected(self):
        sdk=self.root/'SDK'
        sdk.mkdir()
        header=sdk/'header.h'
        header.write_bytes(b'pinned public declaration')
        binding=dict(SDK_dependencies_sha256={'header.h':sha(header.read_bytes())})
        standalone.verify_sdk_dependencies(binding,sdk,ControlInputSnapshot())
        header.write_bytes(b'changed declaration')
        for candidate in (binding,{},dict(SDK_dependencies_sha256={'../escape.h':'0'*64})):
            with self.subTest(candidate=candidate),self.assertRaises(BuildInputError):
                standalone.verify_sdk_dependencies(candidate,sdk,ControlInputSnapshot())

    def test_builder_claiming_deployment_execution_or_wrong_target_rejected(self):
        path=self.root/'native/provenance.json'
        base=dict(deployment_performed=False,hardware_execution_performed=False,
                  effective_target='x86_64-sie-ps5')
        for change in (dict(deployment_performed=True),dict(hardware_execution_performed=True),
                       dict(effective_target='x86_64-windows-gnu')):
            self.write_json(path,dict(base,**change))
            with self.subTest(change=change),self.assertRaises(BuildInputError):
                standalone.validate_outputs(self.root,ControlInputSnapshot(),'0'*64)


if __name__=='__main__': unittest.main()
