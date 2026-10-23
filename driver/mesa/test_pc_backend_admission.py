# SPDX-License-Identifier: MIT
import unittest
from pc_models.backend_admission import REQUIRED,current_public_contract,validate_contract
from pc_models.queue_contract import AdmissionError,Buffer,QueueModel


class Backend(unittest.TestCase):
    def fixture(self):
        return dict(schema='public-compute-contract-v1',public_only=True,
                    **{name:'synthetic-public-fixture-v1' for name in REQUIRED})

    def test_current_unknown_public_contract_fails_closed(self):
        with self.assertRaises(AdmissionError): validate_contract(current_public_contract())

    def test_complete_proposal_does_not_enable_backend(self):
        result=validate_contract(self.fixture())
        self.assertTrue(result['contract_complete'])
        self.assertFalse(result['native_backend_implemented'] or result['native_execution_allowed'])
        self.assertIsNone(result['hardware_overlap'])

    def test_each_missing_abi_or_provenance_rejected(self):
        for field in REQUIRED:
            for absent in [None,'','unknown','unverified']:
                value=self.fixture()
                value[field]=absent
                with self.assertRaises(AdmissionError): validate_contract(value)

    def test_nonpublic_and_unreviewed_fields_rejected(self):
        for update in [dict(public_only=False),dict(proprietary_sdk='required'),dict(schema='other')]:
            with self.assertRaises(AdmissionError): validate_contract(dict(self.fixture(),**update))

    def test_reference_kernel_and_transfer_contract(self):
        model=QueueModel(('upload','compute'))
        host,device,out=Buffer([2,4,6]),Buffer([]),Buffer([])
        upload=model.submit('upload',[host],device,lambda x:x)
        compute=model.submit('compute',[device],out,lambda x:[n*n for n in x],dependencies=[upload])
        self.assertTrue(model.wait(compute))
        self.assertEqual(out.values,[4,16,36])
        self.assertFalse(validate_contract(self.fixture())['native_execution_allowed'])


if __name__=='__main__': unittest.main()
