from pathlib import Path
import sys,json,ast,re,collections
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
from native_pack_reader import read_pack
from validate_dotr_native import sha,record_sha
BASE=Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules');vocab={}
def walk(x):
 if isinstance(x,dict):
  for a,b in [('sourceName','name'),('sourceLabel','label'),('source','translation')]:
   if isinstance(x.get(a),str) and isinstance(x.get(b),str) and x[a] and x[b]:vocab.setdefault(x[a],x[b])
   elif isinstance(x.get(a),list) and isinstance(x.get(b),list) and len(x[a])==len(x[b]):
    for s,t in zip(x[a],x[b]):
     if isinstance(s,str) and isinstance(t,str):vocab.setdefault(s,t)
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
def get(name):return json.loads((R/'translations/expansions'/name).read_text(encoding='utf8'))
def setup_vocab():
 for p in sorted((R/'module/data').glob('*.json'))+sorted((R/'translations/expansions').glob('*.json')):
  if p.name=='dotr-actor-bindings.json':continue
  try:walk(json.loads(p.read_text(encoding='utf8')))
  except (ValueError,UnicodeError):pass
 vocab.update(get('dotr-display-vocabulary.json')['entries'])
 vocab.update({'Encumbrance 1':'Нагрузка 1','Naiad War-Form: Flood - Bonus':'Боевая форма наяды: Половодье — бонус','Naiad War-Form: Meandering':'Боевая форма наяды: Излучина','Naiad War-Form: Flood - Weapon':'Боевая форма наяды: Половодье — оружие','Naiad War-Form: Rapids':'Боевая форма наяды: Пороги','Toggle Two–handed':'Переключить двуручный хват','Fellowship with Flaking Skin visible':'Общительность при видимом шелушении кожи'})
 core=read_pack(BASE/'wfrp4e-core/packs/items');ct=json.loads((R/'module/translations/wfrp4e-core.items.json').read_text(encoding='utf8'))['entries']
 for k,v in core.items():
  if k.startswith('!items!') and v['_id'] in ct:vocab.setdefault(v['name'],ct[v['_id']]['name'])

def build():
 runtimeAliasPath=R/'translations/expansions/dotr-runtime-aliases.json';runtimeAliases=json.loads(runtimeAliasPath.read_text(encoding='utf8')).get('entries',{}) if runtimeAliasPath.exists() else {}
 fieldLocales=get('dotr-field-locales.json')['fields'];extra=get('dotr-actor-extra-fields.json')
 setup_vocab();native=read_pack(BASE/'wfrp4e-dotr/packs/actors');names=get('dotr-actor-names.json')['entries'];details=get('dotr-actor-details.json')['entries'];reuse=get('dotr-actor-item-reuse.json')['entries'];empty=get('dotr-actor-item-names.json')['entries'];authored=get('dotr-actor-item-text.json')['entries'];unknown=collections.Counter();counts=collections.Counter();entries={}
 def tr(s):
  if s in vocab:return vocab[s]
  unknown[s]+=1;return s
 def effect(e):
  counts['effects']+=1;assert not e.get('description'),'Nonempty effect description requires authoring'
  scripts=[]
  for i,s in enumerate(e.get('system',{}).get('scriptData',[])):
   counts['scriptLabels']+=1;scripts.append({'index':i,'sourceLabel':s.get('label',''),'label':tr(s.get('label','')),'trigger':s.get('trigger'),'scriptSha256':sha(s.get('script','')),'trimmedScriptSha256':sha(s.get('script','').strip()),'optionsSha256':record_sha(s.get('options',{}))})
  return {'sourceName':e['name'],'name':tr(e['name']),'scripts':scripts,'nativeEffectSha256':record_sha(e)}
 for aid,a in names.items():
  src=native['!actors!'+aid];row={'sourceName':a['sourceName'],'name':a['name'],'type':a['type'],'items':{'collection':'wfrp4e-dotr.actors','actor':aid,'items':{}},'effects':{}}
  for f,b in details.get(aid,{}).get('fields',{}).items():row[f]=b['value']
  for iid in src.get('items',[]):
   item=native['!actors.items!'+aid+'.'+iid];b=dict(reuse[aid]['items'][iid])
   b.update(empty.get(aid,{}).get('items',{}).get(iid,{}));b.update(authored.get(aid,{}).get('items',{}).get(iid,{}));assert 'name' in b and 'description' in b,(aid,iid)
   body=item.get('system',{}).get('description',{}).get('value') or ''
   out={'sourceName':item['name'],'name':b['name'],'type':item['type'],'sourceDescription':body,'description':b['description'],'nativeRecordSha256':record_sha(item),'effects':{},'displayFields':{},'careerFields':{}}
   for eid in item.get('effects',[]):out['effects'][eid]=effect(native['!actors.items.effects!'+aid+'.'+iid+'.'+eid])
   for f in ['range','target','duration','tests','contraction','symptoms']:
    v=item.get('system',{}).get(f,{})
    if not isinstance(v,dict) or not isinstance(v.get('value'),str) or not v['value']:continue
    s=v['value']
    if re.fullmatch(r'[\d\s+dD\-*/.]+',s) or s=='SBx2':continue
    counts['displayFields']+=1;out['displayFields'][f]={'source':s,'translation':fieldLocales.get(f,{}).get(s,tr(s))}
   gm=extra['itemGMDescriptions'].get(aid,{}).get(iid)
   if gm:
    assert gm['sourceName']==item['name']
    out['sourceGmDescription']=gm['sourceGmDescription'];out['gmDescription']=gm['gmDescription']
   if item['type']=='career':
    for f in ['skills','talents','trappings']:
     values=item.get('system',{}).get(f,[]);out['careerFields'][f]={'source':values,'translation':[tr(s) for s in values]};counts['careerFields']+=1
    for f in ['class','careergroup']:
     s=item['system'][f]['value'];out['careerFields'][f+'.value']={'source':s,'translation':tr(s)};counts['careerFields']+=1
   observed=runtimeAliases.get(aid,{}).get('items',{}).get(iid)
   if observed:
    assert observed['sourceName']==item['name'] and observed['type']==item['type']
    out['sourceNames']=observed['sourceNames']
   row['items']['items'][iid]=out;counts['items']+=1
  for eid in src.get('effects',[]):row['effects'][eid]=effect(native['!actors.effects!'+aid+'.'+eid])
  entries[aid]=row
 if unknown:
  print(json.dumps({'missing':dict(unknown)},ensure_ascii=False,indent=2));return None
 out={'collection':'wfrp4e-dotr.actors','sourceVersion':'7.2.0','status':'authoring-not-integrated','counts':dict(counts),'entries':entries}
 (R/'translations/expansions/dotr-actor-bindings.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'actors':len(entries),**counts},ensure_ascii=False));return out
if __name__=='__main__':build()