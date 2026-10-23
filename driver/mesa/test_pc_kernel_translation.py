# SPDX-License-Identifier: MIT
import unittest
from pc_models.kernel_translation import TEMPLATE,translate,reference
from pc_models.queue_contract import AdmissionError


class Translation(unittest.TestCase):
    def test_valid_scalar_tree_and_no_runtime_claim(self):
        result=translate(TEMPLATE.replace('EXPR','a*x[i]+y[i]'))
        self.assertEqual(result['operations'],2)
        self.assertEqual(reference(result['tree'],2,3,4),11)
        self.assertIn('precise float t0',result['glsl'])
        self.assertFalse(result['CUDA_binary_compatibility'] or result['source_runtime_implemented'])

    def test_forbidden_operations_and_runtime_surface(self):
        for expr in ['x[i]/y[i]','sin(x[i])','x[i+1]','__syncthreads()','a**2','warp_shuffle(x[i])','out[i]','a if i else 0']:
            with self.assertRaises(AdmissionError): translate(TEMPLATE.replace('EXPR',expr))

    def test_index_guard_signature_and_source_bounds(self):
        source=TEMPLATE.replace('EXPR','x[i]')
        for broken in [source.replace('i<n','i<=n'),source.replace('unsigned n','int n'),source+' '*4096]:
            with self.assertRaises(AdmissionError): translate(broken)


if __name__=='__main__': unittest.main()
