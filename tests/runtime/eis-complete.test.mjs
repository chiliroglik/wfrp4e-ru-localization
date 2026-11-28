import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {displayScriptHash} from '../../module/display-script-hash.mjs';
import {translateActorDisplay,translateEisSceneChildren} from '../../module/effect-display-translation.mjs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const actors=read('../../module/translations/wfrp4e-eis.actors.json');
const scenes=read('../../module/translations/wfrp4e-eis.scenes.json');
test('SHA256 guards match standard UTF8 SHA256 across block boundaries',()=>{
 for(const s of ['', 'abc', 'Привет', ...[55,56,63,64,65,1000].map(n=>'x'.repeat(n))])assert.equal(displayScriptHash(s),createHash('sha256').update(s).digest('hex'));
});
test('All EIS Actor and Item IDs are bound; converters preserve executable data and manual edits',()=>{
 let items=0,effects=0,scripts=0;
 assert.equal(Object.keys(actors.entries).length,154);
 for(const [aid,a] of Object.entries(actors.entries))for(const [iid,row]of Object.entries(a.items.items)){
  items++;
  const native={_id:iid,name:row.sourceName,type:row.type,system:{description:{value:row.sourceDescription},mechanicalValue:37},effects:Object.entries(row.effects).map(([eid,e])=>({_id:eid,name:e.sourceName,changes:[{key:'x',value:12}],system:{scriptData:e.scripts.map(s=>({label:s.sourceLabel,trigger:s.trigger,script:s.script??'custom-code'}))}}))};
  const snapshot=structuredClone(native);
  const result=translateActorDisplay({value:[native],translation:a.items,source:{_id:aid},contextCompendium:{collection:'wfrp4e-eis.actors'}})[0];
  assert.equal(result.name,row.name);assert.deepEqual(native,snapshot);assert.equal(result.system.mechanicalValue,37);
  for(let n=0;n<native.effects.length;n++){
   effects++;const old=native.effects[n],now=result.effects[n],binding=row.effects[old._id];assert.equal(now.name,binding.name);assert.deepEqual(now.changes,old.changes);
   binding.scripts.forEach(s=>{scripts++;assert.equal(now.system.scriptData[s.index].script,old.system.scriptData[s.index].script);assert.equal(now.system.scriptData[s.index].trigger,old.system.scriptData[s.index].trigger);if(s.script)assert.equal(now.system.scriptData[s.index].label,s.label);});
  }
  const custom={...native,name:'Моё название'};assert.equal(translateActorDisplay({value:[custom],translation:a.items,source:{_id:aid},contextCompendium:{collection:'wfrp4e-eis.actors'}})[0],custom);
 }
 assert.deepEqual([items,effects,scripts],[4525,703,845]);
});
test('Scene translations preserve geometry, hidden flags and custom text',()=>{
 let count=0;
 for(const [sid,e]of Object.entries(scenes.entries))for(const field of ['notes','drawings','levels']){
  const b=e[field];if(!b)continue;
  const key=field==='levels'?'name':'text';
  for(const [cid,row]of Object.entries(b.children)){
   const original={_id:cid,[key]:row.source,x:120,y:240,hidden:true};const value=[original];
   const out=translateEisSceneChildren({value,translation:b,source:{_id:sid},contextCompendium:{collection:'wfrp4e-eis.scenes'}});
   assert.deepEqual(out[0],{...original,[key]:row.translation});assert.equal(original[key],row.source);count++;
   assert.equal(translateEisSceneChildren({value,translation:b,source:{_id:'wrong'},contextCompendium:{collection:'wfrp4e-eis.scenes'}}),value);
  }
 }
 assert.equal(count,103);
});
