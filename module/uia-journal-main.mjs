import {applyUiaJournalPresentation} from './uia-journal-presentation.mjs';
Hooks.on('renderJournalEntrySheet',applyUiaJournalPresentation);
Hooks.on('renderApplicationV2',(app,element)=>{if(/JournalEntrySheet/.test(app.constructor.name))applyUiaJournalPresentation(app,element);});

// A running Foundry server may retain the previous manifest's style list.
// Load this scoped stylesheet on client refresh without requiring a server restart.
const styleUrl=new URL('./uia-journal.css',import.meta.url).href;
if(![...document.querySelectorAll('link[rel=stylesheet]')].some(link=>link.href.split('?')[0]===styleUrl)){
 const link=document.createElement('link');link.rel='stylesheet';link.href=styleUrl;document.head.append(link);
}
