"""Assemble the owner-approved Tribes ZIP against an explicit read-only source inventory."""
from pathlib import Path
import argparse,json,hashlib,zipfile,copy
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def write(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def get(o,path):
 for k in path.split('.'):
  if not isinstance(o,dict):return None
  o=o.get(k)
 return o
def assemble(source,input_zip):
 native=json.loads(source.read_text(encoding='utf8'));assert native['manifest']['id']=='wfrp4e-tribes' and native['manifest']['version']=='7.2.0'
 audit={'sourceVersion':'7.2.0','inputSha256':sha(input_zip.read_bytes()),'members':{},'counts':{},'bindings':{},'warnings':[]}
 labels={'actors':'Бестиарий','items':'Предметы','journals':'Журналы','tables':'Таблицы','scenes':'Сцены'}
 prefixes={'actors':'!actors!','items':'!items!','journals':'!journal!','tables':'!tables!','scenes':'!scenes!'}
 folderdata=json.loads((ROOT/'module/data/eis-folders.json').read_text(encoding='utf8'))
 with zipfile.ZipFile(input_zip) as z:
  assert z.testzip() is None
  for kind in labels:
   member='ru-wfrp4e/compendium/wfrp4e-tribes.'+kind+'.json';raw=z.read(member);d=json.loads(raw);collection='wfrp4e-tribes.'+kind;records=native['packs'][kind];roots={v['_id']:v for k,v in records.items() if k.startswith(prefixes[kind])};entries={};mapping={};counts={'documents':0,'pages':0,'items':0,'effects':0,'results':0};bindings={}
   (ROOT/'translations/imports/tribes').mkdir(parents=True,exist_ok=True);(ROOT/'translations/imports/tribes'/Path(member).name).write_bytes(raw)
   audit['members'][member]=sha(raw)
   def row(src,t,tag):
    fields={};children={};allowed={'name':'name','description':'system.description.value','gmDescription':'system.gmdescription.value'}
    for k,v in t.items():
     if k=='effects':
      children[k]={}
      for eid,et in v.items():
       effect=records[tag.replace('!actors.items!','!actors.items.effects!').replace('!items!','!items.effects!')+'.'+eid]
       assert set(et)<= {'name'},(tag,eid,set(et));children[k][eid]={'fields':{'name':{'source':effect['name'],'translation':et['name']}},'children':{}};counts['effects']+=1
     else:
      assert k in allowed,(tag,k);path=allowed[k];fields[path]={'source':get(src,path),'translation':v}
    return {'type':src.get('type'),'fields':fields,'children':children}
   def bind(field,children,documentId):return {'collection':collection,'documentId':documentId,'field':field,'children':children}
   def scalar(src,value,field,documentId):return {'collection':collection,'documentId':documentId,'field':field,'source':get(src,field),'translation':value}
   for key,t in d['entries'].items():
    matched=[v for id,v in roots.items() if key in [id,v['name']]];assert len(matched)==1,(kind,key)
    src=matched[0];id=src['_id'];out={'name':t['name']};counts['documents']+=1;bindings[id]={'inputKey':key,'sourceName':src['name'],'recordSha256':sha(json.dumps(src,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())}
    if kind=='journals':
     pages={}
     for pk,pt in t['pages'].items():
      matched=[records['!journal.pages!'+id+'.'+pid] for pid in src['pages'] if pk in [pid,records['!journal.pages!'+id+'.'+pid]['name']]];assert len(matched)==1,(id,pk);pg=matched[0];assert set(pt)<={'name','text'};fields={'name':{'source':pg['name'],'translation':pt['name']}}
      if 'text'in pt:fields['text.content']={'source':get(pg,'text.content'),'translation':pt['text']}
      pages[pg['_id']]={'type':pg['type'],'fields':fields,'children':{}};counts['pages']+=1
     assert set(pages)==set(src['pages']);out['pages']=bind('pages',pages,id);mapping['pages']={'path':'pages','converter':'ruOverlayTribesChildren'}
    elif kind in ['actors','items']:
     if kind=='actors':
      for fld,path in [('description','system.details.biography.value'),('gmnotes','system.details.gmnotes.value')]:
       if fld in t:out[fld]=scalar(src,t[fld],path,id);mapping[fld]={'path':path,'converter':'ruOverlayTribesField'}
      children={}
      for iid,it in t['items'].items():children[iid]=row(records['!actors.items!'+id+'.'+iid],it,'!actors.items!'+id+'.'+iid);counts['items']+=1
      assert set(children)==set(src['items']);out['items']=bind('items',children,id);mapping['items']={'path':'items','converter':'ruOverlayTribesChildren'}
     else:
      for fld,path in [('description','system.description.value'),('gmDescription','system.gmdescription.value')]:
       if fld in t:out[fld]=scalar(src,t[fld],path,id);mapping[fld]={'path':path,'converter':'ruOverlayTribesField'}
     if 'effects'in t:
      children={}
      for eid,et in t['effects'].items():
       ef=records[('!actors.effects!' if kind=='actors'else'!items.effects!')+id+'.'+eid];assert set(et)<={'name'};children[eid]={'fields':{'name':{'source':ef['name'],'translation':et['name']}},'children':{}};counts['effects']+=1
      out['effects']=bind('effects',children,id);mapping['effects']={'path':'effects','converter':'ruOverlayTribesChildren'}
    elif kind=='tables':
     children={}
     for rid,rt in t['results'].items():
      original=records['!tables.results!'+id+'.'+rid];assert set(rt)<= {'name','description'};children[rid]={'fields':{k:{'source':original.get(k),'translation':v} for k,v in rt.items()},'children':{}};counts['results']+=1
     assert set(children)==set(src['results']);out['results']=bind('results',children,id);mapping['results']={'path':'results','converter':'ruOverlayTribesChildren'}
    assert set(t)<= {'name','pages','items','effects','description','gmnotes','gmDescription','results'},(kind,key)
    entries[id]=out
   assert set(entries)==set(roots),(kind,'document coverage')
   write(ROOT/'module/translations'/('wfrp4e-tribes.'+kind+'.json'),{'label':labels[kind]+' (Племена и бедствия)','mapping':mapping,'entries':entries})
   folders={}
   for key,ru in d.get('folders',{}).items():
    matched=[v for k,v in records.items() if k.startswith('!folders!') and key in [v['_id'],v['name']]];assert len(matched)==1,(kind,key);f=matched[0];folders[f['_id']]={'sourceName':f['name'],'name':ru,'parent':f.get('folder'),'sourceNames':[]}
   folderdata['collections'][collection]={'documentName':{'actors':'Actor','items':'Item','journals':'JournalEntry','tables':'RollTable','scenes':'Scene'}[kind],'folders':folders,'documents':{id:{'folder':v.get('folder')} for id,v in roots.items()}}
   audit['counts'][kind]=counts;audit['bindings'][collection]=bindings
 write(ROOT/'module/data/eis-folders.json',folderdata)
 p=ROOT/'module/data/package-display-bindings.json';d=json.loads(p.read_text(encoding='utf8'));m=native['manifest'];d['packages']['wfrp4e-tribes']={'sourceTitle':m['title'],'title':'WFRP4e — Племена и бедствия','folderName':'Племена и бедствия','folderSourceNames':['Tribes & Tribulations','Племена и бедствия'],'packs':{'wfrp4e-tribes.'+x['name']:{'sourceLabel':x['label'],'sourceLabels':[x['label']],'label':labels[x['name']]+' (Племена и бедствия)'} for x in m['packs']}};write(p,d)
 write(ROOT/'translations/imports/tribes/SOURCE.json',audit)
 print(json.dumps(audit['counts'],ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source-records',type=Path,required=True);p.add_argument('--input-zip',type=Path,required=True);a=p.parse_args();assemble(a.source_records,a.input_zip)