// Translate only bound disease display fields; never alter formulas or effects.
const FIELDS=new Set(['contraction','symptoms','incubationValue','incubationUnit','durationUnit']);
export function translateEisDiseaseField({value,translation:row,source,contextCompendium:pack}){
 const collection=pack?.metadata?.id??pack?.collection;
 if(collection!=='wfrp4e-eis.items'||row?.collection!==collection||source?._id!==row.item||source.type!=='disease'||row.type!=='disease'||!FIELDS.has(row.field))return value;
 if(![...(row.sourceValues??[]),row.translation].includes(value))return value;
 if(row.field.endsWith('Unit')&&!['hours','days'].includes(row.translation))return value;
 if(row.field==='incubationValue'&&!['Instantaneous','Мгновенно'].includes(value))return value;
 return row.translation;
}
