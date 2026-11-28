// ID and native-document provenance guards; all updates remain client memory only.
const idOf=d=>d?.id??d?._id;
const parentOf=d=>d?.folder?.id??d?._source?.folder??(typeof d?.folder==='string'?d.folder:null);
function translate(folder,row){
 if(![row.sourceName,row.name,...(row.sourceNames??[])].includes(folder.name)||folder.name===row.name)return 0;
 folder.updateSource({name:row.name});return 1;
}
export function translateBoundCompendiumFolders(pack,bindings){
 const collection=pack?.collection??pack?.metadata?.id,b=bindings?.collections?.[collection];
 if(bindings?.schemaVersion!==1||!b||pack.documentName!==b.documentName)return 0;
 let count=0;
 for(const folder of pack.folders??[]){const row=b.folders[idOf(folder)];if(row&&folder.type===b.documentName&&parentOf(folder)===row.parent)count+=translate(folder,row);}
 return count;
}
export function translateImportedFolders({folders,documents},bindings){
 if(bindings?.schemaVersion!==1)return 0;
 const world=new Map(Array.from(folders??[],f=>[idOf(f),f]));let count=0;
 for(const [collection,b]of Object.entries(bindings.collections??{})){
  const allowed=new Set(),prefix='Compendium.'+collection+'.';
  for(const doc of documents??[]){
   if(doc.documentName!==b.documentName)continue;
   const source=doc._stats?.compendiumSource??doc._source?._stats?.compendiumSource??doc.flags?.core?.sourceId;
   if(typeof source!=='string'||!source.startsWith(prefix))continue;
   let nativeId=source.slice(prefix.length);if(nativeId.startsWith(b.documentName+'.'))nativeId=nativeId.slice(b.documentName.length+1);
   const native=b.documents[nativeId];let fid=parentOf(doc);
   if(!native||!fid||fid!==native.folder)continue;
   const chain=[],seen=new Set();let valid=false;
   while(fid){
    if(seen.has(fid))break;seen.add(fid);
    const folder=world.get(fid),row=b.folders[fid];
    if(!folder||folder.type!==b.documentName||!row)break;
    chain.push(fid);const parent=parentOf(folder);
    if(row.parent!==null){if(parent!==row.parent)break;fid=parent;}
    else {if(parent&&(b.folders[parent]||world.get(parent)?.type!==b.documentName))break;valid=true;break;}
   }
   if(valid)for(const id of chain)allowed.add(id);
  }
  for(const id of allowed)count+=translate(world.get(id),b.folders[id]);
 }
 return count;
}
const STAMP=Symbol.for('wfrp4e-ru-overlay.importedFolderRendering.v1');
export function installImportedFolderRendering(Class,prepare){
 const proto=Class?.prototype;if(!proto||Object.hasOwn(proto,STAMP)||typeof proto._prepareContext!=='function')return false;
 const original=proto._prepareContext;
 proto._prepareContext=async function(...args){await prepare(this.collection);return original.apply(this,args);};
 Object.defineProperty(proto,STAMP,{value:true});return true;
}
