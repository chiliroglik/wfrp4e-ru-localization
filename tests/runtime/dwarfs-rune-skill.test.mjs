import test from 'node:test';
import assert from 'node:assert/strict';
import {createRuneUsageAlias,isBoundRunesmithingSkill} from '../../tools/runtime/dwarfs-rune-skill.mjs';
const bindings={skillId:'ALfoy80HaKJvPfj6',actors:{nativeActor:['nativeChild']}};
function fixture(skill){
 const calls=[];const actor={itemTypes:{skill:[skill]},setupSkill(value,options){calls.push({actor:this,skill:value,options});return value;}};
 const item={type:'wfrp4e-dwarfs.rune',actor};return {actor,item,model:{parent:item},calls};
}
async function legacy(context){const actor=this.parent.actor;const skill=actor.itemTypes.skill.find(i=>i.name==='Runesmithing');if(!skill)return null;return actor.setupSkill(skill,context);}
test('Dwarf rune lookup returns the real Russian skill without changing names or actor data',async()=>{
 const skill={id:'one',type:'skill',name:'Ковка рун',_stats:{compendiumSource:'Compendium.wfrp4e-dwarfs.items.Item.ALfoy80HaKJvPfj6'}};
 const f=fixture(skill),before=structuredClone(skill),array=f.actor.itemTypes.skill,options={fields:{difficulty:'hard'}};
 assert.equal(await createRuneUsageAlias(legacy,bindings).call(f.model,options),skill);
 assert.equal(f.calls[0].skill,skill);assert.equal(f.calls[0].actor,f.actor);assert.equal(f.calls[0].options,options);
 assert.equal(f.actor.itemTypes.skill,array);assert.equal(Object.hasOwn(array,'find'),false);assert.deepEqual(skill,before);
});
test('Same-name foreign or manually renamed skills are not treated as the native skill',()=>{
 assert.equal(isBoundRunesmithingSkill({type:'skill',name:'Ковка рун'},null,bindings),false);
 assert.equal(isBoundRunesmithingSkill({type:'skill',name:'Ковка рун',_stats:{compendiumSource:'Compendium.other.items.ALfoy80HaKJvPfj6'}},null,bindings),false);
 assert.equal(isBoundRunesmithingSkill({type:'skill',name:'My custom skill',_stats:{compendiumSource:'Compendium.wfrp4e-dwarfs.items.ALfoy80HaKJvPfj6'}},null,bindings),false);
});
test('Native embedded skills require both the bound parent Actor and child Item ID',()=>{
 const actor={_stats:{compendiumSource:'Compendium.wfrp4e-dwarfs.actors.Actor.nativeActor'}};
 assert.equal(isBoundRunesmithingSkill({id:'nativeChild',type:'skill',name:'Ковка рун'},actor,bindings),true);
 assert.equal(isBoundRunesmithingSkill({id:'wrongChild',type:'skill',name:'Ковка рун'},actor,bindings),false);
 assert.equal(isBoundRunesmithingSkill({id:'nativeChild',type:'talent',name:'Ковка рун'},actor,bindings),false);
});
test('The original English lookup and other Item types keep their native behavior',async()=>{
 const f=fixture({type:'skill',name:'Runesmithing'});assert.equal(await createRuneUsageAlias(legacy,bindings).call(f.model,{}),f.actor.itemTypes.skill[0]);
 f.item.type='talent';f.actor.itemTypes.skill[0].name='Ковка рун';assert.equal(await createRuneUsageAlias(legacy,bindings).call(f.model,{}),null);
});
test('A failed native operation does not leak an English alias into the Actor',async()=>{
 const skill={type:'skill',name:'Ковка рун',_stats:{compendiumSource:'Compendium.wfrp4e-dwarfs.items.ALfoy80HaKJvPfj6'}},f=fixture(skill);
 const wrapped=createRuneUsageAlias(async function(){assert.equal(this.parent.actor.itemTypes.skill.find(i=>i.name==='Runesmithing'),skill);throw Error('cancelled');},bindings);
 await assert.rejects(wrapped.call(f.model),/cancelled/);assert.equal(skill.name,'Ковка рун');assert.equal(f.actor.itemTypes.skill.find(i=>i.name==='Runesmithing'),undefined);
});
