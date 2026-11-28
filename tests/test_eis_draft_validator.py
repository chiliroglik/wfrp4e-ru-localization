import copy
import hashlib
import importlib.util
import unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location('eis_validator',Path(__file__).resolve().parents[1]/'tools/validate_eis_draft.py')
validator=importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

class EISDraftValidationTests(unittest.TestCase):
    def setUp(self):
        original='<h3>Weather</h3><p>@Pay[2gc]{Price} [[/r 1d10]]</p><img src="test.webp"><table><tr><td>12</td></tr></table>'
        translated='<h3 id="weather">Погода</h3><p>@Pay[2gc]{Цена} [[/r 1d10]]</p><img src="test.webp"><table><tr><td>12</td></tr></table>'
        self.source={'packs':{'journals':[{'_id':'journal','name':'Test','pages':[{'_id':'page','name':'Weather','text':{'content':original}}]}]}}
        self.titles={'collection':'wfrp4e-eis.journals','entries':{'journal':{'sourceName':'Test','name':'Тест','pages':{'page':{'sourceName':'Weather','name':'Погода'}}}}}
        self.bodies={'collection':'wfrp4e-eis.journals','entries':{'journal':{'sourceName':'Test','name':'Тест','pages':{'page':{'sourceName':'Weather','name':'Погода','text':translated,'sourceSha256':hashlib.sha256(original.encode()).hexdigest()}}}}}
    def errors(self):return validator.validate(self.source,self.titles,self.bodies)['errors']
    def change(self,a,b):self.bodies['entries']['journal']['pages']['page']['text']=self.bodies['entries']['journal']['pages']['page']['text'].replace(a,b)
    def test_translated_display_preserves_existing_mechanics(self):self.assertEqual(self.errors(),[])
    def test_payment_parameter_change_is_rejected(self):
        self.change('2gc','3gc');self.assertTrue(any('inline target changed' in e for e in self.errors()))
    def test_roll_change_is_rejected(self):
        self.change('1d10','2d10');self.assertTrue(any('inline roll changed' in e for e in self.errors()))
    def test_numeric_table_change_is_rejected(self):
        self.change('<td>12','<td>13');self.assertTrue(any('numeric table cell changed' in e for e in self.errors()))
    def test_art_change_is_rejected(self):
        self.change('test.webp','other.webp');self.assertTrue(any('image changed' in e for e in self.errors()))
    def test_changed_source_is_rejected(self):
        self.source['packs']['journals'][0]['pages'][0]['text']['content']+=' changed';self.assertTrue(any('source hash mismatch' in e for e in self.errors()))
    def test_untranslated_bare_list_prose_is_rejected(self):
        self.bodies['entries']['journal']['pages']['page']['text']+='<ul><li>The emperor has issued a new edict concerning every citizen.</li></ul>'
        self.assertTrue(any('untranslated English prose' in e for e in self.errors()))
    def test_native_english_command_parameters_are_not_prose(self):
        self.change('@Pay[2gc]', '@Exp[5,The emperor has issued a new edict concerning every citizen]')
        self.assertFalse(any('untranslated English prose' in e for e in self.errors()))
if __name__=='__main__':unittest.main()
