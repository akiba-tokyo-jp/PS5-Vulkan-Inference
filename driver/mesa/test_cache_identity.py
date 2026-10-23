# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import unittest
from build_checks import BuildInputError
from build_idle_marker import PIN
from cache_identity import derive, source_patch
from verify_cache_identity_build import validate as validate_build


class CacheIdentityTests(unittest.TestCase):
    def setUp(self):
        self.caps = json.loads(Path(__file__).with_name('ps5_capabilities.json').read_text())
        self.build = dict(mesa_commit=PIN, source_checkout_modified=False,
                          base_archive_sha256='a' * 64, archive_sha256='b' * 64,
                          provenance=dict(complete_dependency_inventory=True,
                                          source_input_identity_sha256='c' * 64))

    def identity(self, build=None, profile='control', adapter='d' * 64):
        return derive(build or self.build, profile, self.caps, adapter)[0]

    def test_stable_and_profile_isolated(self):
        self.assertEqual(self.identity(), self.identity(copy.deepcopy(self.build)))
        self.assertNotEqual(self.identity(), self.identity(profile='combined'))
        self.assertNotEqual(self.identity(), self.identity(adapter='e' * 64))

    def test_input_changes_invalidate(self):
        for field in ['base_archive_sha256', 'archive_sha256']:
            changed = dict(self.build, **{field: 'f' * 64})
            self.assertNotEqual(self.identity(), self.identity(changed))
        changed = copy.deepcopy(self.build)
        changed['provenance']['source_input_identity_sha256'] = '1' * 64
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
        identity, inputs = derive(self.build, 'control', self.caps, 'd' * 64)
        patch = dict(name='runtime.patch', sha256='f' * 64)
        generated = dict(name='0010-ps5-profile-cache-identity.patch', sha256='e' * 64)
        preparation = dict(schema='ps5-cache-identity-preparation-v1', cache_identity_sha256=identity,
                           inputs=inputs, selected_patches=[patch], generated_patch_sha256='e' * 64,
                           experimental_defines=[], compiler_sha256='2' * 64)
        build = dict(base_archive_sha256=self.build['base_archive_sha256'], patches=[patch, generated],
                     experimental_defines=[], provenance=dict(compiler_sha256='2' * 64))
        self.assertTrue(validate_build(preparation, build)['cache_identity_inputs_verified'])
        changed = dict(build, patches=[patch, generated, dict(name='new.patch', sha256='3' * 64)])
        with self.assertRaises(BuildInputError):
            validate_build(preparation, changed)


if __name__ == '__main__':
    unittest.main()
