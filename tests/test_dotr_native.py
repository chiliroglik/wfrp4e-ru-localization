import copy,importlib.util,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('dotr_native',ROOT/'tools/validate_dotr_native.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
class ProseGuards(unittest.TestCase):
 def test_translation_keeps_commands_and_html(self):
  self.assertEqual(v.prose_errors('<p>Take @UUID[Actor.A]{Hans} and [[/r 1d10]] coins: +20.</p>','<p>Возьмите @UUID[Actor.A]{Ганс} и [[/r 1d10]] монет: +20.</p>'),[])
 def test_uuid_target_change_rejected(self):
  self.assertIn('commands changed',v.prose_errors('@UUID[Actor.A]{Hans}','@UUID[Actor.B]{Ганс}'))
 def test_rule_number_change_rejected(self):
  self.assertIn('numbers changed',v.prose_errors('2 yards, -10 WS','3 ярда, -10 ББ'))
 def test_markup_attribute_change_rejected(self):
  self.assertIn('HTML changed',v.prose_errors('<p class="a">Text</p>','<p class="b">Текст</p>'))
 def test_entity_minus_preserved(self):
  self.assertEqual(v.prose_errors('Test &ndash;10','Проверка –10'),[])
NATIVE=Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules/wfrp4e-dotr')
@unittest.skipUnless((NATIVE/'packs/actors').is_dir(),'Private installed source unavailable')
class NativeBindings(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  s=importlib.util.spec_from_file_location('reader',ROOT/'tools/native_pack_reader.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
  cls.packs={k:m.read_pack(NATIVE/'packs'/k) for k in ['items','tables','scenes','actors','journals']};cls.drafts=v.load_drafts()
 def check_mutation(self,mutate,expected):
  d=copy.deepcopy(self.drafts);mutate(d);result=v.validate(self.packs,d)
  self.assertTrue(any(expected in x for x in result['errors']),result['errors'])
 def test_native_bindings(self):
  r=v.validate(self.packs,self.drafts);self.assertEqual(r['errors'],[]);self.assertEqual(r['actorNames'],178);self.assertFalse(r['integrated']);self.assertFalse(r['runtimeTested'])
 def test_actor_hash(self):
  self.check_mutation(lambda d:next(iter(next(iter(d['actorDetails']['entries'].values()))['fields'].values())).__setitem__('sourceSha256','0'*64),'narrative source hash')
 def test_table_range(self):
  self.check_mutation(lambda d:next(iter(next(iter(d['tables']['entries'].values()))['results'].values())).__setitem__('range',[0,999]),'range changed')
 def test_scene_geometry(self):
  self.check_mutation(lambda d:next(iter(d['scenes']['entries'].values())).__setitem__('width',999),'geometry emitted')
 def test_executable_script_hash(self):
  def mutate(d):
   for row in d['items']['entries'].values():
    for effect in row['effects']['effects'].values():
     if effect['scripts']:effect['scripts'][0]['scriptSha256']='0'*64;return
   self.fail('No script fixture')
  self.check_mutation(mutate,'executable script changed')
if __name__=='__main__':unittest.main()