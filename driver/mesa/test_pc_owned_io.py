# SPDX-License-Identifier: MIT
import unittest
import zlib
from pc_models.owned_io import OwnedIO
from pc_models.queue_contract import AdmissionError


class IO(unittest.TestCase):
    def fixture(self):
        body=bytes(range(128))*8
        compressed=zlib.compress(body)
        return body,compressed,OwnedIO(len(compressed),len(body),len(body))

    def ready(self):
        body,raw,model=self.fixture()
        model.append(raw[:7],3)
        model.append(raw[7:],5)
        model.finish_read()
        model.decompress(7)
        return body,model

    def test_partial_reads_exact_decompress_and_warm_phase_accounting(self):
        body,model=self.ready()
        for duration in [11,13]:
            model.begin_compute(lambda x:bytes(n^0x55 for n in x),duration)
            self.assertEqual(model.complete_compute(),bytes(n^0x55 for n in body))
        self.assertEqual(model.counts,dict(read_chunks=2,decompress=1,compute=2))
        self.assertEqual(model.phase_cost_inputs,dict(load=8,decompress=7,compute=24))
        model.release()
        self.assertEqual(model.state,'released')

    def test_early_release_and_missing_compute_completion(self):
        _,model=self.ready()
        model.begin_compute(lambda x:x)
        with self.assertRaises(AdmissionError): model.release()
        with self.assertRaises(AdmissionError): model.complete_compute(None)
        self.assertTrue(model.retained)
        with self.assertRaises(AdmissionError): model.release()
        model.ordinary_close()
        self.assertEqual(model.state,'released')

    def test_incomplete_read_and_cancel_latch(self):
        for completion in [True,False,None]:
            _,raw,model=self.fixture()
            model.append(raw[:-1])
            with self.assertRaises(AdmissionError): model.finish_read(completion)
            self.assertTrue(model.retained)
            with self.assertRaises(AdmissionError): model.append(raw[-1:])

    def test_corrupt_trailing_truncated_and_expansion_payloads(self):
        body,raw,_=self.fixture()
        for payload,expected,capacity in [(b'corrupt',len(body),len(body)),(raw+b'x',len(body),len(body)),
                (raw[:-1],len(body),len(body)),(zlib.compress(b'X'*4096),16,16)]:
            model=OwnedIO(len(payload),expected,capacity)
            model.append(payload)
            model.finish_read()
            with self.assertRaises(AdmissionError): model.decompress()
            self.assertTrue(model.retained)

    def test_allocation_and_compute_failures(self):
        _,raw,model=self.fixture()
        model.append(raw)
        model.finish_read()
        with self.assertRaises(AdmissionError): model.decompress(allocate=False)
        _,model=self.ready()
        with self.assertRaises(AdmissionError): model.begin_compute(lambda x:1/0)
        self.assertTrue(model.retained)

    def test_size_overrun_invalid_cost_and_phase_order(self):
        _,raw,model=self.fixture()
        with self.assertRaises(AdmissionError): model.append(raw+b'x')
        _,raw,model=self.fixture()
        with self.assertRaises(AdmissionError): model.append(raw,-1)
        _,_,model=self.fixture()
        with self.assertRaises(AdmissionError): model.decompress()
        for sizes in [(0,1,1),(10,20,19),(1,1,16*1024*1024+1)]:
            with self.assertRaises(AdmissionError): OwnedIO(*sizes)


if __name__=='__main__': unittest.main()
