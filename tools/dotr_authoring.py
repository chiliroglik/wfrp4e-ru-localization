"""Author DOTR translations against an existing text-only inventory; never opens/copies native databases."""
import json,re,hashlib,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INVENTORY=Path('D:/\u0412\u0430\u0445\u0430/translation-stage/text-inventory/wfrp4e-dotr.journals.jsonl')
ROWS=[json.loads(line) for line in INVENTORY.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
JOURNALS={r['id']:r for r in ROWS if r['recordKey'].startswith('!journal!')}
PAGES={r['id']:r for r in ROWS if r['recordKey'].startswith('!journal.pages!')}
OUT=ROOT/'translations/expansions/dotr-journal-bodies.json'
def field(row,name):return next(f['original'] for f in row['fields'] if f['field']==name)
def load():return json.loads(OUT.read_text(encoding='utf8')) if OUT.exists() else {'collection':'wfrp4e-dotr.journals','status':'authoring-not-integrated','sourceInventorySha256':hashlib.sha256(INVENTORY.read_bytes()).hexdigest(),'nativeVersionVerification':'pending; inventory is an existing text-only source','entries':{}}
def save(data):OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def effective_source(row):
 source=field(row,'text.content')
 fixes=ROOT/'translations/expansions/dotr-source-corrections.json'
 if not fixes.exists():return source
 correction=json.loads(fixes.read_text(encoding='utf8')).get('pages',{}).get(row['id'])
 if not correction:return source
 if hashlib.sha256(source.encode()).hexdigest()!=correction['sourceBodySha256']:raise ValueError('approved correction source hash mismatch')
 for change in correction['replacements']:
  if source.count(change['old'])!=1:raise ValueError('approved correction must match exactly once')
  source=source.replace(change['old'],change['new'],1)
 return source

def add_page(jid,pid,name,nodes):
 row=PAGES[pid];assert row['recordKey']==f'!journal.pages!{jid}.{pid}'
 original=field(row,'text.content');source=effective_source(row);parts=re.split('(<[^>]*>)',source)
 expected={i for i,p in enumerate(parts) if i%2==0 and p.strip()}
 assert set(nodes)==expected,(pid,'missing',expected-set(nodes),'extra',set(nodes)-expected)
 for i,ru in nodes.items():
  old=parts[i];leading=re.match(r'\s*',old).group();trailing=re.search(r'\s*$',old).group()
  parts[i]=leading+ru.strip()+trailing
 text=''.join(parts)
 assert re.findall('<[^>]*>',source)==re.findall('<[^>]*>',text),('tags',pid)
 pattern=r'@\w+\[[^\]]*\]|\[\[[^\]]*\]\]'
 assert re.findall(pattern,source)==re.findall(pattern,text),('Foundry commands',pid)
 a=load();entry=a['entries'].setdefault(jid,{'sourceName':field(JOURNALS[jid],'name'),'pages':{}})
 existing=entry['pages'].get(pid)
 value={'sourceName':field(row,'name'),'name':name,'sourceBodySha256':hashlib.sha256(original.encode()).hexdigest(),'text':text}
 if existing:assert existing==value,('approved draft change',pid)
 entry['pages'][pid]=value;save(a)
def numeric_tokens(text):
 text=re.sub('<[^>]*>',' ',text)
 text=re.sub(r'@\w+\[[^\]]*\]|\[\[[^\]]*\]\]',' ',text)
 text=text.replace('–','-').replace('−','-')
 return collections.Counter(re.findall(r'[+\-]?\d+(?:[.,]\d+)?',text))
def validate():
 data=load();errors=[];count=0;images=0
 for jid,j in data['entries'].items():
  assert jid in JOURNALS
  for pid,p in j['pages'].items():
   count+=1;original=field(PAGES[pid],'text.content');source=effective_source(PAGES[pid]);text=p['text']
   if hashlib.sha256(original.encode()).hexdigest()!=p['sourceBodySha256']:errors.append(f'{pid}: source hash mismatch')
   if re.findall('<[^>]*>',source)!=re.findall('<[^>]*>',text):errors.append(f'{pid}: HTML tags changed')
   pat=r'@\w+\[[^\]]*\]|\[\[[^\]]*\]\]'
   if re.findall(pat,source)!=re.findall(pat,text):errors.append(f'{pid}: command changed')
   if numeric_tokens(source)!=numeric_tokens(text):errors.append(f'{pid}: numeric text changed')
   images+=len(re.findall('<img\\b',text))
 return {'module':'wfrp4e-dotr','translatedPages':count,'totalPages':len(PAGES),'remainingPages':len(PAGES)-count,'completeJournals':sum(set(j['pages'])=={p['id'] for p in PAGES.values() if p['recordKey'].startswith('!journal.pages!'+jid+'.')} for jid,j in data['entries'].items()),'preservedImages':images,'errors':errors,'integrated':False,'runtimeTested':False,'nativeVersionVerified':False}
if __name__=='__main__':
 report=validate();print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(bool(report['errors']))