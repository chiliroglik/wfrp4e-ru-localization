import {translateTribesChildren,translateTribesField} from './tribes-display-translation.mjs';
Hooks.once('init',()=>game.babele.registerConverters({ruOverlayTribesChildren:{translate:translateTribesChildren},ruOverlayTribesField:{translate:translateTribesField}}));
