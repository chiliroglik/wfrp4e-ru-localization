"""Validate uninstalled EIS authoring against a private, owner-supplied snapshot.

No source snapshot, book, database, or official module is packaged by this tool.
This checks preservation, not Foundry runtime or external UUID availability.
"""
import argparse, hashlib, html, json, re, sys
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
def load(path):return json.loads(path.read_text(encoding='utf8'))
def tokens(content):return Counter(re.findall(r'@([A-Za-z][A-Za-z0-9_]*)\[([^\]]+)\]',content))
def validate(source, titles, bodies):
    journals={j['_id']:j for j in source['packs']['journals']}
    errors=[];count=0;heading_count=0;image_count=0
    if titles['collection']!='wfrp4e-eis.journals' or bodies['collection']!='wfrp4e-eis.journals':errors.append('Wrong target collection')
    for jid,j in journals.items():
        title=titles['entries'].get(jid,{})
        if title.get('sourceName')!=j['name']:errors.append(f'{jid}: journal source guard missing')
        if set(title.get('pages',{}))!={p['_id']for p in j['pages']}:errors.append(f'{jid}: title page coverage mismatch')
        for pid,p in title.get('pages',{}).items():
            native=next((n for n in j['pages']if n['_id']==pid),None)
            if native is None or p['sourceName']!=native['name']:errors.append(f'{jid}/{pid}: page source guard mismatch')
    for jid,j in bodies['entries'].items():
        native=journals.get(jid)
        if native is None:errors.append(f'{jid}: unknown journal');continue
        if native['name']!=j['sourceName']:errors.append(f'{jid}: body journal guard mismatch')
        pages={p['_id']:p for p in native['pages']}
        for pid,p in j['pages'].items():
            count+=1;n=pages.get(pid)
            if n is None:errors.append(f'{jid}/{pid}: unknown page');continue
            original=n.get('text',{}).get('content','');translated=p['text']
            if p['sourceName']!=n['name']:errors.append(f'{jid}/{pid}: body source name mismatch')
            if hashlib.sha256(original.encode()).hexdigest()!=p['sourceSha256']:errors.append(f'{jid}/{pid}: source hash mismatch')
            if tokens(original)!=tokens(translated):errors.append(f'{jid}/{pid}: inline target changed')
            if re.findall(r'\[\[.*?\]\]',original)!=re.findall(r'\[\[.*?\]\]',translated):errors.append(f'{jid}/{pid}: executable inline roll changed')
            def numeric_cells(content):
                cells=re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',content,re.S)
                return [re.findall(r'\d+',re.sub('<[^>]*>','',re.sub(r'@\w+\[[^\]]+\](?:\{[^}]*\})?','',cell)))for cell in cells]
            if numeric_cells(original)!=numeric_cells(translated):errors.append(f'{jid}/{pid}: numeric table cell changed')
            headings=re.findall(r'<h[1-6]\b[^>]*\bid="([^"]+)"',translated)
            if len(headings)!=len(set(headings)):errors.append(f'{jid}/{pid}: duplicate heading anchor')
            images=lambda s:re.findall(r'<img\b[^>]*>',s)
            if images(original)!=images(translated):errors.append(f'{jid}/{pid}: image changed')
            image_count+=len(images(translated))
            if not re.search('[а-яА-Я]',translated):errors.append(f'{jid}/{pid}: no Russian body')
            if not translated.strip():errors.append(f'{jid}/{pid}: empty body')
            # Scan all rendered prose, including bare li/td blocks outside p tags.
            # Native executable parameters, HTML attributes and rolls are not display text.
            visible=re.sub(r'@\w+\[[^\]]+\]', '', translated)
            visible=re.sub(r'\[\[.*?\]\]', '', visible, flags=re.S)
            visible=html.unescape(re.sub(r'<[^>]*>', ' ', visible))
            if re.search(r"\b[A-Za-z]+(?:['’][A-Za-z]+)?(?:\s+[A-Za-z]+(?:['’][A-Za-z]+)?){5,}\b",visible):
                errors.append(f'{jid}/{pid}: untranslated English prose in visible HTML')
            heading_count+=len(re.findall(r'<h[1-6]\b',translated))
    return {'translatedBodyPages':count,'titlePages':sum(len(j['pages'])for j in titles['entries'].values()),'nativePages':sum(len(j['pages'])for j in journals.values()),'preservedImages':image_count,'translatedHeadings':heading_count,'errors':errors,'runtimeTested':False,'externalUUIDsResolved':False,'integrated':False}

def validate_items(source, bindings):
    items={i['_id']:i for i in source['packs']['items']};errors=[];effects=0;scripts=0
    if set(items)!=set(bindings['entries']):errors.append('Item ID coverage mismatch')
    for iid,b in bindings['entries'].items():
        native=items.get(iid)
        if native is None:errors.append(f'{iid}: unknown Item');continue
        if native['name']not in [b['sourceName'],*b.get('sourceNames',[])]:errors.append(f'{iid}: name guard mismatch')
        if native['type']!=b['type']:errors.append(f'{iid}: Item type mismatch')
        original_effects={e['_id']:e for e in native.get('effects',[])}
        if set(original_effects)!=set(b['effects']['effects']):errors.append(f'{iid}: Effect ID coverage mismatch')
        for eid,e in b['effects']['effects'].items():
            effects+=1;original=original_effects.get(eid)
            if original is None:errors.append(f'{iid}/{eid}: unknown Effect');continue
            if original['name']!=e['sourceName']:errors.append(f'{iid}/{eid}: Effect name guard mismatch')
            data=original.get('system',{}).get('scriptData',[])
            if len(data)!=len(e.get('scripts',[])):errors.append(f'{iid}/{eid}: script count mismatch')
            for script in e.get('scripts',[]):
                scripts+=1;index=script['index']
                if not 0<=index<len(data):errors.append(f'{iid}/{eid}: unknown script index');continue
                n=data[index]
                if script['sourceLabel']!=n.get('label',''):errors.append(f'{iid}/{eid}/{index}: label guard mismatch')
                if script.get('trigger')!=n.get('trigger'):errors.append(f'{iid}/{eid}/{index}: trigger changed')
                if script['scriptSha256']!=hashlib.sha256(n.get('script','').encode()).hexdigest():errors.append(f'{iid}/{eid}/{index}: script hash mismatch')
                if 'script'in script:errors.append(f'{iid}/{eid}/{index}: executable source should not be emitted')
    if bindings.get('pending'):errors.append('Unresolved Item fields remain')
    return {'itemIds':len(items),'effectIds':effects,'scriptGuards':scripts,'errors':errors,'integrated':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'build/eis-translation/source.json')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    result=validate(load(args.source),load(ROOT/'translations/expansions/eis-journal-titles.json'),load(ROOT/'translations/expansions/eis-journal-bodies.json'))
    item_path=ROOT/'translations/expansions/eis-item-bindings.json'
    if item_path.exists():
        item_result=validate_items(load(args.source),load(item_path));result['items']=item_result;result['errors'].extend(item_result['errors'])
    output=json.dumps(result,ensure_ascii=False,indent=2)
    if args.report:args.report.write_text(output,encoding='utf8')
    print(output)
    return bool(result['errors'])
if __name__=='__main__':sys.exit(main())
