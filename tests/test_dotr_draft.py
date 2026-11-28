import copy,importlib.util,json,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
INPUT=Path('D:/\u0412\u0430\u0445\u0430/translation-stage/text-inventory/wfrp4e-dotr.journals.jsonl')
@unittest.skipUnless(INPUT.is_file(),'Private text-only inventory is not available')
class DotrDraftTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  spec=importlib.util.spec_from_file_location('dotr_authoring',ROOT/'tools/dotr_authoring.py');cls.mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.mod)
 def check_mutation(self,fn,expected):
  data=copy.deepcopy(self.mod.load());fn(data)
  with patch.object(self.mod,'load',return_value=data):result=self.mod.validate()
  self.assertTrue(any(expected in e for e in result['errors']),result)
 def test_all_translated_pages_validate(self):
  r=self.mod.validate();self.assertEqual(r['errors'],[]);self.assertGreaterEqual(r['translatedPages'],70);self.assertFalse(r['integrated']);self.assertFalse(r['runtimeTested'])
 def test_source_hash_guard(self):
  def mutate(d):next(iter(next(iter(d['entries'].values()))['pages'].values()))['sourceBodySha256']='0'*64
  self.check_mutation(mutate,'source hash mismatch')
 def test_uuid_target_guard(self):
  def mutate(d):
   for j in d['entries'].values():
    for p in j['pages'].values():
     if '@UUID[Actor.' in p['text']:p['text']=p['text'].replace('@UUID[Actor.','@UUID[JournalEntry.',1);return
  self.check_mutation(mutate,'command changed')
 def test_html_attribute_guard(self):
  def mutate(d):
   p=next(iter(next(iter(d['entries'].values()))['pages'].values()));p['text']=p['text'].replace('<p>','<p class="changed">',1)
  self.check_mutation(mutate,'HTML tags changed')
 def test_numeric_guard(self):
  def mutate(d):
   p=d['entries']['GRfHptMWT9wKuoML']['pages']['6VhD3boDu3sa26jZ'];p['text']=p['text'].replace('-30','-31',1)
  self.check_mutation(mutate,'numeric text changed')
 def test_approved_temple_correction_is_scoped(self):
  row=self.mod.PAGES['0wbxfMWPYQp5il2A']
  original=self.mod.field(row,'text.content');fixed=self.mod.effective_source(row)
  self.assertIn('[[/br 1D10] cannibals',original)
  self.assertNotIn('[[/br 1D10] cannibals',fixed)
  self.assertIn('[[/br 1d10 # Cannibal Encounter]]{40%}',fixed)
  other=self.mod.PAGES['jberdZpMtWm8UQfT']
  self.assertEqual(self.mod.effective_source(other),self.mod.field(other,'text.content'))
 def test_approved_correction_rejects_changed_source(self):
  row=copy.deepcopy(self.mod.PAGES['0wbxfMWPYQp5il2A'])
  for f in row['fields']:
   if f['field']=='text.content':f['original']+='unexpected source change'
  with self.assertRaisesRegex(ValueError,'source hash mismatch'):self.mod.effective_source(row)
 def test_handout_transcript_bindings(self):
  data=json.loads((ROOT/'translations/expansions/dotr-handout-transcripts.json').read_text(encoding='utf8'))
  self.assertEqual(len(data['entries']),18)
  for pid,p in data['entries'].items():
   row=self.mod.PAGES[pid]
   self.assertEqual(row['recordKey'],f"!journal.pages!{p['journalId']}.{pid}")
   self.assertIn(p['sourceImage'],self.mod.field(row,'text.content'))
   self.assertEqual(len(p['sourceImageSha256']),64)
   self.assertTrue(p['visuallyRead']);self.assertFalse(p['integrated']);self.assertFalse(p['runtimeTested'])
   self.assertIn('<p>',p['text'])
 def test_complete_journal_id_coverage(self):
  d=self.mod.load()
  for jid in ['gnr5Hw8IJgA62V3R','49qp95QA3aWDRmWS','WR8ZAD6yw9lYgzeY','uHClvCto8icrUp9P']:
   native={p['id'] for p in self.mod.PAGES.values() if p['recordKey'].startswith('!journal.pages!'+jid+'.')}
   self.assertEqual(set(d['entries'][jid]['pages']),native)
if __name__=='__main__':unittest.main()