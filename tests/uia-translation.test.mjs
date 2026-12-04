import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {translateUiaSystem,translateUiaEffects,translateUiaActorItems,translateUiaJournalPages,translateUiaResults} from '../module/uia-display-translation.mjs';
import {displayScriptHash} from '../module/display-script-hash.mjs';
const load=name=>JSON.parse(readFileSync(new URL('../module/translations/wfrp4e-up-in-arms.'+name+'.json',import.meta.url),'utf8'));
const pack=kind=>({metadata:{id:'wfrp4e-up-in-arms.'+kind}});
test('Up in Arms has complete ID-bound document coverage',()=>{
 const items=load('items'),actors=load('actors'),journals=load('journals'),tables=load('tables');
 assert.equal(Object.keys(items.entries).length,209);assert.equal(Object.keys(actors.entries).length,9);
 assert.equal(Object.values(actors.entries).reduce((n,a)=>n+Object.keys(a.uiaItems.items).length,0),372);
 assert.equal(Object.keys(journals.entries).length,12);assert.equal(Object.values(journals.entries).reduce((n,j)=>n+Object.keys(j.uiaPages.pages).length,0),65);
 assert.equal(Object.keys(tables.entries).length,14);assert.equal(Object.values(tables.entries).reduce((n,t)=>n+Object.keys(t.uiaResults.results).length,0),219);
});
test('System conversion preserves statistics, internal enums and player edits',()=>{
 const source={_id:'one',type:'weapon'},value={damage:{value:'SB+4'},weaponGroup:{value:'basic'},description:{value:'original'},skills:['A','B']};
 const b={collection:'wfrp4e-up-in-arms.items',document:'one',type:'weapon',fields:{'description.value':{sourceSha256:displayScriptHash('original'),translation:'Перевод'},'damage.value':{source:'SB+4',translation:'99'},skills:{source:['A','B'],translation:['А','Б']}}};
 const before=structuredClone(value);const result=translateUiaSystem({value,translation:b,source,contextCompendium:pack('items')});
 assert.deepEqual(value,before);assert.equal(result.description.value,'Перевод');assert.equal(result.damage.value,'SB+4');assert.equal(result.weaponGroup.value,'basic');
 assert.deepEqual(translateUiaSystem({value:result,translation:b,source,contextCompendium:pack('items')}),result);
 const edited=structuredClone(value);edited.description.value='Player changed';assert.equal(translateUiaSystem({value:edited,translation:b,source,contextCompendium:pack('items')}).description.value,'Player changed');
 assert.strictEqual(translateUiaSystem({value,translation:b,source,contextCompendium:pack('actors')}),value);
});
test('Effect labels require the same effect ID, trigger and exact executable hash',()=>{
 const value=[{_id:'effect',name:'Original',system:{scriptData:[{label:'Original label',trigger:'dialog',script:'return 42;',options:{keep:true}}],transferData:{type:'aura'}}}];
 const binding={collection:'wfrp4e-up-in-arms.items',document:'one',effects:{effect:{sourceName:'Original',name:'Эффект',scripts:[{index:0,trigger:'dialog',sourceLabel:'Original label',label:'Подпись',scriptSha256:displayScriptHash('return 42;')}]}}};
 const args={value,translation:binding,source:{_id:'one'},contextCompendium:pack('items')};const result=translateUiaEffects(args);
 assert.equal(result[0].system.scriptData[0].label,'Подпись');assert.equal(result[0].system.scriptData[0].script,'return 42;');assert.deepEqual(result[0].system.transferData,{type:'aura'});assert.equal(value[0].name,'Original');
 const modified=structuredClone(value);modified[0].system.scriptData[0].script='return 43;';assert.equal(translateUiaEffects({...args,value:modified})[0].system.scriptData[0].label,'Original label');
});
test('Embedded item translation never matches by a shared name alone',()=>{
 const row=Object.values(load('actors').entries)[0].uiaItems;const [id,b]=Object.entries(row.items)[0];const value=[{_id:'other',name:b.sourceName,type:b.type,system:{description:{value:'untouched'}}}];
 assert.deepEqual(translateUiaActorItems({value,translation:row,source:{_id:row.actor},contextCompendium:pack('actors')}),value);
});
test('Journal conversion leaves edited prose intact',()=>{
 const [jid,j]=Object.entries(load('journals').entries)[0];const [pid,b]=Object.entries(j.uiaPages.pages)[0];const value=[{_id:pid,name:b.sourceName,type:'text',text:{content:'custom world prose'}}];
 const result=translateUiaJournalPages({value,translation:j.uiaPages,source:{_id:jid},contextCompendium:pack('journals')});assert.equal(result[0].text.content,'custom world prose');assert.equal(result[0].name,b.name);
});
test('RollTable conversion refuses changed ranges and target UUIDs',()=>{
 const [tid,t]=Object.entries(load('tables').entries)[0];const [rid,b]=Object.entries(t.uiaResults.results)[0];const value=[{_id:rid,name:b.sourceName,range:[999,999],documentUuid:b.sourceDocumentUuid,description:''}];
 assert.deepEqual(translateUiaResults({value,translation:t.uiaResults,source:{_id:tid},contextCompendium:pack('tables')}),value);
});
import {isUiaJournal,applyUiaJournalPresentation} from '../module/uia-journal-presentation.mjs';
test('Journal presentation is limited to native or provenance-bound Up in Arms journals',()=>{
 assert.equal(isUiaJournal({pack:'wfrp4e-up-in-arms.journals'}),true);
 assert.equal(isUiaJournal({documentName:'JournalEntryPage',parent:{pack:'wfrp4e-up-in-arms.journals'}}),true);
 assert.equal(isUiaJournal({_stats:{compendiumSource:'Compendium.wfrp4e-up-in-arms.journals.wt3pKdkmXuAHrVyl'}}),true);
 assert.equal(isUiaJournal({pack:'wfrp4e-core.journals'}),false);
 assert.equal(isUiaJournal({name:'Во всеоружии'}),false);
 const classes=new Set();const root={classList:{add:n=>classes.add(n)}};
 assert.equal(applyUiaJournalPresentation({document:{pack:'wfrp4e-core.journals'}},root),false);assert.equal(classes.size,0);
});
test('Journal world-link replacements point to the exact existing compendium IDs',()=>{
 const nav=JSON.parse(readFileSync(new URL('../translations/expansions/uia-navigation.json',import.meta.url),'utf8'));
 const journals=load('journals').entries,tables=load('tables').entries;
 for(const [source,target]of Object.entries(nav.targetMigrations)){
  const parts=source.split('#')[0].split('.');
  if(parts[0]==='RollTable'){assert.ok(tables[parts[1]]);assert.equal(target,'Compendium.wfrp4e-up-in-arms.tables.'+parts[1]);}
  else{assert.ok(journals[parts[1]]);if(parts[3])assert.ok(journals[parts[1]].uiaPages.pages[parts[3]]);assert.equal(target,'Compendium.wfrp4e-up-in-arms.journals.'+parts.slice(1).join('.')+(source.includes('#')?'#'+source.split('#')[1]:''));}
 }
 for(const j of Object.values(journals))for(const p of Object.values(j.uiaPages.pages))for(const source of Object.keys(nav.targetMigrations))assert.ok(!p.text.includes('['+source+']'));
});
