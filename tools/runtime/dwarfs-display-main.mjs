import {translateDwarfsSystem,translateDwarfsChildren,translateDwarfsField} from './dwarfs-display-translation.mjs';
Hooks.once('init',()=>game.babele.registerConverters({ruOverlayDwarfsSystem:{translate:translateDwarfsSystem},ruOverlayDwarfsChildren:{translate:translateDwarfsChildren},ruOverlayDwarfsField:{translate:translateDwarfsField}}));
