"""Check DOTR embedded-item translation reuse against exact native records and approved sources."""
from pathlib import Path
import sys,json,collections
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from validate_dotr_native import record_sha,sha,prose_errors

def validate(native,core,draft,names):
 errors=[];counts=collections.Counter();cache={}
 def check(ok,label):
  if not ok:errors.append(label)
 def load(ref):
  path=ref['file'];p=(ROOT/path).resolve()
  if not p.is_relative_to(ROOT.resolve()):raise ValueError('Translation source outside repository')
  if path not in cache:cache[path]=json.loads(p.read_text(encoding='utf8'))
  data=cache[path]['entries']
  return data[ref['actor']]['items']['items'][ref['item']] if 'actor' in ref else data[ref['item']]
 actual={key.split('!',2)[2]:v for key,v in native.items() if key.startswith('!actors.items!')}
 expected={aid+'.'+iid for aid,b in draft['entries'].items() for iid in b['items']};check(expected==set(actual),'Embedded item coverage')
 for aid,b in draft['entries'].items():
  for iid,row in b['items'].items():
   tag=aid+'.'+iid;src=actual.get(tag)
   if not src:errors.append(tag+': absent native Item');continue
   counts['items']+=1;body=src.get('system',{}).get('description',{}).get('value') or ''
   check(row['nativeRecordSha256']==record_sha(src),tag+': native Item changed')
   check(row['sourceName']==src['name'] and row['type']==src['type'],tag+': Item identity')
   check(row['sourceDescriptionSha256']==sha(body),tag+': source body hash')
   if 'nameReuse' in row:
    ref=row['nameReuse'];c=core.get('!items!'+iid);approved=load(ref)
    check(bool(c) and c['name']==src['name'] and c['type']==src['type'] and ref['item']==iid,tag+': Core ID mismatch')
    check(row['name']==approved['name'],tag+': approved Core name changed')
   if 'reuse' in row:
    ref=row['reuse'];approved=load(ref)
    if 'actor' in ref:
     check(approved['sourceName']==src['name'] and approved['type']==src['type'] and approved.get('sourceDescription')==body and bool(body),tag+': reuse source mismatch')
    else:
     c=core.get('!items!'+ref['item']);check(bool(c) and c['type']==src['type'] and c['name']==src['name'] and (c.get('system',{}).get('description',{}).get('value') or '')==body and bool(body),tag+': Core body reuse mismatch')
    check(row['description']==approved['description'],tag+': approved description changed')
    if 'nameReuse' not in row:check(row.get('name')==approved['name'],tag+': reused name changed')
    counts['reusedDescriptions']+=1
   if row.get('descriptionStatus')=='empty-original':check(body=='' and row.get('description')=='',tag+': original description not empty')
 for aid,b in names['entries'].items():
  for iid,row in b['items'].items():
   tag=aid+'.'+iid;src=actual.get(tag);counts['authoredNames']+=1
   if not src:errors.append(tag+': missing name source');continue
   check(record_sha(src)==row['nativeRecordSha256'] and src['name']==row['sourceName'] and src['type']==row['type'],tag+': authored name identity')
   body=src.get('system',{}).get('description',{}).get('value') or ''
   check(body=='' and sha(body)==row['sourceDescriptionSha256'],tag+': authored empty-body guard')
   errors.extend(tag+': '+e for e in prose_errors(src['name'],row['name']))
 return {**counts,'errors':errors,'integrated':False,'runtimeTested':False}
if __name__=='__main__':
 from native_pack_reader import read_pack
 base=Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules')
 native=read_pack(base/'wfrp4e-dotr/packs/actors');core=read_pack(base/'wfrp4e-core/packs/items')
 def get(name):return json.loads((ROOT/'translations/expansions'/name).read_text(encoding='utf8'))
 r=validate(native,core,get('dotr-actor-item-reuse.json'),get('dotr-actor-item-names.json'));print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(bool(r['errors']))