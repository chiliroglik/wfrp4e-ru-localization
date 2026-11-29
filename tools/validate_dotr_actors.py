from pathlib import Path
import sys,json,collections
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from validate_dotr_native import sha,record_sha,field,prose_errors

def validate(native,bindings,authored):
 errors=[];counts=collections.Counter()
 def check(ok,tag):
  if not ok:errors.append(tag)
 actors={v['_id']:v for k,v in native.items() if k.startswith('!actors!')};check(set(actors)==set(bindings['entries']),'Actor coverage')
 def effect(e,b,tag):
  counts['effects']+=1;check(b['sourceName']==e['name'] and b['nativeEffectSha256']==record_sha(e),tag+': effect source')
  check(set(b)=={'sourceName','name','scripts','nativeEffectSha256'},tag+': unexpected effect fields')
  ss=e.get('system',{}).get('scriptData',[]);check(len(b['scripts'])==len(ss),tag+': script coverage')
  for i,(s,g) in enumerate(zip(ss,b['scripts'])):
   counts['scriptLabels']+=1;check(g['index']==i and g['sourceLabel']==s.get('label','') and g['trigger']==s.get('trigger'),tag+': script identity')
   check(g['scriptSha256']==sha(s.get('script','')) and g['optionsSha256']==record_sha(s.get('options',{})),tag+': script changed')
   if 'trimmedScriptSha256' in g:check(g['trimmedScriptSha256']==sha(s.get('script','').strip()),tag+': trimmed script changed')
   check('script' not in g,tag+': executable script emitted')
 for aid,a in bindings['entries'].items():
  src=actors[aid];counts['actors']+=1;check(a['sourceName']==src['name'] and a['type']==src['type'],aid+': Actor identity');items=a['items'];check(items['actor']==aid and items['collection']=='wfrp4e-dotr.actors',aid+': item parent');check(set(items['items'])==set(src['items']),aid+': Item coverage')
  for f in ['biography','gmnotes']:
   original=field(src,'system.details.'+f+'.value') or ''
   check(bool(original)==bool(a.get(f)),aid+': narrative coverage')
   if original:counts['actorNarratives']+=1;errors.extend(aid+': '+s for s in prose_errors(original,a[f]))
  for iid,b in items['items'].items():
   original=native['!actors.items!'+aid+'.'+iid];tag=aid+'.'+iid;counts['items']+=1
   check(b['nativeRecordSha256']==record_sha(original),tag+': Item source changed');check(b['sourceName']==original['name'] and b['type']==original['type'],tag+': Item identity');check(b['sourceDescription']==(field(original,'system.description.value') or ''),tag+': original description')
   check(set(b['effects'])==set(original.get('effects',[])),tag+': Effect coverage')
   for eid,g in b['effects'].items():effect(native['!actors.items.effects!'+aid+'.'+iid+'.'+eid],g,tag+'.'+eid)
   for f,g in b['displayFields'].items():
    counts['displayFields']+=1;check(f in {'range','target','duration','tests','contraction','symptoms'},tag+': forbidden display field');check(g['source']==field(original,'system.'+f+'.value'),tag+': display source');errors.extend(tag+': '+s for s in prose_errors(g['source'],g['translation']))
   for f,g in b['careerFields'].items():
    counts['careerFields']+=1;check(original['type']=='career' and f in {'skills','talents','trappings','class.value','careergroup.value'},tag+': forbidden career field');check(g['source']==field(original,'system.'+f),tag+': career source')
    if isinstance(g['source'],list):check(len(g['source'])==len(g['translation']),tag+': career list length')
  check(set(a['effects'])==set(src.get('effects',[])),aid+': Actor effects coverage')
  for eid,g in a['effects'].items():effect(native['!actors.effects!'+aid+'.'+eid],g,aid+'.'+eid)
 for aid,a in authored['entries'].items():
  for iid,b in a['items'].items():
   src=native.get('!actors.items!'+aid+'.'+iid);tag=aid+'.'+iid;counts['newlyAuthoredItems']+=1
   check(bool(src),tag+': missing authored Item')
   if not src:continue
   body=field(src,'system.description.value') or '';check(b['sourceDescriptionSha256']==sha(body) and b['nativeRecordSha256']==record_sha(src),tag+': authored source hash');errors.extend(tag+': '+s for s in prose_errors(body,b['description']));check(bindings['entries'][aid]['items']['items'][iid]['description']==b['description'],tag+': authored description changed')
 return {**counts,'errors':errors,'integrated':False,'runtimeTested':False}
if __name__=='__main__':
 from native_pack_reader import read_pack
 native=read_pack(Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules/wfrp4e-dotr/packs/actors'))
 def get(n):return json.loads((ROOT/'translations/expansions'/n).read_text(encoding='utf8'))
 result=validate(native,get('dotr-actor-bindings.json'),get('dotr-actor-item-text.json'));print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(bool(result['errors']))