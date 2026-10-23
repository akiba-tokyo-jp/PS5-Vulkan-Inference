# SPDX-License-Identifier: MIT
import argparse
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from build_checks import BuildInputError
from pc_models.corpus_paths import safe_component,case_output
from pc_models.quality_contract import validate_corpus
from pc_models.queue_contract import AdmissionError
from prepare_corpus import main


INVALID=['','.', '..','../escaped','..\\escaped','/rooted','\\rooted','C:\\escaped','C:relative',
    '\\\\server\\share','//server/share','CON','con.txt','NUL','AUX','PRN','COM1','lpt9.txt',
    'name.','name ','a:b','a/b','a\\b','a'*65,123]


class Paths(unittest.TestCase):
    def corpus(self):
        return json.loads(Path(__file__).with_name('corpus').joinpath('corpus.json').read_text())

    def test_existing_ids_and_shader_names_are_unchanged(self):
        corpus=self.corpus()
        self.assertEqual(validate_corpus(corpus)['cases'],13)
        for item in corpus['cases']:
            self.assertTrue(safe_component(item['id']))
            self.assertTrue(safe_component(item['shader']))

    def test_portable_invalid_components_and_quality_contract_reject(self):
        for identifier in INVALID:
            self.assertFalse(safe_component(identifier))
            corpus=self.corpus()
            corpus['cases'][0]['id']=identifier
            with self.assertRaises(AdmissionError): validate_corpus(corpus)
        for shader in ['../bad.comp','..\\bad.comp','CON.comp','\\\\server\\bad.comp']:
            corpus=self.corpus()
            corpus['cases'][0]['shader']=shader
            with self.assertRaises(AdmissionError): validate_corpus(corpus)

    def test_invalid_ids_reject_before_compiler_data_or_output(self):
        base=Path(__file__).resolve().parents[2]/'.local/corpus-path-checks'
        base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as directory:
            root=Path(directory)
            invalid=INVALID+[str(root/'absolute-output')]
            for index,identifier in enumerate(invalid):
                corpus=self.corpus()
                corpus['cases'][0]['id']=identifier
                source=root/('input'+str(index)+'.json')
                source.write_text(json.dumps(corpus))
                output=root/('output'+str(index))
                args=argparse.Namespace(corpus=source,out=output,glslc=root/'never.exe',spirv_val=root/'never.exe')
                with patch('prepare_corpus.subprocess.run',side_effect=AssertionError('Compiler ran before ID admission')) as compiler,\
                     patch('prepare_corpus.reference',side_effect=AssertionError('Data generation ran before ID admission')) as data:
                    with self.assertRaises(BuildInputError): main(args)
                    compiler.assert_not_called()
                    data.assert_not_called()
                self.assertFalse(output.exists())
                self.assertFalse(list(root.glob('.'+output.name+'.partial-*')))
            self.assertFalse((root/'absolute-output').exists())

    def test_resolved_destination_is_contained_and_escape_is_rejected(self):
        root=Path(__file__).resolve().parents[2]/'.local/corpus-destination-check'
        self.assertEqual(case_output(root,'fp32-odd').parent,root.resolve())
        for identifier in INVALID:
            with self.assertRaises(BuildInputError): case_output(root,identifier)
        # Model a preexisting symlink resolution without requiring host symlink privileges.
        real_resolve=Path.resolve
        target=root/'valid'
        def resolve(path,*args,**kwargs):
            return root.parent/'outside' if path==target else real_resolve(path,*args,**kwargs)
        with patch.object(Path,'resolve',resolve):
            with self.assertRaises(BuildInputError): case_output(root,'valid')

    def test_shader_resolution_cannot_escape_inventory_before_compiler(self):
        base=Path(__file__).resolve().parents[2]/'.local/corpus-path-checks'
        base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as directory:
            root=Path(directory)
            source=root/'corpus.json'
            source.write_text(json.dumps(self.corpus()))
            output=root/'output'
            args=argparse.Namespace(corpus=source,out=output,glslc=root/'never.exe',spirv_val=root/'never.exe')
            real_resolve=Path.resolve
            def resolve(path,*args,**kwargs):
                return root.parent/'outside.comp' if path==root/'gemm.comp' else real_resolve(path,*args,**kwargs)
            with patch.object(Path,'resolve',resolve),\
                 patch('prepare_corpus.subprocess.run',side_effect=AssertionError('Escaped shader reached compiler')) as compiler:
                with self.assertRaises(BuildInputError): main(args)
                compiler.assert_not_called()
            self.assertFalse(output.exists())
            self.assertFalse(list(root.glob('.output.partial-*')))


if __name__=='__main__': unittest.main()
