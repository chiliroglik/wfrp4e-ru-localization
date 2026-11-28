import {translateBoundCompendiumFolders,translateImportedFolders,installImportedFolderRendering} from './imported-folder-display.mjs';
const ID='wfrp4e-ru-overlay';let bindings;
function apply(pack){
 if(!bindings||game.i18n.lang!=='ru')return;
 let native=0;
 if(pack?.collection)native+=translateBoundCompendiumFolders(pack,bindings);
 else for(const collection of Object.keys(bindings.collections))native+=translateBoundCompendiumFolders(game.packs.get(collection),bindings);
 const world=translateImportedFolders({folders:game.folders,documents:[...game.items,...game.actors,...game.journal,...game.tables,...game.scenes]},bindings);
 game.modules.get(ID).importedFolderDisplayReport={active:true,nativeFolders:native,worldFolders:world,memoryOnly:true};
}
Hooks.once('ready',async()=>{
 bindings=await(await fetch('/modules/'+ID+'/data/eis-folders.json')).json();
 installImportedFolderRendering(foundry.applications.sidebar.apps.Compendium,apply);
 for(const name of ['ItemDirectory','ActorDirectory','JournalDirectory','RollTableDirectory','SceneDirectory'])installImportedFolderRendering(foundry.applications.sidebar.tabs[name],apply);
 apply();ui.items?.render({force:false});
});
for(const hook of ['babele.ready','babele.reinitialized','createFolder','updateFolder','deleteFolder',...['Item','Actor','JournalEntry','RollTable','Scene'].flatMap(type=>['create','update','delete'].map(action=>action+type))])Hooks.on(hook,()=>apply());
