"""Assemble Dwarf authoring by native IDs; output stays a candidate until reviewed."""
import argparse,hashlib,json,re,html,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def heading_ids(source,target):
 # Foundry V14 buildTOC prefers heading.id to a slug derived from its translated text.
 pattern=r'(<h[1-6]\b[^>]*>)(.*?)(</h[1-6]>)'
 original=list(re.finditer(pattern,source,re.S|re.I));translated=list(re.finditer(pattern,target,re.S|re.I));assert len(original)==len(translated)
 replacements=[]
 for a,b in zip(original,translated):
  if re.search(r'\bid\s*=',a[1],re.I):continue
  title=re.sub(r'@\w+\[[^]]*\]\{([^}]*)\}',lambda m:m[1],a[2]);title=html.unescape(re.sub('<[^>]*>','',title)).replace('’',chr(39)).replace('‘',chr(39)).replace('…','...').replace('&','and')
  slug=''.join(c for c in unicodedata.normalize('NFKD',title) if not unicodedata.combining(c)).strip().lower();slug=re.sub(r'[\s-]+','-',slug).replace('"','').replace("'",'')[:64]
  replacements.append((b.start(1),b.end(1),b[1][:-1]+' id="'+html.escape(slug,quote=True)+'">'))
 for start,end,value in reversed(replacements):target=target[:start]+value+target[end:]
 return target

def repair_links(value):
 if isinstance(value,str):
  base='Compendium.wfrp4e-dwarfs.journals.JournalEntry.UkIU8sCEdw5FxjQv.JournalEntryPage.'
  for anchor,pid in {'keep-watch':'gaDSo4gERjuVRLof','make-camp':'ZhRdFuTiMVp6e7XB','recuperate':'UfM1Zjmn4NTmYype'}.items():value=value.replace(base+'SGKS71f2hhCeZdEP#'+anchor,base+pid)
  return value.replace('JournalEntryPage.fJoZHg4UQa1NNdoo#wae-mourner','JournalEntryPage.fJoZHg4UQa1NNdoo#war-mourner')
 if isinstance(value,list):return [repair_links(x) for x in value]
 if isinstance(value,dict):return {k:repair_links(v) if k not in ['sourceName','sourceSha256','scriptSha256','trimmedScriptSha256','sourceLabel'] else v for k,v in value.items()}
 return value

def main():
 p=argparse.ArgumentParser();p.add_argument('--native-cache',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 n=read(a.native_cache);assert n['manifest']['id']=='wfrp4e-dwarfs' and n['manifest']['version']=='7.2.0'
 base=ROOT/'translations/expansions';names=read(base/'dwarfs-name-bindings.json')['entries'];fields=read(base/'dwarfs-system-fields.json')['entries'];journals=read(base/'dwarfs-journal-manual.json')['entries'];tables=read(base/'dwarfs-table-text.json')['entries'];effects=read(base/'dwarfs-effects.json')['effects'];counts={}
 def get(o,path):
  for part in path.split('.'):o=o[int(part)] if isinstance(o,list) else o[part]
  return o
 labels={'actors':'Бестиарий','items':'Предметы','journals':'Журналы','tables':'Таблицы'}
 for kind,label in labels.items():
  pack=n['packs'][kind];collection='wfrp4e-dwarfs.'+kind;prefix={'actors':'!actors!','items':'!items!','journals':'!journal!','tables':'!tables!'}[kind];roots={v['_id']:v for k,v in pack.items() if k.startswith(prefix)};rows={};entries={};mapping={}
  def row(key):
   if key in rows:return rows[key]
   v=pack[key];out={'type':v.get('type'),'sourceName':v.get('name'),'name':v.get('name'),'fields':[],'system':[],'children':{}}
   rows[key]=out;return out
  for key in pack:
   if key.startswith('!folders!'):continue
   row(key)
  def key_for(f):
   if f['parent']:
    pref='!actors.items!' if kind=='actors' else '!journal.pages!' if f['kind'] in ['pageName','pageCaption'] else '!journal.categories!'
    if f['kind'] in ['effectName','scriptLabel']:pref='!actors.items.effects!' if kind=='actors' else '!items.effects!'
    return pref+f['parent']+'.'+f['document']
   return prefix+f['document']
  for f in names:
   if f['collection']!=collection or f['kind']=='folder':continue
   if f['kind']=='scriptLabel':continue
   key=key_for(f)
   if key not in pack:raise ValueError(('name binding',key,f))
   v=pack[key];out=row(key);path=f['path'];src=get(v,path);assert src==f['sourceName']
   if path=='name':out['name']=f['name']
   else:out['fields'].append({'path':path,'sourceSha256':digest(src),'translation':f['name']})
  for f in fields:
   if f['collection']!=collection:continue
   key='!actors.items!'+f['parent']+'.'+f['document'] if f['parent'] else prefix+f['document'];v=pack[key];src=get(v['system'],f['path']);assert digest(src)==f['sourceSha256']
   row(key)['system'].append({k:f[k] for k in ['path','sourceSha256','translation']})
  if kind=='journals':
   for pid,f in journals.items():row('!journal.pages!'+f['journalId']+'.'+pid)['fields'].append({'path':'text.content','sourceSha256':f['sourceBodySha256'],'translation':heading_ids(pack['!journal.pages!'+f['journalId']+'.'+pid]['text']['content'],f['text'])})
  if kind=='tables':
   for ident,f in tables.items():
    key=('!tables!' if f['kind']=='table' else '!tables.results!')+ident
    for path,b in f['fields'].items():
     if path=='name':row(key)['name']=b['translation']
     else:row(key)['fields'].append({'path':path,**b})
  if kind in ['items','actors']:
   for ident,b in effects.items():
    if b['collection']!=collection:continue
    key=('!actors.items.effects!' if kind=='actors' else '!items.effects!')+ident
    out=row(key);out['name']=b['name'];out['scripts']=b['scripts']
    if 'description' in b:out['fields'].append({'path':'description',**b['description']})
  # Attach children by their exact native parent identities.
  for key,out in rows.items():
   ident=key.split('!')[-1];ids=ident.split('.')
   if len(ids)==1:continue
   childfield='effects' if 'effects!' in key else 'items' if 'items!' in key else 'pages' if 'pages!' in key else 'categories' if 'categories!' in key else 'results' if 'results!' in key else None
   assert childfield,key
   parentkey=('!actors.items!'+'.'.join(ids[:-1]) if len(ids)==3 else prefix+ids[0]);row(parentkey)['children'].setdefault(childfield,{})[ids[-1]]=out
  for iid,src in roots.items():
   out=row(prefix+iid);entry={'sourceName':src['name'],'name':out['name']}
   def bind(field,**kw):return {'collection':collection,'documentId':iid,'type':src.get('type'),'field':field,**kw}
   if out['system']:entry['system']=bind('system',fields=out['system']);mapping['system']={'path':'system','converter':'ruOverlayDwarfsSystem'}
   for field,children in out['children'].items():entry[field]=bind(field,children=children);mapping[field]={'path':field,'converter':'ruOverlayDwarfsChildren'}
   for f in out['fields']:
    alias=f['path'].replace('.','_');entry[alias]=bind(f['path'],binding=f);mapping[alias]={'path':f['path'],'converter':'ruOverlayDwarfsField'}
   entries[iid]=entry
  target=a.output/('wfrp4e-dwarfs.'+kind+'.json');target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(repair_links({'label':label+' (Гномы)','mapping':mapping,'entries':entries}),ensure_ascii=False,indent=2)+'\n',encoding='utf-8');counts[kind]={'documents':len(entries),'boundChildren':len(rows)-len(roots),'systemFields':sum(len(v['system']) for v in rows.values())}
 print(json.dumps(counts,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
