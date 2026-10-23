# SPDX-License-Identifier: MIT
import copy
import json
import math
from pathlib import Path
import unittest
from pc_models.quality_contract import admit_quality,quality,validate_corpus,validate_driver_selection,KINDS
from pc_models.queue_contract import AdmissionError


class Quality(unittest.TestCase):
    def test_actual_corpus_has_independent_arithmetic_and_memory_cases(self):
        corpus=json.loads(Path(__file__).with_name('corpus').joinpath('corpus.json').read_text())
        self.assertEqual(validate_corpus(corpus)['cases'],13)
        for kind in KINDS:
            broken=copy.deepcopy(corpus)
            broken['cases']=[x for x in corpus['cases'] if x['kind']!=kind]
            with self.assertRaises(AdmissionError): validate_corpus(broken)

    def test_composed_quantized_gemm_and_reduction_reference(self):
        # Owned synthetic signed nibbles, not GGML block layout.
        packed=[0x21,0x87,0xf4,0x65]
        signed=[n-16 if n>=8 else n for byte in packed for n in [byte&15,byte>>4]]
        self.assertEqual(signed,[1,2,7,-8,4,-1,5,6])
        weights=[x/8 for x in signed]
        rows=[[((r*3+k)%7-3)/4 for k in range(8)] for r in range(5)]
        output=[sum(x*y for x,y in zip(row,weights)) for row in rows]
        # Independently expanded integer dot products before the /4 and /8 scales.
        expected=[numerator/32 for numerator in [-15,-23,18,-11,16]]
        self.assertEqual(output,expected)
        self.assertTrue(admit_quality(expected,output)['passed'])
        self.assertTrue(admit_quality([sum(expected)],[sum(output)])['passed'])

    def test_exact_GPU_AB_does_not_override_CPU_error(self):
        with self.assertRaises(AdmissionError): admit_quality([1,2],[1,2.001],GPU_AB_exact=True)

    def test_historical_failed_quality_gate_remains_failed(self):
        historical_NRMSE=0.01159915
        historical_limit=0.01
        self.assertGreater(historical_NRMSE,historical_limit)
        self.assertFalse(historical_NRMSE<=historical_limit)

    def test_zero_reference_nonfinite_extent_and_relaxation(self):
        self.assertTrue(quality([0,0],[0,0])['passed'])
        self.assertFalse(quality([0],[0.000001])['passed'])
        for ref,cand in [([1],[float('nan')]),([float('inf')],[1]),([1],[]),([],[])]:
            with self.assertRaises(AdmissionError): quality(ref,cand)
        with self.assertRaises(AdmissionError): quality([1],[1],max_abs=0.1)

    def test_model_independent_profile_and_cache_policy(self):
        baseline=dict(source_revision='1'*40,profile='vector-control',selectors=['hardware','precision'],persistent_cache_enabled=False)
        self.assertTrue(validate_driver_selection(baseline)['shared_driver'])
        for change in [dict(model='MOSS'),dict(selectors=['model-name']),dict(persistent_cache_enabled=True),dict(source_revision='HEAD')]:
            with self.assertRaises(AdmissionError): validate_driver_selection(dict(baseline,**change))

    def test_duplicate_escape_and_historical_override_rejected(self):
        corpus=json.loads(Path(__file__).with_name('corpus').joinpath('corpus.json').read_text())
        for mode in ['duplicate','escape','historical']:
            broken=copy.deepcopy(corpus)
            if mode=='duplicate': broken['cases'].append(broken['cases'][0])
            if mode=='escape': broken['cases'][0]['shader']='../client.comp'
            if mode=='historical': broken['future_native_protocol']['historical_failed_llm_quality_gates_overridden']=True
            with self.assertRaises(AdmissionError): validate_corpus(broken)

    def test_scaled_norm_rejects_tiny_error_and_handles_huge_values(self):
        for magnitude in [math.ulp(0.0),1e-300,1e-200,1e200,1e308]:
            result=quality([magnitude],[0.0])
            self.assertEqual(result['NRMSE'],1.0)
            self.assertFalse(result['passed'])
            self.assertTrue(quality([magnitude],[magnitude])['passed'])
        result=quality([-1e308],[1e308])
        self.assertEqual(result['NRMSE'],2.0)
        self.assertFalse(result['passed'])
        self.assertTrue(math.isinf(quality([1e-300],[1e300])['NRMSE']))
        self.assertEqual(quality([1e200,-1e200],[0,0])['NRMSE'],1.0)
        with self.assertRaises(AdmissionError): admit_quality([1e-200],[0.0],GPU_AB_exact=True)


if __name__=='__main__': unittest.main()
