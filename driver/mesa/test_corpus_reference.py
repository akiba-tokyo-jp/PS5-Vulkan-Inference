# SPDX-License-Identifier: MIT
import struct
import unittest
from prepare_corpus import reference


class ReferenceTests(unittest.TestCase):
    def test_gemm_one_and_half_storage(self):
        for kind in ['gemm-fp32', 'gemm-fp16-fp32']:
            left, right, output, groups = reference(dict(kind=kind, m=1, n=1, k=1))
            self.assertEqual(struct.unpack('<f', output)[0], (-15/16)*(-14/16))
            self.assertEqual(len(left), 2 if 'fp16' in kind else 4)
            self.assertEqual(groups, 1)

    def test_q4_independent_integer_oracle(self):
        left, right, output, groups = reference(dict(kind='synthetic-q4-matvec', m=1, n=1, k=8))
        word, = struct.unpack('<I', left)
        vector = struct.unpack('<8f', right)
        expected = sum((((word >> (4*i)) & 15)-8) * vector[i] for i in range(8))
        self.assertEqual(struct.unpack('<f', output)[0], expected)

    def test_reduce_tail_and_modular_wrap(self):
        left, unused, output, groups = reference(dict(kind='reduce-u32', count=65))
        values = struct.unpack('<65I', left)
        self.assertEqual(struct.unpack('<2I', output), (sum(values[:64]) & 0xffffffff, values[64]))
        self.assertEqual(groups, 2)

    def test_strided_wrap(self):
        left, unused, output, groups = reference(dict(kind='strided-u32', count=9, n=7, k=3))
        values = struct.unpack('<7I', left)
        expected = tuple(values[(i*3)%7] ^ 0x9e3779b9 for i in range(9))
        self.assertEqual(struct.unpack('<9I', output), expected)


if __name__ == '__main__':
    unittest.main()
