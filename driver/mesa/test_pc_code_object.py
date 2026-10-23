# SPDX-License-Identifier: MIT
import struct
import unittest
from pc_models.code_object import inspect,runtime_admission,RUNTIME_REQUIREMENTS
from pc_models.queue_contract import AdmissionError


def ELF():
    data=bytearray(256)
    data[:7]=b'\x7fELF\x02\x01\x01'
    struct.pack_into('<HHIQQQIHHHHHH',data,16,3,224,1,0,64,0,0,64,56,1,0,0,0)
    struct.pack_into('<IIQQQQQQ',data,64,1,5,128,0x1000,0,16,32,1)
    return data


class Objects(unittest.TestCase):
    def test_public_format_structure_does_not_admit_runtime(self):
        report=inspect(bytes(ELF()))
        self.assertEqual(report['load_segments'],1)
        self.assertFalse(report['native_load_allowed'] or report['ISA_compatibility_verified'])
        with self.assertRaises(AdmissionError): runtime_admission({},report)

    def test_truncation_and_excessive_size(self):
        for count in [0,4,63,64,100,130]:
            with self.assertRaises(AdmissionError): inspect(bytes(ELF()[:count]))
        with self.assertRaises(AdmissionError): inspect(bytes(16*1024*1024+1))

    def test_machine_class_endianness_and_table_bounds(self):
        changes=[(4,b'\x01'),(5,b'\x02'),(18,b'\x3e\x00'),(32,struct.pack('<Q',250)),
                 (54,struct.pack('<H',55)),(56,struct.pack('<H',129))]
        for offset,value in changes:
            body=ELF()
            body[offset:offset+len(value)]=value
            with self.assertRaises(AdmissionError): inspect(bytes(body))

    def test_segment_size_overflow_permissions_and_alignment(self):
        for offset,value,fmt in [(96,64,'Q'),(80,(1<<64)-8,'Q'),(68,7,'I'),(112,3,'Q'),(72,250,'Q')]:
            body=ELF()
            struct.pack_into('<'+fmt,body,offset,value)
            with self.assertRaises(AdmissionError): inspect(bytes(body))

    def test_note_payload_bounds(self):
        body=ELF()
        struct.pack_into('<IIQQQQQQ',body,64,4,0,128,0,0,20,20,4)
        struct.pack_into('<III',body,128,4,4,7)
        body[140:144]=b'AMD\0'
        self.assertEqual(inspect(bytes(body))['notes'][0]['descriptor_bytes'],4)
        struct.pack_into('<I',body,132,100)
        with self.assertRaises(AdmissionError): inspect(bytes(body))

    def test_unknown_abi_is_reported_not_assumed_supported(self):
        body=ELF()
        body[7],body[8]=255,255
        report=inspect(bytes(body))
        self.assertEqual(report['ABI_version'],255)
        with self.assertRaises(AdmissionError):
            runtime_admission(dict.fromkeys(RUNTIME_REQUIREMENTS,True),report)

    def test_each_runtime_dependency_remains_required(self):
        report=dict(ISA_compatibility_verified=True,runtime_ABI_verified=True)
        ready=dict.fromkeys(RUNTIME_REQUIREMENTS,True)
        for name in RUNTIME_REQUIREMENTS:
            with self.assertRaises(AdmissionError): runtime_admission(dict(ready,**{name:None}),report)
        self.assertFalse(runtime_admission(ready,report)['native_load_allowed'])


if __name__=='__main__': unittest.main()
