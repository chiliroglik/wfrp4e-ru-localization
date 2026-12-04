import test from 'node:test';
import assert from 'node:assert/strict';
import {displayScriptHash as hash} from '../../module/display-script-hash.mjs';
import {translateDwarfsChildren,translateDwarfsSystem,translateDwarfsField} from '../../module/dwarfs-display-translation.mjs';
const field=(path,source,translation)=>({path,sourceSha256:hash(source),translation});
const source={_id:'actor',type:'npc'};
const context={source,contextCompendium:{collection:'wfrp4e-dwarfs.actors'}};
test('translation preserves actor statistics and hand edits, rejects foreign identity',()=>{
 const value={details:{species:{value:'dwarf'},gmnotes:{value:'Hand-edited'}},characteristics:{s:{initial:43}}};
 const binding={collection:'wfrp4e-dwarfs.actors',documentId:'actor',type:'npc',field:'system',fields:[field('details.species.value','dwarf','гном'),field('details.gmnotes.value','Original','Перевод'),field('characteristics.s.initial','43','99')]};
 const out=translateDwarfsSystem({...context,value,translation:binding});
 assert.equal(out.details.species.value,'гном');assert.equal(out.details.gmnotes.value,'Hand-edited');assert.equal(out.characteristics.s.initial,43);assert.equal(value.details.species.value,'dwarf');
 assert.strictEqual(translateDwarfsSystem({...context,value,translation:{...binding,documentId:'other'}}),value);
 assert.strictEqual(translateDwarfsSystem({...context,value,translation:binding,contextCompendium:{collection:'foreign.actors'}}),value);
 assert.deepEqual(translateDwarfsSystem({...context,value:out,translation:binding}),out);
});
test('embedded effect scripts stay executable and only original bound labels translate',()=>{
 const script='return 5;';const value=[{_id:'item',type:'talent',name:'Talent',system:{description:{value:'Original'},advances:{value:3}},effects:[{_id:'effect',name:'Effect',system:{scriptData:[{trigger:'prepareData',label:'Label',script}]},changes:[{key:'x',value:'7'}]}]}];
 const children={item:{type:'talent',sourceName:'Talent',name:'Талант',system:[field('description.value','Original','Описание')],children:{effects:{effect:{sourceName:'Effect',name:'Эффект',scripts:[{index:0,trigger:'prepareData',sourceLabel:'Label',label:'Подпись',scriptSha256:hash(script)}]}}}}};
 const binding={collection:'wfrp4e-dwarfs.actors',documentId:'actor',type:'npc',field:'items',children};
 const out=translateDwarfsChildren({...context,value,translation:binding});assert.equal(out[0].name,'Талант');assert.equal(out[0].system.advances.value,3);assert.equal(out[0].effects[0].system.scriptData[0].label,'Подпись');assert.equal(out[0].effects[0].system.scriptData[0].script,script);assert.deepEqual(out[0].effects[0].changes,value[0].effects[0].changes);assert.deepEqual(translateDwarfsChildren({...context,value:out,translation:binding}),out);
 value[0].effects[0].system.scriptData[0].script='return 6;';assert.equal(translateDwarfsChildren({...context,value,translation:binding})[0].effects[0].system.scriptData[0].label,'Label');
 value[0].name='Custom';assert.equal(translateDwarfsChildren({...context,value,translation:binding})[0].name,'Custom');
});

test('untyped JournalEntry bindings work and still preserve edited text',()=>{
 const value='Original';const binding={collection:'wfrp4e-dwarfs.journals',documentId:'journal',type:null,field:'description',binding:field('description','Original','Перевод')};
 const context={source:{_id:'journal'},contextCompendium:{collection:'wfrp4e-dwarfs.journals'},translation:binding};
 assert.equal(translateDwarfsField({...context,value}),'Перевод');assert.equal(translateDwarfsField({...context,value:'Custom'}),'Custom');
 assert.equal(translateDwarfsField({...context,value,source:{_id:'other'}}),value);
});

test('image-page captions translate without changing the image resource',()=>{
 const value=[{_id:'image',type:'image',name:'Below',image:{src:'modules/source/map.webp',caption:'Below Karak Norn'}}];
 const binding={collection:'wfrp4e-dwarfs.journals',documentId:'journal',type:null,field:'pages',children:{image:{type:'image',sourceName:'Below',name:'Внизу',fields:[field('image.caption','Below Karak Norn','Под Карак Норном')]}}};
 const out=translateDwarfsChildren({value,translation:binding,source:{_id:'journal'},contextCompendium:{collection:'wfrp4e-dwarfs.journals'}});
 assert.equal(out[0].image.caption,'Под Карак Норном');assert.equal(out[0].image.src,value[0].image.src);assert.equal(value[0].image.caption,'Below Karak Norn');
});
