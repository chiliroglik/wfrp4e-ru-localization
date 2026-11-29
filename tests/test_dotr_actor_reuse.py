import copy,importlib.util,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from validate_dotr_actor_reuse import validate
from native_pack_reader import read_pack
BASE=Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules')
@unittest.skipUnless((BASE/'wfrp4e-dotr/packs/actors').is_dir(),'Private native source unavailable')
class ActorReuse(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.native=read_pack(BASE/'wfrp4e-dotr/packs/actors');cls.core=read_pack(BASE/'wfrp4e-core/packs/items')
  cls.draft=json.loads((ROOT/'translations/expansions/dotr-actor-item-reuse.json').read_text(encoding='utf8'));cls.names=json.loads((ROOT/'translations/expansions/dotr-actor-item-names.json').read_text(encoding='utf8'))
 def test_all_sources_validate(self):
  r=validate(self.native,self.core,self.draft,self.names);self.assertEqual(r['errors'],[]);self.assertEqual(r['items'],5780);self.assertEqual(r['authoredNames'],966)
 def test_reuse_text_tampering_rejected(self):
  d=copy.deepcopy(self.draft)
  for a in d['entries'].values():
   for row in a['items'].values():
    if 'reuse' in row:
     row['description']='Подменённый текст';r=validate(self.native,self.core,d,self.names);self.assertTrue(any('approved description changed' in e for e in r['errors']));return
  self.fail('No reuse fixture')
 def test_native_stats_drift_rejected(self):
  n=copy.deepcopy(self.native);key=next(k for k in n if k.startswith('!actors.items!'));n[key]['system']['testGuard']='changed'
  r=validate(n,self.core,self.draft,self.names);self.assertTrue(any('native Item changed' in e for e in r['errors']))
 def test_missing_item_rejected(self):
  d=copy.deepcopy(self.draft);a=next(iter(d['entries'].values()));a['items'].pop(next(iter(a['items'])))
  r=validate(self.native,self.core,d,self.names);self.assertIn('Embedded item coverage',r['errors'])
 def test_authored_wrong_parent_rejected(self):
  n=copy.deepcopy(self.names);aid=next(iter(n['entries']));n['entries']['WRONG_PARENT']=n['entries'].pop(aid)
  r=validate(self.native,self.core,self.draft,n);self.assertTrue(any('missing name source' in e for e in r['errors']))
if __name__=='__main__':unittest.main()