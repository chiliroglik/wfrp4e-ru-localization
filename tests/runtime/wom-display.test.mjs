import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {translateActorDisplay} from '../../module/effect-display-translation.mjs';
const load=p=>JSON.parse(readFileSync(new URL('../../'+p,import.meta.url),'utf8'));
const fixture=load('tests/fixtures/wom-actor-display.json');
const payload=load('module/translations/wfrp4e-wom.actors.json');
const context=c=>({value:[structuredClone(c.item)],source:{_id:c.actorId},translation:payload.entries[c.actorId].items,contextCompendium:{collection:fixture.collection}});
function stripDisplay(items){const v=structuredClone(items);for(const i of v){delete i.name;if(i.system?.description)delete i.system.description.value;for(const e of i.effects??[]){delete e.name;for(const s of e.system?.scriptData??[])delete s.label;}}return v;}
test('actual WOM readback: 23 item names, 4 effects and 8 script labels resolve by exact IDs',()=>{
 let names=0,effects=0,scripts=0;
 for(const c of fixture.cases){const ctx=context(c),before=structuredClone(ctx.value);const out=translateActorDisplay(ctx),binding=ctx.translation.items[c.item._id];assert.equal(out[0].name,c.expectedName);names++;
  for(const effect of out[0].effects??[]){const b=binding.effects[effect._id];if(!b)continue;assert.equal(effect.name,b.name);effects++;for(const s of b.scripts??[]){assert.equal(effect.system.scriptData[s.index].label,s.label);scripts++;}}
  assert.deepEqual(stripDisplay(out),stripDisplay(before),'Only presentation fields may change');assert.deepEqual(ctx.value,before,'Source input must not mutate');
  assert.deepEqual(translateActorDisplay({...ctx,value:out}),out,'Second translation must be idempotent');
 }
 assert.deepEqual({names,effects,scriptLabels:scripts},fixture.expectedChecks);
});
test('without observed aliases the historical 23-name failure is reproduced',()=>{
 for(const c of fixture.cases){const ctx=context(c);ctx.translation=structuredClone(ctx.translation);delete ctx.translation.items[c.item._id].sourceNames;assert.equal(translateActorDisplay(ctx)[0].name,c.item.name);assert.notEqual(c.item.name,c.expectedName);}
});
test('WOM aliases do not overwrite custom names, other Item types, Actor IDs or packs',()=>{
 for(const c of fixture.cases){const ctx=context(c);const edited=structuredClone(ctx.value);edited[0].name='My manually renamed item';assert.deepEqual(translateActorDisplay({...ctx,value:edited}),edited);
  const wrongType=structuredClone(ctx.value);wrongType[0].type='weapon';assert.deepEqual(translateActorDisplay({...ctx,value:wrongType}),wrongType);
  assert.strictEqual(translateActorDisplay({...ctx,source:{_id:'foreignActor'}}),ctx.value);
  assert.strictEqual(translateActorDisplay({...ctx,contextCompendium:{collection:'wfrp4e-helf.actors'}}),ctx.value);
 }
});
test('changed Ward script bodies and triggers retain their original script labels',()=>{
 const c=fixture.cases.find(c=>c.item.effects?.length),ctx=context(c),input=ctx.value[0];const e=input.effects[0];e.system.scriptData[0].script='return "custom code"';e.system.scriptData[1].trigger='customTrigger';const out=translateActorDisplay(ctx)[0];assert.equal(out.effects[0].system.scriptData[0].label,e.system.scriptData[0].label);assert.equal(out.effects[0].system.scriptData[1].label,e.system.scriptData[1].label);assert.deepEqual(stripDisplay([out]),stripDisplay([input]));
});
