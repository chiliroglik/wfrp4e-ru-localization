from pathlib import Path
import sys,json,collections
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
from native_pack_reader import read_pack
from validate_dotr_native import record_sha,sha,prose_errors
from build_dotr_actor_bindings import setup_vocab,vocab
BASE=Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules/wfrp4e-dotr')
def build():
 setup_vocab();vocab.update({'Boris':'Борис','Sergeant Klinger':'Сержант Клингер'})
 native=read_pack(BASE/'packs/scenes');texts=json.loads((R/'translations/expansions/dotr-scene-delta-item-text.json').read_text(encoding='utf8'))['entries'];entries={};counts=collections.Counter();missing=set()
 def tr(s):
  if s not in vocab:missing.add(s);return s
  return vocab[s]
 def effect(src):
  b={'nativeRecordSha256':record_sha(src),'scripts':[]};counts['effects']+=1
  if src.get('name'):b.update(sourceName=src['name'],name=tr(src['name']))
  assert not src.get('description'),'Nonempty Scene effect description'
  for i,s in enumerate(src.get('system',{}).get('scriptData',[])):
   b['scripts'].append({'index':i,'sourceLabel':s.get('label',''),'label':tr(s.get('label','')),'trigger':s.get('trigger'),'scriptSha256':sha(s.get('script','')),'optionsSha256':record_sha(s.get('options',{}))});counts['scriptLabels']+=1
  return b
 for key,src in native.items():
  if not key.startswith('!scenes.tokens.delta!'):continue
  sid,tid,did=key.split('!')[2].split('.');token=native['!scenes.tokens!'+sid+'.'+tid];row={'actorId':token.get('actorId'),'deltaId':did,'nativeRecordSha256':record_sha(src),'items':{},'effects':{}};counts['deltas']+=1
  if src.get('name'):row.update(sourceName=src['name'],name=tr(src['name']))
  for iid in src.get('items',[]):
   ik='!scenes.tokens.delta.items!'+sid+'.'+tid+'.'+did+'.'+iid;item=native[ik];b=texts[ik];body=item.get('system',{}).get('description',{}).get('value') or ''
   assert b['sourceDescriptionSha256']==sha(body) and b['nativeRecordSha256']==record_sha(item) and not prose_errors(body,b['description']),ik
   out={**b,'sourceDescription':body,'effects':{}}
   for eid in item.get('effects',[]):out['effects'][eid]=effect(native['!scenes.tokens.delta.items.effects!'+sid+'.'+tid+'.'+did+'.'+iid+'.'+eid])
   row['items'][iid]=out;counts['items']+=1
  for eid in src.get('effects',[]):row['effects'][eid]=effect(native['!scenes.tokens.delta.effects!'+sid+'.'+tid+'.'+did+'.'+eid])
  entries.setdefault(sid,{'tokens':{}})['tokens'][tid]=row
 assert not missing,sorted(missing)
 assert counts['deltas']==176 and counts['items']==145 and counts['effects']==30
 result={'collection':'wfrp4e-dotr.scenes','sourceVersion':'7.2.0','status':'authoring-not-integrated','counts':dict(counts),'entries':entries};(R/'translations/expansions/dotr-scene-delta-bindings.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(counts))
if __name__=='__main__':build()