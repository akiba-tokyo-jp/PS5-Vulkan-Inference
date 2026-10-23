# SPDX-License-Identifier: MIT
"""Archive layout fixtures; no compiler, target or archiver is executed."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from build_idle_marker import ROOT,members
from build_members import replace_occurrences


def unpadded_archive(entries):
    result=bytearray(b'!<arch>\n')
    for name,body in entries:
        encoded=name.encode('utf-8')
        payload=encoded+body
        result+=('%-16s%-12s%-6s%-6s%-8s%-10s`\n'%
                 ('#1/'+str(len(encoded)),'0','0','0','100644',len(payload))).encode('ascii')
        result+=payload
        if len(payload)%2: result+=b'\n'
    return bytes(result)


def extended_body_offsets(path):
    data=Path(path).read_bytes()
    at=8
    offsets=[]
    while at<len(data):
        header=data[at:at+60]
        length=int(header[:16].decode().strip()[3:])
        size=int(header[48:58])
        stored=data[at+60:at+60+length]
        offsets.append((at+60+length,stored))
        at+=60+size+size%2
    return offsets


class ArchiveAlignment(unittest.TestCase):
    def setUp(self):
        base=ROOT/'.local/archive-alignment-checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=base)
        self.root=Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def rewrite(self,entries,replacements=None):
        base=self.root/'base.a'
        output=self.root/'aligned.a'
        base.write_bytes(unpadded_archive(entries))
        original=base.read_bytes()
        with patch('build_members.run') as indexer:
            replace_occurrences(base,output,replacements or {},'ar')
        indexer.assert_called_once_with(['ar','--format=gnu','s',output])
        self.assertEqual(base.read_bytes(),original)
        for offset,stored in extended_body_offsets(output):
            self.assertEqual(offset%8,0)
            self.assertLessEqual(len(stored)-len(stored.rstrip(b'\0')),7)
        return members(output,with_content=True)

    def test_all_name_and_body_length_residues_align_actual_file_offsets(self):
        entries=[]
        for name_residue in range(8):
            name='x'*((name_residue-2)%8+8)+'.o'
            self.assertEqual(len(name.encode())%8,name_residue)
            for body_residue in range(8):
                entries.append((name,b'\x7fELF'+bytes(body_residue+4)))
        result=self.rewrite(entries)
        self.assertEqual(list(result.values()),[body for name,body in entries])
        self.assertEqual(len(result),64)

    def test_duplicate_occurrences_replace_only_selected_body_and_preserve_order(self):
        entries=[('same.o',b'\x7fELFfirst'),('middle.o',b'\x7fELFmiddle'),('same.o',b'\x7fELFsecond')]
        replacement=self.root/'replacement.o'
        replacement.write_bytes(b'\x7fELFchanged')
        result=self.rewrite(entries,{('same.o',1):replacement})
        self.assertEqual(list(result),[('same.o',0),('middle.o',0),('same.o',1)])
        self.assertEqual(list(result.values()),[entries[0][1],entries[1][1],replacement.read_bytes()])

    def test_UTF8_name_padding_counts_encoded_bytes_and_round_trips_name(self):
        name='shader-\u03bb-\u6f22.o'
        self.assertNotEqual(len(name),len(name.encode('utf-8')))
        result=self.rewrite([(name,b'\x7fELFbody')])
        self.assertEqual(list(result),[(name,0)])
        self.assertEqual(result[(name,0)],b'\x7fELFbody')

    def test_empty_archive_keeps_ordinary_magic_and_indexes_once(self):
        self.assertEqual(self.rewrite([]),{})
        self.assertEqual((self.root/'aligned.a').read_bytes(),b'!<arch>\n')


if __name__=='__main__': unittest.main()
