"""Build conservative, ID-bound reuse candidates for DOTR embedded items.
Only nonempty exact source text + type + name, or matching native Core ID.
Unmatched and ambiguous entries remain explicit pending records.
"""
from pathlib import Path
import sys,json,collections
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
from native_pack_reader import read_pack
from validate_dotr_native import sha,record_sha
BASE=Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules')
def description(v):return v.get('system',{}).get('description',{}).get('value') or ''
def build():
 native=read_pack(BASE/'wfrp4e-dotr/packs/actors');core=read_pack(BASE/'wfrp4e-core/packs/items')
 ct=json.loads((R/'module/translations/wfrp4e-core.items.json').read_text(encoding='utf8'))['entries'];index=collections.defaultdict(list)
 for k,v in core.items():
  if not k.startswith('!items!') or v['_id'] not in ct:continue
  row=ct[v['_id']];body=description(v)
  if body and row.get('description'):
   index[(v['type'],v['name'],body)].append({'file':'module/translations/wfrp4e-core.items.json','item':v['_id'],'name':row['name'],'description':row['description']})
 for p in sorted((R/'translations/expansions').glob('*actor-bindings.json')):
  if p.name.startswith('dotr-'):continue
  for aid,row in json.loads(p.read_text(encoding='utf8')).get('entries',{}).items():
   for iid,z in row.get('items',{}).get('items',{}).items():
    if z.get('sourceDescription') and z.get('description'):
     index[(z.get('type'),z['sourceName'],z['sourceDescription'])].append({'file':str(p.relative_to(R)).replace('\\','/'),'actor':aid,'item':iid,'name':z['name'],'description':z['description']})
 output={'collection':'wfrp4e-dotr.actors','sourceVersion':'7.2.0','status':'authoring-not-integrated','entries':{}};pending=[];counts=collections.Counter()
 for key,v in native.items():
  if not key.startswith('!actors.items!'):continue
  aid,iid=key.split('!',2)[2].split('.');body=description(v);c=core.get('!items!'+iid)
  row={'sourceName':v['name'],'type':v['type'],'sourceDescriptionSha256':sha(body),'nativeRecordSha256':record_sha(v)}
  identity=c and c['type']==v['type'] and c['name']==v['name'] and iid in ct
  if identity:
   row['name']=ct[iid]['name'];row['nameReuse']={'file':'module/translations/wfrp4e-core.items.json','item':iid,'guard':'native-item-id-type-source-name'};counts['namesByCoreID']+=1
  candidates=index[(v['type'],v['name'],body)] if body else []
  if candidates:
   # Prefer the canonical Core translation when the original body matches exactly.
   canonical=[z for z in candidates if z['file']=='module/translations/wfrp4e-core.items.json']
   if canonical:candidates=canonical
   elif candidates:
    # Several approved renderings can share one exact English body. Select one
    # existing rendering by documented source priority; never merge their text.
    priority=['archives1-actor-bindings.json','archives2-actor-bindings.json','archives3-actor-bindings.json','eis-actor-bindings.json','wom-actor-bindings.json','helf-actor-bindings.json']
    def rank(z):
     filename=z['file'].rsplit('/',1)[-1]
     return (priority.index(filename) if filename in priority else len(priority),z['file'],z.get('actor',''),z['item'])
    candidates=sorted(candidates,key=rank)
    if len({(z['name'],z['description']) for z in candidates})>1:
     row['approvedVariantCount']=len({(z['name'],z['description']) for z in candidates})
     counts['selectedApprovedVariants']+=1
    candidates=candidates[:1]
   variants={(z['name'],z['description']) for z in candidates}
   if len(variants)==1:
    z=candidates[0];row.setdefault('name',z['name']);row['description']=z['description'];row['reuse']={k:x for k,x in z.items() if k not in ['name','description']};row['reuse']['guard']='exact-nonempty-source-description-type-name';counts['descriptionReuse']+=1
   else:counts['ambiguousReuse']+=1
  if not body:row['description']='';row['descriptionStatus']='empty-original';counts['emptyDescriptions']+=1
  fields=[]
  if 'name' not in row:fields.append('name')
  if 'description' not in row:fields.append('description')
  if fields:pending.append({'actor':aid,'item':iid,'sourceName':v['name'],'type':v['type'],'fields':fields})
  output['entries'].setdefault(aid,{'items':{}})['items'][iid]=row
 output['counts']={**counts,'items':sum(len(x['items']) for x in output['entries'].values()),'pendingItems':len(pending)};output['pending']=pending
 return output
if __name__=='__main__':
 d=build();target=R/'translations/expansions/dotr-actor-item-reuse.json';target.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(d['counts'],ensure_ascii=False))