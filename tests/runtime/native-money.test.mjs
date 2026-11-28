import test from 'node:test';
import assert from 'node:assert/strict';
import {normalizeNativeMoneyUnits,installNativeMoneyCompatibility} from '../../module/native-money-compat.mjs';
const names={'MARKET.Abbrev.GC':'КР','MARKET.Abbrev.SS':'ш','MARKET.Abbrev.BP':'п'};
const localize=k=>names[k]??k;
test('Native adventure payment and reward amounts normalize without changing amounts',()=>{
 assert.equal(normalizeNativeMoneyUnits('2gc',localize),'2КР');
 assert.equal(normalizeNativeMoneyUnits('60gc',localize),'60КР');
 assert.equal(normalizeNativeMoneyUnits('3GC2bp',localize),'3КР2п');
 assert.equal(normalizeNativeMoneyUnits('2ss12bp4gc',localize),'2ш12п4КР');
 assert.equal(normalizeNativeMoneyUnits('2 КР 12п',localize),'2 КР 12п');
 assert.equal(normalizeNativeMoneyUnits('2xyz',localize),'2xyz');
 assert.equal(normalizeNativeMoneyUnits(null,localize),null);
 assert.equal(normalizeNativeMoneyUnits('2gc',k=>k),'2gc');
});
test('Compatibility keeps the native parser, receiver, extra arguments and other languages',()=>{
 let lang='ru';const calls=[];
 const market={parseMoneyTransactionString(value,...args){calls.push({value,args,receiver:this});return {native:value};}};
 assert.equal(installNativeMoneyCompatibility(market,{language:()=>lang,localize}),true);
 assert.equal(installNativeMoneyCompatibility(market,{language:()=>lang,localize}),false);
 assert.deepEqual(market.parseMoneyTransactionString('2gc','extra'),{native:'2КР'});
 assert.equal(calls[0].receiver,market);assert.deepEqual(calls[0].args,['extra']);
 lang='en';assert.deepEqual(market.parseMoneyTransactionString('2gc'),{native:'2gc'});
});
