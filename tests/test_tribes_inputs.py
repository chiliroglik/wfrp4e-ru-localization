"""Portable checks: every approved Tribes input field survives assembly with stable IDs."""
from pathlib import Path
import json,hashlib,unittest
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(p.read_text(encoding='utf8'))
class TribesInputs(unittest.TestCase):
 def test_approved_payload_and_coverage(self):
  audit=load(ROOT/'translations/imports/tribes/SOURCE.json')
  for member,h in audit['members'].items():
   p=ROOT/'translations/imports/tribes'/Path(member).name;self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),h)
   source=load(p);kind=p.name.split('.')[-2];out=load(ROOT/'module/translations'/p.name);bindings=audit['bindings']['wfrp4e-tribes.'+kind];self.assertEqual(set(out['entries']),set(bindings))
   for id,b in bindings.items():
    before=source['entries'][b['inputKey']];after=out['entries'][id];self.assertEqual(before['name'],after['name'])
    if kind=='journals':
     pages=after['pages']['children'];self.assertEqual(len(pages),len(before['pages']))
     for key,pg in before['pages'].items():
      found=[v for pid,v in pages.items() if key in [pid,v['fields']['name']['source']]];self.assertEqual(len(found),1)
      self.assertEqual(found[0]['fields']['name']['translation'],pg['name'])
      if 'text'in pg:self.assertEqual(found[0]['fields']['text.content']['translation'],pg['text'])
    elif kind=='actors':
     self.assertEqual(set(before['items']),set(after['items']['children']))
     for iid,t in before['items'].items():self.item(t,after['items']['children'][iid])
     for f in ['description','gmnotes']:
      if f in before:self.assertEqual(before[f],after[f]['translation'])
    elif kind=='items':
     if 'description'in before:self.assertEqual(before['description'],after['description']['translation'])
     for eid,t in before.get('effects',{}).items():self.assertEqual(t['name'],after['effects']['children'][eid]['fields']['name']['translation'])
    elif kind=='tables':
     self.assertEqual(set(before['results']),set(after['results']['children']))
     for rid,t in before['results'].items():
      for f,v in t.items():self.assertEqual(v,after['results']['children'][rid]['fields'][f]['translation'])
 def item(self,t,b):
  for f,v in t.items():
   if f=='effects':
    for eid,e in v.items():self.assertEqual(e['name'],b['children']['effects'][eid]['fields']['name']['translation'])
   else:self.assertEqual(v,b['fields']['name' if f=='name'else'system.description.value']['translation'])
if __name__=='__main__':unittest.main()