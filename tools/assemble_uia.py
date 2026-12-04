"""Assemble completed ID-bound Up in Arms translations without opening game databases."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
def load(name):return json.loads((ROOT/'translations/expansions'/name).read_text(encoding='utf8'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def build():
 out=ROOT/'module/translations';prefix='wfrp4e-up-in-arms';labels={'items':'Предметы','actors':'Бестиарий','journals':'Журналы','tables':'Таблицы'}
 for kind in ['items','actors']:
  collection=prefix+'.'+kind;entries={}
  for iid,b in load('uia-'+('item'if kind=='items'else'actor')+'-bindings.json')['entries'].items():
   row={'name':b['name'],'uiaSystem':{'collection':collection,'document':iid,'type':b['type'],'fields':b['fields']},'uiaEffects':{'collection':collection,'document':iid,'effects':b['effects']}}
   if kind=='actors':row.update(uiaItems={'actor':iid,'items':b['items']},uiaTokenName={'actor':iid,**b['prototypeName']})
   entries[iid]=row
  mapping={'uiaSystem':{'path':'system','converter':'ruOverlayUiaSystem'},'uiaEffects':{'path':'effects','converter':'ruOverlayUiaEffects'}}
  if kind=='actors':mapping.update(uiaItems={'path':'items','converter':'ruOverlayUiaActorItems'},uiaTokenName={'path':'prototypeToken.name','converter':'ruOverlayUiaTokenName'})
  write(out/(collection+'.json'),{'label':labels[kind]+' (Во всеоружии)','mapping':mapping,'entries':entries})
 entries={jid:{'name':b['name'],'uiaPages':{'journal':jid,'pages':b['pages']}}for jid,b in load('uia-journal-bindings.json')['entries'].items()}
 write(out/(prefix+'.journals.json'),{'label':'Журналы (Во всеоружии)','mapping':{'uiaPages':{'path':'pages','converter':'ruOverlayUiaJournalPages'}},'entries':entries})
 entries={tid:{'name':b['name'],'uiaResults':{'table':tid,'results':b['results']}}for tid,b in load('uia-rolltables.json')['entries'].items()}
 write(out/(prefix+'.tables.json'),{'label':'Таблицы (Во всеоружии)','mapping':{'uiaResults':{'path':'results','converter':'ruOverlayUiaResults'}},'entries':entries})
 print('Assembled4UpinArms dictionaries')
if __name__=='__main__':build()
