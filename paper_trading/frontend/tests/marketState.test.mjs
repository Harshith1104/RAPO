import test from 'node:test';
import assert from 'node:assert/strict';
import {mergeQuotes,reconcileAccount,markAccount} from '../src/marketState.ts';
const now=Date.now();const q={symbol:'RELIANCE',isin:'INE002A01018',price_paise:12345,source_type:'DEMO_SYNTHETIC',market_timestamp:new Date(now).toISOString(),receive_timestamp:new Date(now).toISOString(),sequence:1};
test('stream reducer accepts correct source and chronological order',()=>{
 const x=mergeQuotes('SYNTHETIC_STREAM',{}, {RELIANCE:q},now);assert.equal(x.RELIANCE.price_paise,12345);
 const older={...q,market_timestamp:new Date(now-1).toISOString(),price_paise:10000};assert.equal(mergeQuotes('SYNTHETIC_STREAM',x,{RELIANCE:older},now).RELIANCE.price_paise,12345);
});
test('synthetic/authorized/historical quote maps are never interchangeable',()=>{
 assert.deepEqual(mergeQuotes('AUTHORIZED_LIVE',{}, {RELIANCE:q},now),{});
 assert.deepEqual(mergeQuotes('HISTORICAL_RESEARCH',{}, {RELIANCE:q},now),{});
 const actual={...q,source_type:'LIVE_OR_DELAYED_AUTHORIZED'};
 assert.deepEqual(mergeQuotes('SYNTHETIC_STREAM',{}, {RELIANCE:actual},now),{});
 assert.equal(mergeQuotes('AUTHORIZED_LIVE',{}, {RELIANCE:actual},now).RELIANCE.price_paise,12345);
});
for(const patch of [{symbol:'TCS'},{price_paise:NaN},{price_paise:0},{price_paise:12.5},{market_timestamp:'bad'},{market_timestamp:new Date(now+5000).toISOString()}])test('malformed quote ignored '+JSON.stringify(patch),()=>{
 assert.deepEqual(mergeQuotes('SYNTHETIC_STREAM',{}, {RELIANCE:{...q,...patch}},now),{});
});
test('late stream frames cannot roll back cash after settlement',()=>{
 const settled={revision:10,cash_paise:90000},old={revision:5,cash_paise:100000};
 assert.equal(reconcileAccount(settled,old).cash_paise,90000);
 assert.equal(reconcileAccount(settled,{revision:11,cash_paise:89000}).cash_paise,89000);
});
test('marks expire without losing cash or fabricating portfolio accuracy',()=>{
 const a={initialized:true,cash_paise:100000,initial_paise:120000,positions:[{symbol:'RELIANCE',quantity:2,cost_paise:20000}]};
 const fresh=markAccount(a,{RELIANCE:q},'SYNTHETIC_STREAM',now);assert.equal(fresh.valuation_paise,124690);assert.equal(fresh.total_pnl_paise,4690);
 const stale=markAccount(a,{RELIANCE:q},'SYNTHETIC_STREAM',now+30001);assert.equal(stale.valuation_paise,null);assert.equal(stale.total_pnl_paise,null);assert.equal(stale.cash_paise,100000);
});
test('mode changes cannot briefly display synthetic balances as authorized',()=>{
 assert.equal(markAccount({initialized:true,cash_paise:999}, {},'AUTHORIZED_LIVE',now),null);
 assert.equal(markAccount({initialized:true,cash_paise:999}, {},'HISTORICAL_RESEARCH',now),null);
});
