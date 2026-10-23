# SPDX-License-Identifier: MIT
"""Manual adapter ABI and provenance rejection checks; no GPU services."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
import struct

from build_checks import BuildInputError
from platform_contract import ABI, REQUIRED, REQUIRED_SYMBOLS, SCHEMA, defined_functions, validate


class ContractTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[2] / '.local'
        base.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self.temp.name)
        self.source = self.root / 'adapter.c'
        self.source.write_text('/* MIT: host adapter fixture. */\n')
        body = bytearray(64)
        body[:6] = b'\x7fELF\x02\x01'
        struct.pack_into('<HH', body, 16, 1, 62)
        self.body = bytes(body)
        self.value = dict(schema=SCHEMA, abi=ABI, capabilities=sorted(REQUIRED),
                          object_sha256=hashlib.sha256(self.body).hexdigest(),
                          address32_hi=2, page_bytes=16384, gpu_address_bits=47,
                          persistent_cache_policy='disabled',
                          source_sha256={'adapter.c': hashlib.sha256(self.source.read_bytes()).hexdigest()})

    def tearDown(self):
        self.temp.cleanup()

    def test_generic_and_client_adapters(self):
        for kind in ['generic', 'client-native']:
            value = dict(self.value, adapter=kind)
            self.assertTrue(validate(value, self.body, REQUIRED_SYMBOLS, self.root)['object_verified'])

    def test_rejections(self):
        mutations = [dict(abi=1), dict(capabilities=[]), dict(object_sha256='0' * 64),
                     dict(address32_hi=0), dict(page_bytes=4096), dict(gpu_address_bits=48),
                     dict(persistent_cache_policy='enabled'), dict(source_sha256={}),
                     dict(source_sha256={'../escape.c': '0' * 64})]
        for change in mutations:
            with self.subTest(change=change), self.assertRaises(BuildInputError):
                validate(dict(self.value, **change), self.body, REQUIRED_SYMBOLS, self.root)

    def test_old_object_cannot_claim_callback(self):
        with self.assertRaises(BuildInputError):
            validate(self.value, self.body, {'radv_ps5_platform_get_contract'}, self.root)

    def test_changed_adapter_source(self):
        self.source.write_text('changed\n')
        with self.assertRaises(BuildInputError):
            validate(self.value, self.body, REQUIRED_SYMBOLS, self.root)

    def test_only_strong_functions_from_selected_member(self):
        text = 'adapter.o:\n0000 T real\n0000 W weak\n0000 D data\n U undefined\nother.o:\n0000 T unrelated\n'
        self.assertEqual(defined_functions(text, 'adapter.o'), {'real'})

    def test_wrong_object_architecture(self):
        body = bytearray(self.body)
        struct.pack_into('<H', body, 18, 183)
        value = dict(self.value, object_sha256=hashlib.sha256(body).hexdigest())
        with self.assertRaises(BuildInputError):
            validate(value, bytes(body), REQUIRED_SYMBOLS, self.root)


if __name__ == '__main__':
    unittest.main()
