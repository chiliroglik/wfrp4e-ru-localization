"""Validate DOTR authoring blocks against native IDs without writing or copying databases."""
from pathlib import Path
import json,re,hashlib,html,collections,argparse
ROOT=Path(__file__).resolve().parents[1]
CMD=r'@\w+\[[^\]]*\]|\[\[[^\]]*\]\]'
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def record_sha(x):return sha(json.dumps(x,sort_keys=True))
def numbers(s):
 s=html.unescape(re.sub('<[^>]*>',' ',s));s=re.sub(CMD,' ',s).replace('–','-').replace('−','-')
 return collections.Counter(re.findall(r'[+\-]?\d+(?:[.,]\d+)?',s))
def prose_errors(source,text):
 errors=[]
 if re.findall(CMD,source)!=re.findall(CMD,text):errors.append('commands changed')
 if re.findall('<[^>]*>',source)!=re.findall('<[^>]*>',text):errors.append('HTML changed')
 if numbers(source)!=numbers(text):errors.append('numbers changed')
 return errors
def field(row,path):
 for k in path.split('.'):
  if not isinstance(row,dict):return None
  row=row.get(k)
 return row
def validate(packs,drafts):
 errors=[];counts=collections.Counter()
 def check(ok,tag):
  if not ok:errors.append(tag)
 items={v['_id']:v for k,v in packs['items'].items() if k.startswith('!items!')}
 doc=drafts['items'];check(doc['collection']=='wfrp4e-dotr.items','Item collection')
 check(set(doc['entries'])==set(items),'Item IDs differ')
 for iid,row in doc['entries'].items():
  if iid not in items:continue
  src=items[iid];counts['items']+=1
  check(src['name']==row['sourceName'] and src['type']==row['type'],iid+': identity')
  check(set(row)=={'sourceName','name','type','fields','effects','displayFields','careerFields'},iid+': forbidden fields')
  expected={'system.'+k+'.value' for k in ['description','gmdescription'] if field(src,'system.'+k+'.value')}
  check(set(row['fields'])==expected,iid+': description coverage')
  for path,f in row['fields'].items():
   original=field(src,path) or '';counts['descriptionFields']+=1
   check(sha(original)==f['sourceSha256'],iid+': source text hash')
   errors.extend(iid+': '+e for e in prose_errors(original,f['value']))
  effects=row['effects'];check(effects['collection']=='wfrp4e-dotr.items' and effects['item']==iid,iid+': effect parent')
  check(set(effects['effects'])==set(src.get('effects',[])),iid+': effect IDs')
  for eid,b in effects['effects'].items():
   e=packs['items'].get('!items.effects!'+iid+'.'+eid)
   if not e:errors.append(iid+'/'+eid+': missing effect');continue
   counts['effects']+=1;check(e['name']==b['sourceName'],iid+'/'+eid+': effect name')
   check(record_sha(e)==b['nativeEffectSha256'],iid+'/'+eid+': effect source hash')
   ss=e.get('system',{}).get('scriptData',[]);check(len(ss)==len(b['scripts']),iid+'/'+eid+': script coverage')
   for n,(script,guard) in enumerate(zip(ss,b['scripts'])):
    counts['scriptLabels']+=1;tag=iid+'/'+eid+'/'+str(n)
    check(guard['index']==n and guard['sourceLabel']==script.get('label','') and guard['trigger']==script.get('trigger'),tag+': script identity')
    check(guard['scriptSha256']==sha(script.get('script','')),tag+': executable script changed')
    check(guard['optionsSha256']==record_sha(script.get('options',{})),tag+': script options changed')
    check('script' not in guard,tag+': executable script emitted')
  for key,b in row['displayFields'].items():
   counts['displayFields']+=1;check(key in {'range','target','duration','tests','contraction','symptoms','incubation'},iid+': forbidden display field')
   check(field(src,'system.'+key+'.value')==b['source'],iid+': display source')
   errors.extend(iid+': '+e for e in prose_errors(b['source'],b['translation']))
  for key,b in row['careerFields'].items():
   counts['careerFields']+=1;check(src['type']=='career' and key in {'skills','talents','trappings','class.value','careergroup.value'},iid+': forbidden career field')
   check(field(src,'system.'+key)==b['source'],iid+': career source')
   if isinstance(b['source'],list):check(len(b['source'])==len(b['translation']),iid+': career list length')
 tables={v['_id']:v for k,v in packs['tables'].items() if k.startswith('!tables!')}
 check(set(drafts['tables']['entries'])==set(tables),'Table IDs differ')
 for tid,row in drafts['tables']['entries'].items():
  if tid not in tables:continue
  table=tables[tid];counts['tables']+=1;check(row['sourceName']==table['name'],tid+': table name')
  check(set(row['results'])==set(table['results']),tid+': result IDs')
  for rid,b in row['results'].items():
   result=packs['tables']['!tables.results!'+tid+'.'+rid];counts['results']+=1;source=result.get('description') or ''
   check(b['sourceSha256']==sha(source),rid+': result text hash')
   check(b['range']==result['range'],rid+': range changed')
   check(b['documentUuid']==result.get('documentUuid'),rid+': result target changed')
   check(b['sourceName']==result.get('name',''),rid+': result name')
   errors.extend(rid+': '+e for e in prose_errors(source,b['description']))
 scenes={v['_id']:v for k,v in packs['scenes'].items() if k.startswith('!scenes!')}
 check(set(drafts['scenes']['entries'])==set(scenes),'Scene IDs differ')
 for sid,row in drafts['scenes']['entries'].items():
  if sid not in scenes:continue
  counts['scenes']+=1;check(row['sourceName']==scenes[sid]['name'],sid+': scene name')
  check(set(row)=={'sourceName','name','children'},sid+': geometry emitted')
  for kind,children in row['children'].items():
   check(kind in {'tokens','levels','drawings','notes'},sid+': forbidden scene children')
   key='name' if kind in {'tokens','levels'} else 'text'
   for cid,b in children.items():
    src=packs['scenes'].get('!scenes.'+kind+'!'+sid+'.'+cid);counts['sceneChildLabels']+=1
    check(bool(src),sid+'/'+cid+': unknown scene child')
    if src:
     check(set(b)=={'field','source','translation','nativeRecordSha256'} and b['field']==key,sid+'/'+cid+': geometry emitted')
     check(b['source']==src.get(key),sid+'/'+cid+': scene label source')
     check(b['nativeRecordSha256']==record_sha(src),sid+'/'+cid+': scene child source hash')
 for collection,folders in drafts['folders']['collections'].items():
  pack=collection.rsplit('.',1)[1];native={v['_id']:v for k,v in packs[pack].items() if k.startswith('!folders!')}
  check(set(folders)==set(native),collection+': folder coverage')
  for fid,b in folders.items():
   src=native[fid];counts['folders']+=1
   check(b['sourceName']==src['name'] and b['parent']==src.get('folder') and b['type']==src['type'],fid+': folder identity')
 actors={v['_id']:v for k,v in packs['actors'].items() if k.startswith('!actors!')}
 names=drafts['actorNames'];details=drafts['actorDetails']
 check(names['collection']=='wfrp4e-dotr.actors' and details['collection']=='wfrp4e-dotr.actors','Actor collection')
 check(set(names['entries'])==set(actors),'Actor name coverage')
 for aid,b in names['entries'].items():
  src=actors.get(aid)
  check(bool(src),aid+': missing Actor')
  if src:
   counts['actorNames']+=1
   check(b['sourceName']==src['name'] and b['type']==src['type'],aid+': Actor identity')
   check(set(b)=={'sourceName','name','type'} and bool(b['name'].strip()),aid+': forbidden Actor fields')
 expected={(aid,k) for aid,src in actors.items() for k in ['biography','gmnotes'] if field(src,'system.details.'+k+'.value')}
 completed=set()
 for aid,b in details['entries'].items():
  src=actors.get(aid)
  check(bool(src),aid+': missing narrative Actor')
  if not src:continue
  check(b['sourceName']==src['name'],aid+': narrative identity')
  check(set(b)=={'sourceName','fields'},aid+': forbidden narrative fields')
  for key,f in b['fields'].items():
   completed.add((aid,key));counts['actorNarratives']+=1
   check(key in {'biography','gmnotes'},aid+': forbidden narrative path')
   original=field(src,'system.details.'+key+'.value') or ''
   check(bool(original) and sha(original)==f['sourceSha256'],aid+': narrative source hash')
   check(set(f)=={'sourceSha256','value'},aid+': forbidden narrative payload')
   errors.extend(aid+': '+e for e in prose_errors(original,f['value']))
 check(completed<=expected,'Unknown Actor narrative')
 counts['actorNarrativesRemaining']=len(expected-completed)
 return {**counts,'errors':errors,'integrated':False,'runtimeTested':False}
def load_drafts():
 names={'items':'dotr-item-bindings.json','tables':'dotr-table-bindings.json','scenes':'dotr-scene-bindings.json','folders':'dotr-folders.json','actorNames':'dotr-actor-names.json','actorDetails':'dotr-actor-details.json'}
 return {k:json.loads((ROOT/'translations/expansions'/v).read_text(encoding='utf8')) for k,v in names.items()}
if __name__=='__main__':
 from native_pack_reader import read_pack
 p=argparse.ArgumentParser();p.add_argument('--module',required=True);args=p.parse_args()
 packs={k:read_pack(Path(args.module)/'packs'/k) for k in ['items','tables','scenes','actors','journals']}
 report=validate(packs,load_drafts());print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(bool(report['errors']))