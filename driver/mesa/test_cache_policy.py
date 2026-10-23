# SPDX-License-Identifier: MIT
import unittest
from build_checks import BuildInputError
from cache_policy import validate_client_policy


class PolicyTests(unittest.TestCase):
    def test_disabled_persistence_and_live_reuse(self):
        policy = dict(schema='ps5-client-cache-policy-v1', disk_shader_cache=False,
                      serialized_pipeline_cache_read=False, serialized_pipeline_cache_write=False,
                      memory_pipeline_reuse=True, qualification='offline-only-native-pending')
        self.assertTrue(validate_client_policy(policy))
        for field in ['disk_shader_cache', 'serialized_pipeline_cache_read', 'serialized_pipeline_cache_write']:
            with self.subTest(field=field), self.assertRaises(BuildInputError):
                validate_client_policy(dict(policy, **{field: True}))

    def test_missing_declaration_is_rejected(self):
        with self.assertRaises(BuildInputError):
            validate_client_policy({})


if __name__ == '__main__':
    unittest.main()
