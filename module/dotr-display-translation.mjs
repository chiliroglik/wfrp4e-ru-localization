import {displayScriptHash} from './display-script-hash.mjs';
const collectionOf=p=>p?.metadata?.id??p?.collection;
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const permitted=(current,source,translated)=>same(current,source)||same(current,translated);
function effects(value,rows){
 if(!Array.isArray(value))return value;
 return value.map(e=>{
  const b=rows?.[e._id];if(!b||!b.name||!permitted(e.name,b.sourceName,b.name))return e;
  const out=structuredClone(e);out.name=b.name;
  for(const s of b.scripts??[]){const actual=out.system?.scriptData?.[s.index];
   if(actual&&(actual.trigger??null)===(s.trigger??null)&&[s.scriptSha256,s.trimmedScriptSha256].filter(Boolean).includes(displayScriptHash(actual.script??''))&&permitted(actual.label,s.sourceLabel,s.label))actual.label=s.label;
  }
  return out;
 });
}
function item(value,b){
 if(!b||value._id!==b.item&&b.item!==undefined||value.type!==b.type||![b.sourceName,b.name,...(b.sourceNames??[])].includes(value.name))return value;
 const out=structuredClone(value);out.name=b.name;
 if(out.system?.description&&permitted(out.system.description.value??'',b.sourceDescription,b.description))out.system.description.value=b.description;
 if(out.system?.gmdescription&&b.gmDescription&&permitted(out.system.gmdescription.value??'',b.sourceGmDescription,b.gmDescription))out.system.gmdescription.value=b.gmDescription;
 out.effects=effects(out.effects,b.effects);
 for(const [f,g]of Object.entries(b.displayFields??{})){
  if(!['range','target','duration','tests','contraction','symptoms','incubation'].includes(f))continue;
  if(out.system?.[f]&&permitted(out.system[f].value,g.source,g.translation))out.system[f].value=g.translation;
 }
 if(out.type==='career')for(const [f,g]of Object.entries(b.careerFields??{})){
  if(['skills','talents','trappings'].includes(f)&&Array.isArray(out.system?.[f])&&out.system[f].length===g.source.length&&g.source.length===g.translation.length)
   out.system[f]=out.system[f].map((s,i)=>permitted(s,g.source[i],g.translation[i])?g.translation[i]:s);
  else if(['class.value','careergroup.value'].includes(f)){const k=f.split('.')[0];if(out.system?.[k]&&permitted(out.system[k].value,g.source,g.translation))out.system[k].value=g.translation;}
 }
 return out;
}
export function translateDotrActorItems({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!=='wfrp4e-dotr.actors'||b?.actor!==source?._id||b.collection!=='wfrp4e-dotr.actors'||!Array.isArray(value))return value;
 return value.map(v=>b.items?.[v._id]?item(v,b.items[v._id]):v);
}
export function translateDotrEffects({value,translation:b,source,contextCompendium:p}){
 const c=collectionOf(p);if(!['wfrp4e-dotr.items','wfrp4e-dotr.actors'].includes(c)||b?.collection!==c||(b.item??b.actor)!==source?._id)return value;
 return effects(value,b.effects);
}
export function translateDotrField({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!=='wfrp4e-dotr.items'||b?.collection!=='wfrp4e-dotr.items'||b.item!==source?._id||b.type!==source.type||!['range','target','duration','tests','contraction','symptoms','incubation','skills','talents','trappings','class.value','careergroup.value'].includes(b.field))return value;
 if(['skills','talents','trappings'].includes(b.field)&&Array.isArray(value)&&Array.isArray(b.source)&&value.length===b.source.length&&value.length===b.translation.length)return value.map((s,i)=>permitted(s,b.source[i],b.translation[i])?b.translation[i]:s);
 return permitted(value,b.source,b.translation)?structuredClone(b.translation):value;
}
export function translateDotrJournalPages({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!=='wfrp4e-dotr.journals'||b?.journal!==source?._id||!Array.isArray(value))return value;
 return value.map(page=>{
  const g=b.pages?.[page._id];if(!g||page.type!==g.type||!permitted(page.name,g.sourceName,g.name))return page;
  const out=structuredClone(page);out.name=g.name;
  if(g.type==='text'&&out.text&&(displayScriptHash(out.text.content??'')===g.sourceBodySha256||out.text.content===g.text))out.text.content=g.text;
  if(g.type==='image'&&out.src===g.sourceImage&&permitted(out.image?.caption??'',g.sourceCaption,g.caption)){out.image??={};out.image.caption=g.caption;}
  return out;
 });
}
export function translateDotrSceneChildren({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!=='wfrp4e-dotr.scenes'||b?.scene!==source?._id||!['notes','drawings','levels','tokens'].includes(b.field)||!Array.isArray(value))return value;
 const f=['notes','drawings'].includes(b.field)?'text':'name';
 return value.map(child=>{
  const label=b.children?.[child._id],delta=b.deltas?.[child._id];if(!label&&!delta)return child;
  const out=structuredClone(child);
  if(label&&permitted(out[f],label.source,label.translation))out[f]=label.translation;
  if(b.field==='tokens'&&delta&&out.actorId===delta.actorId&&out.delta?._id===delta.deltaId){
   const d=out.delta;
   if(delta.name&&permitted(d.name,delta.sourceName,delta.name))d.name=delta.name;
   if(Array.isArray(d.items))d.items=d.items.map(v=>delta.items?.[v._id]?item(v,delta.items[v._id]):v);
   d.effects=effects(d.effects,delta.effects);
  }
  return out;
 });
}
export function translateDotrTokenName({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!=='wfrp4e-dotr.actors'||b?.collection!=='wfrp4e-dotr.actors'||b.actor!==source?._id||b.type!==source.type||b.field!=='prototypeToken.name')return value;
 return [b.source,b.sourceActorName,b.translation].filter(v=>typeof v==='string').includes(value)?b.translation:value;
}

export function translateDotrActorDetail({value,translation:b,source,contextCompendium:p}){
 if(collectionOf(p)!=='wfrp4e-dotr.actors'||b?.collection!=='wfrp4e-dotr.actors'||b.actor!==source?._id||b.type!==source.type||!['species','gender'].includes(b.field))return value;
 return permitted(value,b.source,b.translation)?b.translation:value;
}
