// Native folders retain IDs and parent relationships. updateSource is memory-only.
export function translateHighElfFolders(pack,bindings) {
 const collection=pack?.collection??pack?.metadata?.id;
 if(!collection?.startsWith('wfrp4e-helf.'))return 0;
 let count=0;
 for(const folder of pack.folders??[]) {
  const row=bindings?.entries?.[collection]?.[folder.id];
  const parent=folder.folder?.id??folder._source?.folder??null;
  if(!row||parent!==row.parent||![row.sourceName,row.name].includes(folder.name))continue;
  if(folder.name!==row.name){folder.updateSource({name:row.name});count++;}
 }
 return count;
}

// A cached index can be opened without calling getIndex again. Localize before
// V14 prepares the directory tree, including reopened windows and new folders.
const RENDER_STAMP=Symbol.for('wfrp4e-ru-overlay.highElfFolderRendering.v1');
export function installHighElfFolderRendering(Compendium,localizeFolders) {
 const proto=Compendium?.prototype;
 if(!proto||proto[RENDER_STAMP]||typeof proto._prepareContext!=='function')return false;
 const prepare=proto._prepareContext;
 proto._prepareContext=async function(...args){
  if(this.collection?.collection?.startsWith('wfrp4e-helf.'))await localizeFolders(this.collection);
  return prepare.apply(this,args);
 };
 Object.defineProperty(proto,RENDER_STAMP,{value:true});
 return true;
}
