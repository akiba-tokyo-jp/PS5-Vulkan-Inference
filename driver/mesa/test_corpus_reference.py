# SPDX-License-Identifier: MIT
import struct
import unittest
from prepare_corpus import reference
from build_checks import BuildInputError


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

    def test_half_gemm_then_CPU_reduction_combination(self):
        left,right,output,_=reference(dict(kind='gemm-fp16-fp32',m=7,n=11,k=9))
        a,b=struct.unpack('<63e',left),struct.unpack('<99e',right)
        expected=[0.0]*77
        for r in range(7):
            for k in range(9):
                for c in range(11): expected[r*11+c]+=a[r*9+k]*b[k*11+c]
        actual=struct.unpack('<77f',output)
        self.assertEqual(actual,tuple(expected))
        self.assertEqual(sum(actual),sum(expected))

    def test_quantized_then_half_storage_combination(self):
        packed,vector,output,_=reference(dict(kind='synthetic-q4-matvec',m=3,n=1,k=8))
        words=struct.unpack('<3I',packed)
        x=struct.unpack('<8f',vector)
        independent=[sum((((word>>(4*i))&15)-8)*x[i] for i in range(8)) for word in words]
        self.assertEqual(struct.unpack('<3f',output),tuple(independent))
        self.assertEqual(struct.unpack('<3e',struct.pack('<3e',*independent)),tuple(independent))

    def test_invalid_and_excessive_dimensions_fail_before_generation(self):
        cases=[dict(kind='unknown'),dict(kind='gemm-fp32',m=0,n=1,k=1),
            dict(kind='gemm-fp32',m=True,n=1,k=1),dict(kind='gemm-fp32',m=512,n=512,k=512),
            dict(kind='synthetic-q4-matvec',m=1,n=2,k=8),dict(kind='synthetic-q4-matvec',m=4096,n=1,k=65536),
            dict(kind='reduce-u32',count=-1),dict(kind='reduce-u32',count=1024*1024+1),
            dict(kind='strided-u32',count=1,n=0,k=1),dict(kind='strided-u32',count=1,n=1,k=1<<32)]
        for case in cases:
            with self.assertRaises(BuildInputError): reference(case)


if __name__ == '__main__':
    unittest.main()
