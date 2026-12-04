const collection='wfrp4e-up-in-arms.journals';
export function isUiaJournal(document){
 if(!document)return false;
 const journal=document.documentName==='JournalEntryPage'?document.parent:document;
 if(journal?.pack===collection)return true;
 const uuid=journal?._stats?.compendiumSource??journal?._source?._stats?.compendiumSource??journal?.flags?.core?.sourceId;
 return typeof uuid==='string'&&uuid.startsWith('Compendium.'+collection+'.');
}
export function applyUiaJournalPresentation(app,element){
 const root=element?.classList?element:element?.[0];if(!root?.classList||!isUiaJournal(app?.document??app?.object))return false;
 root.classList.add('ru-uia-journal');
 for(const table of root.querySelectorAll?.('.journal-entry-content table')??[]){
  for(const existing of table.querySelectorAll(':scope > colgroup:not([data-uia-layout])'))existing.remove();
  if(table.querySelector('colgroup[data-uia-layout]'))continue;
  const cells=[...(table.rows?.[0]?.cells??[])];if(!cells.length)continue;
  const page=table.closest('[data-page-id]')?.dataset.pageId;
  const weights=page==='yrcsSoOa7qmSQxBG'&&cells.length===3?[22,20,58]:cells.map(c=>parseFloat(c.style.width)||1),sum=weights.reduce((a,b)=>a+b,0);
  const group=table.ownerDocument.createElement('colgroup');group.dataset.uiaLayout='1';
  for(const weight of weights){const col=table.ownerDocument.createElement('col');col.style.width=(100*weight/sum)+'%';group.append(col);}
  table.prepend(group);
 }
 return true;
}
