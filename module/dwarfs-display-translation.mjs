import {displayScriptHash} from './display-script-hash.mjs';
const COLLECTIONS=new Set(['actors','items','journals','tables'].map(k=>'wfrp4e-dwarfs.'+k));
const CHILDREN=new Set(['items','effects','pages','results','categories']);
const SYSTEM=/^(?:description|gmdescription|tests|range|duration|contraction|symptoms|incubation|class|careergroup)\.value$|^details\.(?:gmnotes|biography|species|gender|status)\.value$|^(?:skills|talents|trappings)\.\d+$/;
const FIELDS=new Set(['name','description','text.content','caption','image.caption','prototypeToken.name']);
const get=(o,p)=>p.split('.').reduce((v,k)=>v?.[k],o);
function set(o,p,v){const keys=p.split('.'),last=keys.pop();let t=o;for(const key of keys){if(!t?.[key]||typeof t[key]!=='object')return;t=t[key];}if(t&&Object.hasOwn(t,last))t[last]=structuredClone(v);}
function permitted(v,b){return typeof v==='string'&&(v===b.translation||displayScriptHash(v)===b.sourceSha256);}
function applyFields(value,fields,allowed){const out=structuredClone(value);for(const b of fields??[])if(allowed(b.path)&&permitted(get(value,b.path),b))set(out,b.path,b.translation);return out;}
function valid(b,source,pack){const c=pack?.metadata?.id??pack?.collection;return COLLECTIONS.has(c)&&b?.collection===c&&b.documentId===source?._id&&(b.type??null)===(source?.type??null);}
function children(value,rows){
 if(!Array.isArray(value))return value;
 return value.map(child=>{
  const b=rows?.[child._id];if(!b||(b.type??null)!==(child.type??null)||![b.sourceName,b.name].includes(child.name))return child;
  const out=applyFields(child,b.fields,p=>FIELDS.has(p));out.name=b.name;
  if(out.system)out.system=applyFields(out.system,b.system,p=>SYSTEM.test(p));
  for(const [field,bindings] of Object.entries(b.children??{}))if(CHILDREN.has(field)&&Array.isArray(out[field]))out[field]=children(out[field],bindings);
  for(const script of b.scripts??[]){const actual=out.system?.scriptData?.[script.index];if(actual&&(actual.trigger??null)===(script.trigger??null)&&displayScriptHash(actual.script??'')===script.scriptSha256&&[script.sourceLabel,script.label].includes(actual.label))actual.label=script.label;}
  return out;
 });
}
export function translateDwarfsSystem({value,translation:b,source,contextCompendium:p}){return valid(b,source,p)&&b.field==='system'&&value&&typeof value==='object'?applyFields(value,b.fields,path=>SYSTEM.test(path)):value;}
export function translateDwarfsChildren({value,translation:b,source,contextCompendium:p}){return valid(b,source,p)&&CHILDREN.has(b.field)?children(value,b.children):value;}
export function translateDwarfsField({value,translation:b,source,contextCompendium:p}){return valid(b,source,p)&&FIELDS.has(b.field)&&b.binding?.path===b.field&&permitted(value,b.binding)?b.binding.translation:value;}
