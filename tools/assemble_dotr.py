"""Assemble completed DOTR authoring into Babele dictionaries; never change native packs."""
from pathlib import Path
import sys,json,hashlib,re
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from native_pack_reader import read_pack
from validate_dotr_native import sha
BASE=Path('D:/Ваха/wfrp4e-character-creator-ru/build/foundry-audit-data/Data/modules/wfrp4e-dotr')
def load(n):return json.loads((ROOT/'translations/expansions'/n).read_text(encoding='utf8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
class CaptionText(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag in ['p','h1','h2','h3','h4','br','ul','ol']:self.parts.append('\n\n')
  if tag=='li':self.parts.append('\n• ')
 def handle_endtag(self,tag):
  if tag in ['p','h1','h2','h3','h4']:self.parts.append('\n\n')
 def handle_data(self,data):self.parts.append(data)
def caption_text(html):
 parser=CaptionText();parser.feed(html);return re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+','\n\n',''.join(parser.parts)).strip()
def build():
 out=ROOT/'module/translations';labels={'actors':'Бестиарий','items':'Предметы','journals':'Журналы','tables':'Таблицы','scenes':'Сцены'}
 packs={k:read_pack(BASE/'packs'/k) for k in labels}
 # Journals: retain native image pages, attach approved Russian transcripts as captions.
 titles=load('dotr-journal-titles.json')['entries'];bodies=load('dotr-journal-bodies.json')['entries'];handouts=load('dotr-handout-transcripts.json')['entries'];entries={};textCount=imageCount=0
 for jid,b in titles.items():
  src=packs['journals']['!journal!'+jid];pages={}
  for pid in src['pages']:
   p=packs['journals']['!journal.pages!'+jid+'.'+pid]
   if p['type']=='text':
    t=bodies[jid]['pages'][pid];assert sha(p.get('text',{}).get('content') or '')==t['sourceBodySha256'];pages[pid]={'type':'text','sourceName':p['name'],'name':t['name'],'sourceBodySha256':t['sourceBodySha256'],'text':t['text']};textCount+=1
   else:
    t=handouts[pid];assert t['journalId']==jid and t['sourceImage']==p['src'];image=BASE/Path(t['sourceImage']).relative_to('modules/wfrp4e-dotr');assert hashlib.sha256(image.read_bytes()).hexdigest()==t['sourceImageSha256']
    pages[pid]={'type':'image','sourceName':p['name'],'name':t['name'],'sourceImage':p['src'],'sourceCaption':p.get('image',{}).get('caption') or '','caption':caption_text(t['text'])};imageCount+=1
  entries[jid]={'name':b['name'],'pages':{'journal':jid,'pages':pages}}
 assert textCount==242 and imageCount==18
 write(out/'wfrp4e-dotr.journals.json',{'label':'Журналы (Смерть на Рейке)','mapping':{'pages':{'path':'pages','converter':'ruOverlayDotrJournalPages'}},'entries':entries})
 # Standalone Items, display fields and effects.
 entries={};mapping={'effects':{'path':'effects','converter':'ruOverlayDotrEffects'}}
 for iid,b in load('dotr-item-bindings.json')['entries'].items():
  row={'name':b['name'],'effects':b['effects']}
  for eid,g in row['effects']['effects'].items():
   original=packs['items']['!items.effects!'+iid+'.'+eid]
   for index,script in enumerate(g['scripts']):script['trimmedScriptSha256']=sha(original['system']['scriptData'][index].get('script','').strip())
  for path,g in b['fields'].items():
   key='description' if path=='system.description.value' else 'gmDescription';mapping[key]=path;row[key]=g['value']
  for f,g in {**b['displayFields'],**b['careerFields']}.items():
   path='system.'+f if f.endswith('.value') or f in ['skills','talents','trappings'] else 'system.'+f+'.value';key='dotr_'+f.replace('.','_');mapping[key]={'path':path,'converter':'ruOverlayDotrField'};row[key]={'collection':'wfrp4e-dotr.items','item':iid,'type':b['type'],'field':f,**g}
  entries[iid]=row
 write(out/'wfrp4e-dotr.items.json',{'label':'Предметы (Смерть на Рейке)','mapping':mapping,'entries':entries})
 # Actors and embedded Items.
 actors=load('dotr-actor-bindings.json');tokens=load('dotr-actor-token-names.json')['entries'];extra=load('dotr-actor-extra-fields.json')['entries'];entries={}
 for aid,b in actors['entries'].items():
  row={k:v for k,v in b.items() if k in ['name','biography','gmnotes','items']};row['actorSpecies']=extra[aid]['fields'].get('species');row['actorGender']=extra[aid]['fields'].get('gender');row['tokenName']=tokens.get(aid);row['effects']={'collection':'wfrp4e-dotr.actors','actor':aid,'effects':b['effects']};entries[aid]=row
 write(out/'wfrp4e-dotr.actors.json',{'label':'Бестиарий (Смерть на Рейке)','mapping':{'actorSpecies':{'path':'system.details.species.value','converter':'ruOverlayDotrActorDetail'},'actorGender':{'path':'system.details.gender.value','converter':'ruOverlayDotrActorDetail'},'tokenName':{'path':'prototypeToken.name','converter':'ruOverlayDotrTokenName'},'biography':'system.details.biography.value','gmnotes':'system.details.gmnotes.value','items':{'path':'items','converter':'ruOverlayDotrActorItems'},'effects':{'path':'effects','converter':'ruOverlayDotrEffects'}},'entries':entries})
 tables={tid:{'name':b['name'],'results':{rid:{'name':g['name'],'description':g['description']} for rid,g in b['results'].items()}} for tid,b in load('dotr-table-bindings.json')['entries'].items()}
 write(out/'wfrp4e-dotr.tables.json',{'label':'Таблицы (Смерть на Рейке)','mapping':{'results':{'path':'results','converter':'convertTableResults'}},'entries':tables})
 deltas=load('dotr-scene-delta-bindings.json')['entries'];scenes={}
 for sid,b in load('dotr-scene-bindings.json')['entries'].items():
  row={'name':b['name']}
  for f in ['tokens','notes','drawings','levels']:
   row[f]={'scene':sid,'field':f,'children':b['children'].get(f,{})}
   if f=='tokens':row[f]['deltas']=deltas.get(sid,{}).get('tokens',{})
  scenes[sid]=row
 write(out/'wfrp4e-dotr.scenes.json',{'label':'Сцены (Смерть на Рейке)','mapping':{f:{'path':f,'converter':'ruOverlayDotrSceneChildren'} for f in ['tokens','notes','drawings','levels']},'entries':scenes})
 # Reuse existing ID-bound, provenance-guarded folder renderer.
 path=ROOT/'module/data/eis-folders.json';data=json.loads(path.read_text(encoding='utf8'))
 kinds={'actors':'Actor','items':'Item','journals':'JournalEntry','tables':'RollTable','scenes':'Scene'};prefixes={'actors':'!actors!','items':'!items!','journals':'!journal!','tables':'!tables!','scenes':'!scenes!'}
 for collection,folders in load('dotr-folders.json')['collections'].items():
  pack=collection.rsplit('.',1)[-1];data['collections'][collection]={'documentName':kinds[pack],'folders':{fid:{'sourceName':g['sourceName'],'name':g['name'],'parent':g['parent'],'sourceNames':[]} for fid,g in folders.items()},'documents':{v['_id']:{'folder':v.get('folder')} for k,v in packs[pack].items() if k.startswith(prefixes[pack])}}
 write(path,data)
 css='\n'.join('[data-page-id="'+pid+'"] figcaption { white-space: pre-line; text-align: left; line-height: 1.5; }' for pid in handouts)+'\n';(ROOT/'module/dotr-handouts.css').write_text(css,encoding='utf8')
 # Existing priority and cache hooks must recognize the five new collections.
 collections=','.join(repr('wfrp4e-dotr.'+k) for k in labels)+','
 for file,needle in [('main.mjs','const COLLECTIONS = ['),('native-core-display-cache.mjs','const collections=new Set([')]:
  p=ROOT/'module'/file;s=p.read_text(encoding='utf8')
  if "'wfrp4e-dotr.actors'" not in s:s=s.replace(needle,needle+collections,1)
  if file=='main.mjs' and "import './dotr-display-main.mjs';" not in s:s+="\nimport './dotr-display-main.mjs';\n"
  p.write_text(s,encoding='utf8')
 p=ROOT/'module/module.json';manifest=json.loads(p.read_text(encoding='utf8'));manifest['version']='0.3.0-dev.48';manifest['download']=manifest['url']+'/releases/download/v'+manifest['version']+'/wfrp4e-ru-overlay-'+manifest['version']+'.zip';manifest['description']=manifest['description'].replace('и Enemy in Shadows.','Enemy in Shadows и Death on the Reik.');manifest.setdefault('styles',[])
 if 'dotr-handouts.css' not in manifest['styles']:manifest['styles'].append('dotr-handouts.css')
 write(p,manifest)
 print(json.dumps({'journals':len(titles),'textPages':textCount,'imageCaptions':imageCount,'actors':len(entries),'tables':len(tables),'scenes':len(scenes),'version':manifest['version'],'runtimeTested':False}))
if __name__=='__main__':build()