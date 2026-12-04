"""Validate complete Up in Arms localization; native sources are optional, read-only inputs."""
from pathlib import Path
import argparse,collections,hashlib,html,json,re,sys
ROOT=Path(__file__).resolve().parents[1]
from validate_dotr_native import prose_errors,sha,record_sha

def load(path):return json.loads(path.read_text(encoding='utf8'))
def validate(inventory=None,modules=None):
 author=ROOT/'translations/expansions';module=ROOT/'module/translations';issues=[]
 I=load(author/'uia-item-bindings.json')['entries'];A=load(author/'uia-actor-bindings.json')['entries'];J=load(author/'uia-journal-bindings.json')['entries'];T=load(author/'uia-rolltables.json')['entries'];E=load(author/'uia-effects.json')['entries'];F=load(author/'uia-folders.json')['collections']
 counts={'items':len(I),'actors':len(A),'embeddedItems':sum(len(x['items'])for x in A.values()),'journals':len(J),'pages':sum(len(x['pages'])for x in J.values()),'tables':len(T),'results':sum(len(x['results'])for x in T.values()),'effects':len(E),'folders':sum(len(x['folders'])for x in F.values())}
 assert counts=={'items':209,'actors':9,'embeddedItems':372,'journals':12,'pages':65,'tables':14,'results':219,'effects':99,'folders':11},counts
 for kind,source in [('items',I),('actors',A),('journals',J),('tables',T)]:assert set(load(module/('wfrp4e-up-in-arms.'+kind+'.json'))['entries'])==set(source)
 for b in list(I.values())+[v for a in A.values()for v in a['items'].values()]:
  assert re.search('[А-Яа-яЁё]',b['name']),b['name']
  for path,g in b['fields'].items():
   t=g['translation']
   text=t if isinstance(t,str)else ', '.join(x if isinstance(x,str)else x.get('name','')for x in t)
   text=html.unescape(re.sub(r'@\w+\[[^]]*\]|\[\[[^]]*\]\]|<[^>]*>',' ',text))
   assert not re.search('[A-Za-z]{3}',text),(b['name'],path,'untranslated prose')
 for e in E.values():
  assert re.search('[А-Яа-яЁё]',e['name'])
  for s in e['scripts']:assert len(s['scriptSha256'])==64 and (not s['label']or s['label'].startswith('@')or re.search('[А-Яа-яЁё]',s['label']))
 for a in A.values():
  for x in a['items'].values():assert re.search('[А-Яа-яЁё]',x['name'])
 navigation=load(author/'uia-navigation.json')['targetMigrations']
 for old,new in navigation.items():
  parts=old.split('#')[0].split('.')
  if parts[0]=='RollTable':assert parts[1]in T and new=='Compendium.wfrp4e-up-in-arms.tables.'+parts[1]
  else:
   assert parts[0]=='JournalEntry'and parts[1]in J
   if len(parts)>2:assert parts[2]=='JournalEntryPage'and parts[3]in J[parts[1]]['pages']
   assert new=='Compendium.wfrp4e-up-in-arms.journals.'+'.'.join(parts[1:])+('#'+old.split('#')[1]if'#'in old else'')
 nativeTested=False
 if inventory:
  N=load(inventory)['packs'];nativeTested=True
  for iid,b in I.items():
   src=N['items']['!items!'+iid];assert b['nativeRecordSha256']==record_sha(src)
   err=prose_errors(src['system']['description']['value']or'',b['fields']['description.value']['translation'])
   if err:issues.append((iid,'item description',err))
  reuse=load(author/'uia-actor-item-text.json')['entries'];reused=0
  for aid,a in reuse.items():
   for iid,b in a['items'].items():
    src=N['actors']['!actors.items!'+aid+'.'+iid];assert b['nativeRecordSha256']==record_sha(src)
    assert b['sourceDescription']==(src['system']['description']['value']or'')
    if b.get('reuse'):
     ref=b['reuse']
     if ref['file']=='up-in-arms-own-item':provenance={'description':I[ref['item']]['fields']['description.value']['translation']}
     else:
      pool=load(ROOT/ref['file'])['entries']
      if ref.get('actor'):
       pool=pool[ref['actor']]['items'];pool=pool.get('items',pool)
      provenance=pool[ref['item']]
     # Existing approved dictionaries retain their own HTML/text conventions.
     expected=provenance.get('description')
     for fix in b.get('displayLabelCorrections',[]):
      assert fix['source']in expected and fix['source']in [']{Lore}',']{Trade}']
      expected=expected.replace(fix['source'],fix['translation'])
     assert expected==b['description'],(aid,iid,'reuse changed');reused+=1
    else:
     err=prose_errors(b['sourceDescription'],b['description'])
     if err:issues.append((aid,iid,err))
  for key,e in E.items():
   src=N['actors'if key.startswith('!actors')else'items'][key];assert record_sha(src)==e['nativeRecordSha256']
   for s in e['scripts']:assert sha(src['system']['scriptData'][s['index']].get('script',''))==s['scriptSha256']
  pat=r'@\w+\[[^]]*\]|\[\[[^]]*\]\]'
  for jid,j in J.items():
   native=N['journals']['!journal!'+jid];assert set(native['pages'])==set(j['pages'])
   for pid,b in j['pages'].items():
    src=N['journals']['!journal.pages!'+jid+'.'+pid]['text']['content'];assert sha(src)==b['sourceBodySha256']
    canonical=lambda text:re.sub(r'(@(?:UUID|Embed)\[)([^]\s]+)',lambda m:m[1]+navigation.get(m[2],m[2]),text)
    assert collections.Counter(re.findall(pat,canonical(src)))==collections.Counter(re.findall(pat,b['text'])),(pid,'command targets changed')
  for tid,t in T.items():
   native=N['tables']['!tables!'+tid];assert set(native['results'])==set(t['results'])
   for rid,b in t['results'].items():
    src=N['tables']['!tables.results!'+tid+'.'+rid];assert src['range']==b['sourceRange']and src.get('documentUuid')==b['sourceDocumentUuid']
    err=prose_errors(src.get('description',''),b['description'])
    if err:issues.append((tid,rid,err))
 assert not issues,issues
 references=collections.Counter()
 for file in module.glob('wfrp4e-up-in-arms.*.json'):
  references.update(re.findall(r'Compendium\.[A-Za-z0-9_.-]+(?:#[A-Za-z0-9_-]+)?',file.read_text(encoding='utf8')))
 missing=[];optional=[]
 if modules:
  from native_pack_reader import read_pack
  packs={}
  for uuid in references:
   parts=uuid.split('#')[0].split('.');collection='.'.join(parts[1:3]);directory=modules/parts[1]/'packs'/parts[2]
   if not directory.exists():optional.append(uuid);continue
   if collection not in packs:packs[collection]=read_pack(directory)
   rows=packs[collection];ids=[x for x in parts[3:]if x not in ['Actor','Item','JournalEntry','JournalEntryPage','RollTable']]
   if not ids or not any(d.get('_id')==ids[0]for d in rows.values()):missing.append(uuid);continue
   if len(ids)>1 and not any(d.get('_id')==ids[-1]and k.endswith('!'+ids[0]+'.'+ids[-1])for k,d in rows.items()):missing.append(uuid)
  assert not missing,missing
 return {**counts,'nativeSourcesVerified':nativeTested,'uniqueCompendiumReferences':len(references),'referencesVerifiedAgainstInstalledPacks':bool(modules),'optionalAbsentSourceModules':sorted({x.split('.')[1]for x in optional}),'optionalReferences':optional,'errors':issues,'foundryRuntimeTested':False}
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--inventory',type=Path);parser.add_argument('--modules',type=Path);parser.add_argument('--report',type=Path);args=parser.parse_args();result=validate(args.inventory,args.modules);text=json.dumps(result,ensure_ascii=False,indent=2)
 if args.report:args.report.write_text(text+'\n',encoding='utf8')
 print(text)
