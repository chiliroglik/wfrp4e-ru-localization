// Native adventure links use gc/ss/bp; the system parser expects localized units.
// Normalize only those unit tokens; amounts and all transaction rules stay native.
export function normalizeNativeMoneyUnits(value,localize){
 if(typeof value!=='string')return value;
 const keys={gc:'GC',ss:'SS',bp:'BP'};
 return value.replace(/(\d+)(\s?)(\p{L}+)/gu,(token,amount,space,unit)=>{
  const key=keys[unit.toLowerCase()];if(!key)return token;
  const translated=localize('MARKET.Abbrev.'+key);
  return translated&&translated!=='MARKET.Abbrev.'+key?amount+space+translated:token;
 });
}
const STAMP=Symbol.for('wfrp4e-ru-overlay.nativeMoneyUnits.v1');
export function installNativeMoneyCompatibility(market,{language,localize}){
 if(!market||market[STAMP]||typeof market.parseMoneyTransactionString!=='function')return false;
 const original=market.parseMoneyTransactionString;
 market.parseMoneyTransactionString=function(value,...args){
  return original.call(this,language()==='ru'?normalizeNativeMoneyUnits(value,localize):value,...args);
 };
 Object.defineProperty(market,STAMP,{value:true});return true;
}
if(typeof Hooks!=='undefined')Hooks.once('ready',()=>{
 installNativeMoneyCompatibility(game.wfrp4e?.market,{language:()=>game.i18n.lang,localize:key=>game.i18n.localize(key)});
});
