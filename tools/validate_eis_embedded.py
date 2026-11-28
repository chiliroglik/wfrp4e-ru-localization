"""Validate exact embedded IDs and executable script guards against a private source export."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

def validate(source, bindings):
 errors=[];counts=Counter()
 def check(ok,label):
  if not ok:errors.append(label)
 actors=source['packs']['actors'];check(not bindings.get('pending'),'Unresolved bindings')
 check(set(bindings['entries'])=={a['_id']for a in actors},'Actor IDs differ')
 commands=lambda t:Counter(re.findall(r'@\w+\[[^\]]*\]',t))
 for actor in actors:
  aid=actor['_id'];entry=bindings['entries'][aid];rows=entry['items']['items']
  check(entry['sourceName']==actor['name'],f'{aid}: source name')
  check(entry['items']['actor']==aid,f'{aid}: binding parent')
  check(set(rows)=={i['_id']for i in actor.get('items',[])},f'{aid}: Item IDs differ')
  for item in actor.get('items',[]):
   iid=item['_id'];row=rows[iid];counts['embeddedItems']+=1
   check(set(row)<={'sourceName','name','type','sourceDescription','description','effects','displayFields','careerFields'},f'{aid}/{iid}: forbidden fields')
   check(row['sourceName']==item['name']and row['type']==item['type'],f'{aid}/{iid}: identity')
   original=item.get('system',{}).get('description',{}).get('value','')
   check(row['sourceDescription']==original,f'{aid}/{iid}: source prose changed')
   text=row.get('description','')
   check(commands(original)==commands(text),f'{aid}/{iid}: commands changed')
   check(re.findall(r'\[\[.*?\]\]',original)==re.findall(r'\[\[.*?\]\]',text),f'{aid}/{iid}: rolls changed')
   check(set(row['effects'])=={e['_id']for e in item.get('effects',[])},f'{aid}/{iid}: Effect IDs differ')
   for effect in item.get('effects',[]):
    eid=effect['_id'];b=row['effects'][eid];counts['effects']+=1
    check(set(b)<={'sourceName','name','scripts','sourceDescription','description'},f'{aid}/{iid}/{eid}: forbidden effect fields')
    check(b['sourceName']==effect.get('name',''),f'{aid}/{iid}/{eid}: source effect name')
    scripts=effect.get('system',{}).get('scriptData',[])
    check(len(b['scripts'])==len(scripts),f'{aid}/{iid}/{eid}: scripts differ')
    for n,(script,guard)in enumerate(zip(scripts,b['scripts'])):
     counts['scriptGuards']+=1
     check(guard['index']==n and guard['trigger']==script.get('trigger') and guard['sourceLabel']==script.get('label',''),f'{aid}/{iid}/{eid}/{n}: script identity')
     check(guard['scriptSha256']==hashlib.sha256(script.get('script','').encode()).hexdigest(),f'{aid}/{iid}/{eid}/{n}: script hash')
     if 'script'in guard:check(re.fullmatch(r'\[Script\.[^\]]+\]',guard['script'])and guard['script']==script['script'],f'{aid}/{iid}/{eid}/{n}: executable body emitted')
   for field,b in row.get('displayFields',{}).items():
    check(field in {'range','target','duration','tests'}and b['source']==item['system'].get(field,{}).get('value'),f'{aid}/{iid}: invalid display field')
   for field,b in row.get('careerFields',{}).items():
    check(item['type']=='career'and field in {'skills','talents','trappings','class.value','careergroup.value'},f'{aid}/{iid}: invalid career field')
    if isinstance(b['source'],list):check(len(b['source'])==len(b['translation']),f'{aid}/{iid}: career array length')
 return {'actors':len(actors),**counts,'errors':errors}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);args=p.parse_args()
 source=json.loads(Path(args.source).read_text(encoding='utf8'));bindings=json.loads(Path('translations/expansions/eis-actor-bindings.json').read_text(encoding='utf8'))
 result=validate(source,bindings);print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(bool(result['errors']))
