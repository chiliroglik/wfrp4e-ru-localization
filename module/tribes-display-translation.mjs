const collectionOf=p=>p?.metadata?.id??p?.collection;
const FIELD_PATHS=new Set(['system.description.value','system.gmdescription.value','system.details.biography.value','system.details.gmnotes.value']);
const CHILD_PATHS=new Set(['name','description','text.content',...FIELD_PATHS]);
const ARRAY_FIELDS=new Set(['pages','items','effects','results']);
const permitted=(value,b)=>JSON.stringify(value)===JSON.stringify(b.source)||JSON.stringify(value)===JSON.stringify(b.translation);
function read(o,path){return path.split('.').reduce((v,k)=>v?.[k],o);}
function write(o,path,value){const parts=path.split('.'),leaf=parts.pop();let target=o;for(const key of parts){if(!target[key]||typeof target[key]!=='object')return;target=target[key];}target[leaf]=structuredClone(value);}
function translateChildren(value,rows){
 if(!Array.isArray(value))return value;
 return value.map(child=>{
  const b=rows?.[child._id];if(!b||(b.type!==undefined&&b.type!==child.type))return child;
  if(b.fields?.name&&!permitted(child.name,b.fields.name))return child;
  const out=structuredClone(child);
  for(const [path,binding] of Object.entries(b.fields??{}))if(CHILD_PATHS.has(path)&&permitted(read(child,path),binding))write(out,path,binding.translation);
  for(const [path,bindings] of Object.entries(b.children??{}))if(path==='effects'&&Array.isArray(out[path]))out[path]=translateChildren(out[path],bindings);
  return out;
 });
}
function valid(b,source,p){const c=collectionOf(p);return ['actors','items','journals','tables','scenes'].some(k=>c==='wfrp4e-tribes.'+k)&&b?.collection===c&&b.documentId===source?._id;}
export function translateTribesChildren({value,translation:b,source,contextCompendium:p}){
 if(!valid(b,source,p)||!ARRAY_FIELDS.has(b.field))return value;
 return translateChildren(value,b.children);
}
export function translateTribesField({value,translation:b,source,contextCompendium:p}){
 if(!valid(b,source,p)||!FIELD_PATHS.has(b.field)||!permitted(value,b))return value;
 return structuredClone(b.translation);
}