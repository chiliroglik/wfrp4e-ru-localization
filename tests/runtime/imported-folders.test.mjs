import test from 'node:test';
import assert from 'node:assert/strict';
import {translateImportedFolders,translateBoundCompendiumFolders,installImportedFolderRendering} from '../../module/imported-folder-display.mjs';
const collection='wfrp4e-eis.items';
const bindings={schemaVersion:1,collections:{[collection]:{documentName:'Item',folders:{s:{sourceName:'Spells',name:'Заклинания',parent:null},l:{sourceName:'Lore',name:'Школа',parent:'s'},c:{sourceName:'Careers',name:'Карьеры',parent:null}},documents:{i1:{folder:'l'},i2:{folder:'c'}}}}};
function folder(id,name,parent=null,type='Item'){return{id,name,type,_source:{folder:parent},updateSource(data){this.name=data.name;}};}
function item(id,folder,source=`Compendium.${collection}.Item.${id}`){return{documentName:'Item',folder,_stats:{compendiumSource:source}};}
function setup(){return{folders:[folder('w','Imported'),folder('s','Spells','w'),folder('l','Lore','s'),folder('c','Careers','w')],documents:[item('i1','l'),item('i2','c')]};}
test('Imported folders use native Folder IDs and nested document UUIDs, not names',()=>{
 const data=setup(),parents=data.folders.map(f=>f._source.folder);
 assert.equal(translateImportedFolders(data,bindings),3);
 assert.deepEqual(data.folders.map(f=>f.name),['Imported','Заклинания','Школа','Карьеры']);
 assert.deepEqual(data.folders.map(f=>f._source.folder),parents);
 assert.equal(translateImportedFolders(data,bindings),0);
});
test('Foreign sources, unknown native IDs, wrong parents and cycles are left unchanged',()=>{
 for(const change of [d=>{d.documents[0]._stats.compendiumSource='Compendium.other.items.Item.i1';},d=>{d.documents[0]._stats.compendiumSource=`Compendium.${collection}.Item.unknown`;},d=>{d.folders[2]._source.folder='w';},d=>{d.folders[1]._source.folder='l';},d=>{d.documents[0].folder='c';}]){
  const data=setup();data.documents.pop();change(data);assert.equal(translateImportedFolders(data,bindings),0);
 }
 const data=setup();data.folders.push(folder('other','Spells','w'));assert.equal(translateImportedFolders(data,bindings),3);assert.equal(data.folders.at(-1).name,'Spells');
});
test('Custom names, type mismatches and folders without provenance are preserved',()=>{
 let data=setup();data.folders[1].name='Мой раздел';data.folders[3].type='Actor';assert.equal(translateImportedFolders(data,bindings),1);assert.equal(data.folders[1].name,'Мой раздел');assert.equal(data.folders[3].name,'Careers');
 data=setup();data.documents=[];assert.equal(translateImportedFolders(data,bindings),0);
 data=setup();data.documents[0]._stats.compendiumSource=`Compendium.${collection}.i1`;assert.equal(translateImportedFolders(data,bindings),3);
});
test('Native folder labels require the correct compendium and parent',()=>{
 const pack={collection,documentName:'Item',folders:[folder('s','Spells'),folder('l','Lore','s'),folder('c','Careers','wrong')]};
 assert.equal(translateBoundCompendiumFolders(pack,bindings),2);assert.equal(translateBoundCompendiumFolders(pack,bindings),0);
 assert.equal(translateBoundCompendiumFolders({...pack,collection:'other.items'},bindings),0);
});
test('Directory rendering applies folder labels before cached context and on reopening',async()=>{
 const data=setup();class Directory{async _prepareContext(options){return{names:data.folders.map(f=>f.name),options};}}
 assert.equal(installImportedFolderRendering(Directory,()=>translateImportedFolders(data,bindings)),true);
 assert.equal(installImportedFolderRendering(Directory,()=>assert.fail('duplicate wrapper')),false);
 const app=new Directory();assert.deepEqual((await app._prepareContext({})).names,['Imported','Заклинания','Школа','Карьеры']);
 data.folders[1]=folder('s','Spells','w');assert.equal((await app._prepareContext({})).names[1],'Заклинания');
});
