import {displayScriptHash} from './display-script-hash.mjs';
const packageId='wfrp4e-up-in-arms';
const collectionOf=p=>p?.metadata?.id??p?.collection;
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const permitted=(value,b)=>same(value,b.translation)||(b.sourceSha256?typeof value==='string'&&displayScriptHash(value)===b.sourceSha256:same(value,b.source));
const allowedItemFields=new Set(['description.value','gmdescription.value','class.value','careergroup.value','skills','talents','trappings','range.value','target.value','duration.value','tests.value','skills.list','talents.list','trappings.options']);
const allowedActorFields=new Set(['details.biography.value','details.gmnotes.value','details.species.value','details.gender.value','details.status.value']);
function read(value,path){return path.split('.').reduce((v,k)=>v?.[k],value);}
function write(value,path,target){const keys=path.split('.'),last=keys.pop();let current=value;for(const key of keys){if(!current||typeof current[key]!=='object')return;current=current[key];}if(current)current[last]=structuredClone(target);}
function applyFields(value,bindings,allowed){
 const out=structuredClone(value);
 for(const [path,b]of Object.entries(bindings??{})){
  if(!allowed.has(path))continue;
  const actual=read(out,path);
  if(permitted(actual,b))write(out,path,b.translation);
 }
 return out;
}
function applyEffects(value,bindings){
 if(!Array.isArray(value))return value;
 return value.map(e=>{
  const b=bindings?.[e._id];if(!b||![b.sourceName,b.name].includes(e.name))return e;
  const out=structuredClone(e);out.name=b.name;
  for(const s of b.scripts??[]){
   const actual=out.system?.scriptData?.[s.index];
   if(actual&&(actual.trigger??null)===(s.trigger??null)&&[s.scriptSha256,s.trimmedScriptSha256].filter(Boolean).includes(displayScriptHash(actual.script??''))&&[s.sourceLabel,s.label].includes(actual.label??''))actual.label=s.label;
  }
  return out;
 });
}
export function translateUiaSystem({value,translation:b,source,contextCompendium:p}){
 const collection=collectionOf(p);
 if(![packageId+'.items',packageId+'.actors'].includes(collection)||b?.collection!==collection||b.document!==source?._id||b.type!==source.type||!value)return value;
 return applyFields(value,b.fields,source.type==='npc'||source.type==='creature'||source.type==='character'?allowedActorFields:allowedItemFields);
}
export function translateUiaEffects({value,translation:b,source,contextCompendium:p}){
 const collection=collectionOf(p);
 if(![packageId+'.items',packageId+'.actors'].includes(collection)||b?.collection!==collection||b.document!==source?._id)return value;
 return applyEffects(value,b.effects);
}
export function translateUiaActorItems({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!==packageId+'.actors'||b?.actor!==source?._id||!Array.isArray(value))return value;
 return value.map(item=>{
  const g=b.items?.[item._id];if(!g||g.type!==item.type)return item;
  const out=structuredClone(item);
  if([g.sourceName,g.name].includes(out.name))out.name=g.name;
  out.system=applyFields(out.system,g.fields,allowedItemFields);
  out.effects=applyEffects(out.effects,g.effects);
  return out;
 });
}
export function translateUiaJournalPages({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!==packageId+'.journals'||b?.journal!==source?._id||!Array.isArray(value))return value;
 return value.map(page=>{
  const g=b.pages?.[page._id];if(!g||page.type!=='text'||![g.sourceName,g.name].includes(page.name))return page;
  const out=structuredClone(page);out.name=g.name;
  if(out.text&&(displayScriptHash(out.text.content??'')===g.sourceBodySha256||out.text.content===g.text))out.text.content=g.text;
  return out;
 });
}
export function translateUiaTokenName({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!==packageId+'.actors'||b?.actor!==source?._id)return value;
 return [b.source,b.translation].includes(value)?b.translation:value;
}
export function translateUiaResults({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!==packageId+'.tables'||b?.table!==source?._id||!Array.isArray(value))return value;
 return value.map(result=>{
  const g=b.results?.[result._id];if(!g||!same(result.range,g.sourceRange)||(result.documentUuid??null)!==(g.sourceDocumentUuid??null))return result;
  const out=structuredClone(result);
  if([g.sourceName,g.name].includes(out.name??''))out.name=g.name;
  if(displayScriptHash(out.description??'')===g.sourceDescriptionSha256||out.description===g.description)out.description=g.description;
  return out;
 });
}
