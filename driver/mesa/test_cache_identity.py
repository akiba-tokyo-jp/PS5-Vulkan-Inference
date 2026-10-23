# SPDX-License-Identifier: MIT
"""Manual two-stage identity drift checks; no compiler or GPU execution."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from build_checks import BuildInputError
from build_idle_marker import PIN
from build_provenance import digest
from cache_identity import (DEPENDENCY, PATCH_NAME, RELATIVE, derive, identity_source,
                            prepare, source_patch)
from verify_cache_identity_build import validate as validate_build


class CacheIdentityTests(unittest.TestCase):
    def setUp(self):
        self.caps = json.loads(Path(__file__).with_name('ps5_capabilities.json').read_text())
        self.source = '/* existing first-stage profile changes */\nradv_device_get_cache_uuid(void)\n{\n   _mesa_blake3_final(&ctx, blake3);\n}\n'
        source_hash = hashlib.sha256(self.source.encode()).hexdigest()
        inputs = dict(schema='ps5-compile-input-identity-v1', base_archive_sha256='a' * 64,
                      compiler_sha256='2' * 64, profile='custom', defines=[],
                      patched_sources_sha256={RELATIVE: source_hash, 'src/runtime.c': '5' * 64},
                      dependency_inputs_sha256={DEPENDENCY: source_hash, 'sdk/header.h': '3' * 64,
                                                'build/generated.h': '4' * 64, 'mesa/src/runtime.c': '5' * 64},
                      commands=[['compiler/clang.exe', '--target=x86_64-sie-ps5', '-DNDEBUG', '-O2', '-c', DEPENDENCY],
                                ['compiler/clang.exe', '--target=x86_64-sie-ps5', '-DNDEBUG', '-O2', '-c', 'mesa/src/runtime.c']])
        self.build = dict(schema='ps5-selected-mesa-members-v2', mesa_commit=PIN, source_checkout_modified=False,
                          fresh_compiler_dependencies=True, base_archive_sha256='a' * 64, archive_sha256='b' * 64,
                          experimental_defines=[], patches=[dict(name='runtime.patch', sha256='f' * 64)],
                          provenance=dict(complete_dependency_inventory=True, compiler_sha256='2' * 64,
                                          source_input_identity_sha256=digest(inputs), compiler_inputs=inputs))

    @staticmethod
    def rehash(build):
        build['provenance']['source_input_identity_sha256'] = digest(build['provenance']['compiler_inputs'])

    def second_stage(self):
        preparation, patch = prepare(self.build, 'combined-offline', self.caps, 'd' * 64, self.source, '7' * 64)
        changed = identity_source(self.source, preparation['cache_identity_sha256'])
        build = copy.deepcopy(self.build)
        build['archive_sha256'] = '6' * 64
        build['patches'].append(dict(name=PATCH_NAME, sha256=hashlib.sha256(patch.encode()).hexdigest()))
        inputs = build['provenance']['compiler_inputs']
        inputs['dependency_inputs_sha256'][DEPENDENCY] = hashlib.sha256(changed.encode()).hexdigest()
        inputs['patched_sources_sha256'][RELATIVE] = hashlib.sha256(changed.encode()).hexdigest()
        self.rehash(build)
        return preparation, build, changed

    def identity(self, build=None, profile='control', adapter='d' * 64):
        return derive(build or self.build, profile, self.caps, adapter)[0]

    def test_stable_and_profile_isolated(self):
        self.assertEqual(self.identity(), self.identity(copy.deepcopy(self.build)))
        self.assertNotEqual(self.identity(), self.identity(profile='combined'))
        self.assertNotEqual(self.identity(), self.identity(adapter='e' * 64))

    def test_input_changes_invalidate(self):
        changed = copy.deepcopy(self.build)
        changed['archive_sha256'] = 'f' * 64
        self.assertNotEqual(self.identity(), self.identity(changed))
        changed = copy.deepcopy(self.build)
        changed['provenance']['compiler_inputs']['dependency_inputs_sha256']['sdk/header.h'] = 'f' * 64
        self.rehash(changed)
        self.assertNotEqual(self.identity(), self.identity(changed))

    def test_incomplete_build_and_unknown_adapter_rejected(self):
        for field, value in [('mesa_commit', 'unknown'), ('source_checkout_modified', True)]:
            with self.assertRaises(BuildInputError):
                self.identity(dict(self.build, **{field: value}))
        with self.assertRaises(BuildInputError):
            self.identity(adapter='not-verified')

    def test_shared_uuid_function_only(self):
        source = 'radv_device_get_cache_uuid(void)\n{\n   _mesa_blake3_final(&ctx, blake3);\n}\n'
        patch = source_patch(source, self.identity())
        self.assertIn(self.identity(), patch)
        self.assertIn('__PROSPERO__', patch)
        self.assertNotIn('disk_cache_create', patch)

    def test_second_stage_rejects_new_driver_changes(self):
        preparation, build, changed = self.second_stage()
        self.assertTrue(validate_build(preparation, build, self.source, changed)['cache_identity_inputs_verified'])
        candidate = copy.deepcopy(build)
        candidate['patches'].append(dict(name='new.patch', sha256='3' * 64))
        with self.assertRaises(BuildInputError):
            validate_build(preparation, candidate, self.source, changed)

    def test_valid_stage_keeps_distinct_compiler_and_cache_profile_labels(self):
        preparation, build, changed = self.second_stage()
        self.assertTrue(validate_build(preparation, build, self.source, changed)['cache_identity_inputs_verified'])
        self.assertEqual(preparation['first_stage_compiler_inputs']['profile'], 'custom')
        self.assertEqual(preparation['inputs']['profile'], 'combined-offline')
        self.assertTrue(preparation['persistent_caches_must_remain_disabled'])

    def test_sdk_generated_header_and_dependency_set_drift_rejected(self):
        preparation, build, changed = self.second_stage()
        for action in ['sdk', 'generated', 'added', 'removed', 'other_source']:
            candidate = copy.deepcopy(build)
            inputs = candidate['provenance']['compiler_inputs']
            dependencies = inputs['dependency_inputs_sha256']
            if action == 'sdk':
                dependencies['sdk/header.h'] = 'e' * 64
            elif action == 'generated':
                dependencies['build/generated.h'] = 'e' * 64
            elif action == 'added':
                dependencies['sdk/unexpected.h'] = 'e' * 64
            elif action == 'removed':
                del dependencies['sdk/header.h']
            else:
                dependencies['mesa/src/runtime.c'] = 'e' * 64
                inputs['patched_sources_sha256']['src/runtime.c'] = 'e' * 64
            self.rehash(candidate)
            with self.subTest(action=action), self.assertRaises(BuildInputError):
                validate_build(preparation, candidate, self.source, changed)

    def test_command_profile_define_compiler_and_base_drift_rejected(self):
        preparation, build, changed = self.second_stage()
        for action in ['fast_math', 'optimization', 'profile', 'defines', 'compiler', 'base', 'extra_command']:
            candidate = copy.deepcopy(build)
            inputs = candidate['provenance']['compiler_inputs']
            if action == 'fast_math':
                inputs['commands'][0].append('-ffast-math')
            elif action == 'optimization':
                inputs['commands'][0][3] = '-O3'
            elif action == 'profile':
                inputs['profile'] = 'another-profile'
            elif action == 'defines':
                candidate['experimental_defines'] = inputs['defines'] = ['RADV_PS5_EXPERIMENT_TEST=1']
            elif action == 'compiler':
                candidate['provenance']['compiler_sha256'] = inputs['compiler_sha256'] = 'e' * 64
            elif action == 'base':
                candidate['base_archive_sha256'] = inputs['base_archive_sha256'] = 'e' * 64
            else:
                inputs['commands'].append(list(inputs['commands'][0]))
            self.rehash(candidate)
            with self.subTest(action=action), self.assertRaises(BuildInputError):
                validate_build(preparation, candidate, self.source, changed)

    def test_incomplete_unpinned_dirty_and_old_preparations_rejected(self):
        preparation, build, changed = self.second_stage()
        for field, value in [('fresh_compiler_dependencies', False), ('mesa_commit', 'unknown'),
                             ('source_checkout_modified', True), ('schema', 'unknown')]:
            with self.subTest(field=field), self.assertRaises(BuildInputError):
                validate_build(preparation, dict(build, **{field: value}), self.source, changed)
        for field in ['complete_dependency_inventory', 'compiler_inputs', 'source_input_identity_sha256']:
            candidate = copy.deepcopy(build)
            candidate['provenance'].pop(field)
            with self.subTest(field=field), self.assertRaises(BuildInputError):
                validate_build(preparation, candidate, self.source, changed)
        with self.assertRaises(BuildInputError):
            validate_build(dict(preparation, schema='ps5-cache-identity-preparation-v1'), build, self.source, changed)
        candidate = copy.deepcopy(build)
        candidate['provenance']['complete_dependency_inventory'] = False
        with self.assertRaises(BuildInputError):
            validate_build(preparation, candidate, self.source, changed)

    def test_physical_source_is_verified_not_whitelisted(self):
        preparation, build, changed = self.second_stage()
        other_source = changed + '\n/* unrelated second-stage change */\n'
        candidate = copy.deepcopy(build)
        value = hashlib.sha256(other_source.encode()).hexdigest()
        candidate['provenance']['compiler_inputs']['dependency_inputs_sha256'][DEPENDENCY] = value
        candidate['provenance']['compiler_inputs']['patched_sources_sha256'][RELATIVE] = value
        self.rehash(candidate)
        with self.assertRaises(BuildInputError):
            validate_build(preparation, candidate, self.source, other_source)
        with self.assertRaises(BuildInputError):
            validate_build(preparation, build, self.source + '\n', changed)
        with self.assertRaises(BuildInputError):
            validate_build(preparation, build)
        altered = copy.deepcopy(preparation)
        altered['generated_patch_sha256'] = 'e' * 64
        candidate = copy.deepcopy(build)
        candidate['patches'][-1]['sha256'] = 'e' * 64
        with self.assertRaises(BuildInputError):
            validate_build(altered, candidate, self.source, changed)

    def test_preparation_requires_actual_first_stage_physical_source(self):
        with self.assertRaises(BuildInputError):
            prepare(self.build, 'control', self.caps, 'd' * 64, self.source + '\n', '7' * 64)
        candidate = copy.deepcopy(self.build)
        del candidate['provenance']['compiler_inputs']['dependency_inputs_sha256'][DEPENDENCY]
        self.rehash(candidate)
        with self.assertRaises(BuildInputError):
            self.identity(candidate)

    def test_preparation_inputs_digest_and_disabled_policy_are_bound(self):
        preparation, build, changed = self.second_stage()
        altered = copy.deepcopy(preparation)
        altered['first_stage_compiler_inputs']['profile'] = 'another'
        with self.assertRaises(BuildInputError):
            validate_build(altered, build, self.source, changed)
        with self.assertRaises(BuildInputError):
            validate_build(dict(preparation, persistent_caches_must_remain_disabled=False), build, self.source, changed)


if __name__ == '__main__':
    unittest.main()
