import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {translateEffectDisplay} from '../../module/effect-display-translation.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const journals=read('../../module/translations/wfrp4e-eis.journals.json');
const items=read('../../module/translations/wfrp4e-eis.items.json');
const bodies=read('../../translations/expansions/eis-journal-bodies.json');
const author=read('../../translations/expansions/eis-item-bindings.json');
test('EIS preview includes all 221 text pages and 11 handouts and preserves their approved text',()=>{
 assert.equal(Object.keys(journals.entries).length,23);
 let count=0;
 for(const [id,j] of Object.entries(journals.entries)){
  assert.equal(j.name,bodies.entries[id].name);
  for(const [pid,p] of Object.entries(j.pages)){if(p.text!==undefined){count++;assert.equal(p.text,bodies.entries[id].pages[pid].text);}else assert.ok(p.caption?.length>50);}
 }
 assert.equal(count,221);
});
test('EIS effects retain all 139 native script bodies and triggers; only labels change',()=>{
 assert.equal(Object.keys(items.entries).length,154);let effects=0,scripts=0;
 for(const [iid,item] of Object.entries(items.entries)){
  for(const [eid,row] of Object.entries(item.effects?.effects??{})){
   effects++;const native={_id:eid,name:row.sourceName,changes:[{key:'example',value:'unchanged'}],system:{scriptData:row.scripts.map(s=>({label:s.sourceLabel,script:s.script,trigger:s.trigger}))}};
   const value=[native],snapshot=structuredClone(value);
   const out=translateEffectDisplay(value,item.effects,{_id:iid},{collection:'wfrp4e-eis.items'});
   assert.equal(out[0].name,row.name);assert.deepEqual(value,snapshot);assert.deepEqual(out[0].changes,native.changes);
   for(const s of row.scripts){
    const a=author.entries[iid].effects.effects[eid].scripts[s.index];scripts++;
    assert.equal(createHash('sha256').update(s.script).digest('hex'),a.scriptSha256);
    assert.equal(out[0].system.scriptData[s.index].script,s.script);
    assert.equal(out[0].system.scriptData[s.index].trigger,s.trigger);
   }
   assert.equal(translateEffectDisplay(value,item.effects,{_id:'wrong'},{collection:'wfrp4e-eis.items'}),value);
   const custom=[{...native,name:'Мой эффект'}];assert.equal(translateEffectDisplay(custom,item.effects,{_id:iid},{collection:'wfrp4e-eis.items'})[0],custom[0]);
  }
 }
 assert.equal(effects,123);assert.equal(scripts,139);
});
