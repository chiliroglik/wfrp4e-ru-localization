import {installNativePreparationCompatibility} from './native-preparation-compat.mjs';
function install(){
 const report=installNativePreparationCompatibility({ActorClass:CONFIG.Actor.documentClass,itemModels:CONFIG.Item.dataModels,world:()=>({actors:game.actors,scenes:game.scenes}),language:()=>game.i18n.lang});
 const module=game.modules.get('wfrp4e-ru-overlay');if(module)module.nativePreparationCompatibilityReport=report;
}
Hooks.once('init',install);
Hooks.once('setup',install);