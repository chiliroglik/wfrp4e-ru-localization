// Compatibility only: preserve stored formulas and prevent automatic writes from read-only views.
const ENGLISH_CHARACTERISTICS={ws:'weapon skill',bs:'ballistic skill',s:'strength',t:'toughness',i:'initiative',ag:'agility',dex:'dexterity',int:'intelligence',wp:'willpower',fel:'fellowship'};
export function normalizeEnglishCharacteristicFormula(formula,actor){
 if(typeof formula!=='string'||!actor?.system?.characteristics)return formula;
 let result=formula;
 const labels=Object.entries(ENGLISH_CHARACTERISTICS).flatMap(([key,label])=>[{key,label:label+' bonus',field:'bonus'},{key,label,field:'value'}]).sort((a,b)=>b.label.length-a.label.length);
 for(const {key,label,field}of labels){const value=actor.system.characteristics[key]?.[field];if(typeof value!=='number'||!Number.isFinite(value))continue;const pattern=new RegExp('\\b'+label.split(' ').join('\\s+')+'\\b','gi');result=result.replace(pattern,String(value));}
 return result;
}
export function isPersistedWorldActor(actor,{actors,scenes}={}){
 if(!actor)return false;
 // A synthetic Actor can inherit a world Actor ID while its owning Scene is a compendium or temporary document.
 const token=actor.token;
 for(const start of [actor,token,token?.parent]){
  const visited=new Set();let node=start;
  while(node&&!visited.has(node)){visited.add(node);if(node.pack||node.compendium)return false;node=node.parent;}
 }
 if(token){const scene=token.parent;return !!scene&&scenes?.get?.(scene.id)===scene&&scene.tokens?.get?.(token.id)===token;}
 return !!actor.id&&actors?.get?.(actor.id)===actor;
}
const GUARD=Symbol.for('wfrp4e-ru-overlay.readOnlyPreparation.v1');
const FORMULA=Symbol.for('wfrp4e-ru-overlay.englishSpellFormula.v1');
export function installNativePreparationCompatibility({ActorClass,itemModels,world,language=()=> 'ru'}={}){
 const report={systemEffectsGuard:false,spellFormulaPrototypes:0};
 const proto=ActorClass?.prototype;
 if(proto&&typeof proto.checkSystemEffects==='function'){
  if(!Object.hasOwn(proto,GUARD)){
   const original=proto.checkSystemEffects;
   Object.defineProperty(proto,GUARD,{value:true});
   proto.checkSystemEffects=function(...args){if(!isPersistedWorldActor(this,world()))return Promise.resolve();return original.apply(this,args);};
  }
  report.systemEffectsGuard=true;
 }
 const seen=new Set();
 for(const model of Object.values(itemModels??{})){
  let target=model?.prototype;
  while(target&&!Object.hasOwn(target,'computeSpellDamage'))target=Object.getPrototypeOf(target);
  if(!target||seen.has(target)||typeof target.computeSpellDamage!=='function')continue;seen.add(target);
  if(!Object.hasOwn(target,FORMULA)){
   const original=target.computeSpellDamage;Object.defineProperty(target,FORMULA,{value:true});
   target.computeSpellDamage=function(formula,options,...rest){
    if(language()==='ru')formula=normalizeEnglishCharacteristicFormula(formula,options?.actor??this.parent?.actor);
    return original.call(this,formula,options,...rest);
   };
  }
  report.spellFormulaPrototypes++;
 }
 return report;
}