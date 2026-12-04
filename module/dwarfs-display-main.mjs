import {translateDwarfsSystem,translateDwarfsChildren,translateDwarfsField} from './dwarfs-display-translation.mjs';
Hooks.once('init',()=>game.babele.registerConverters({ruOverlayDwarfsSystem:{translate:translateDwarfsSystem},ruOverlayDwarfsChildren:{translate:translateDwarfsChildren},ruOverlayDwarfsField:{translate:translateDwarfsField}}));

import {displayScriptHash} from './display-script-hash.mjs';
import {createRuneUsageAlias} from './dwarfs-rune-skill.mjs';
Hooks.once('ready',async()=>{
 if(game.i18n.lang!=='ru'||!game.modules.get('wfrp4e-dwarfs')?.active)return;
 const model=CONFIG.Item.dataModels['wfrp4e-dwarfs.rune'];
 const original=model?.prototype?._performUsage;
 const binding=await(await fetch('modules/wfrp4e-ru-overlay/data/dwarfs-compatibility.json')).json();
 if(typeof original!=='function'||!binding.allowedMethodHashes.includes(displayScriptHash(original.toString())))return;
 model.prototype._performUsage=createRuneUsageAlias(original,binding);
});
