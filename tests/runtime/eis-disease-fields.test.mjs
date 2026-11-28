import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {translateEisDiseaseField} from '../../module/eis-disease-field-display.mjs';
const load=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const bindings=load('../../translations/expansions/eis-disease-fields.json');
const runtime=load('../../module/translations/wfrp4e-eis.items.json');
function context(id,row,value){return {value,translation:row,source:{_id:id,type:'disease'},contextCompendium:{collection:bindings.collection}};}
test('All three EIS diseases translate Details fields with exact Item/type/source guards',()=>{
 assert.equal(Object.keys(bindings.entries).length,3);let count=0;
 for(const [id,entry]of Object.entries(bindings.entries))for(const [field,row]of Object.entries(entry.fields)){
  count++;assert.deepEqual(runtime.entries[id][field],row);
  for(const source of row.sourceValues)assert.equal(translateEisDiseaseField(context(id,row,source)),row.translation);
  assert.equal(translateEisDiseaseField(context(id,row,row.translation)),row.translation);
  assert.equal(translateEisDiseaseField(context(id,row,'My custom field')),'My custom field');
  assert.equal(translateEisDiseaseField({...context(id,row,row.sourceValues[0]),source:{_id:'wrong',type:'disease'}}),row.sourceValues[0]);
  assert.equal(translateEisDiseaseField({...context(id,row,row.sourceValues[0]),source:{_id:id,type:'spell'}}),row.sourceValues[0]);
  assert.equal(translateEisDiseaseField({...context(id,row,row.sourceValues[0]),contextCompendium:{collection:'other.items'}}),row.sourceValues[0]);
 }
 assert.equal(count,12);
});
test('Disease period units retain V14 codes and dice expressions cannot be localized',()=>{
 const id='R4qQc4fnxQzuNg9l',rows=bindings.entries[id].fields;
 assert.equal(translateEisDiseaseField(context(id,rows.incubationUnit,'часов')),'hours');
 assert.equal(translateEisDiseaseField(context(id,rows.durationUnit,'дней')),'days');
 const row={...rows.incubationUnit,field:'incubationValue',sourceValues:['20+4d10'],translation:'translated'};
 assert.equal(translateEisDiseaseField(context(id,row,'20+4d10')),'20+4d10');
 assert.equal(translateEisDiseaseField(context(id,{...rows.durationUnit,translation:'дней'},'days')),'days');
});
