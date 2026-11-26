import test from 'node:test';
import assert from 'node:assert/strict';
import {orderFlow} from '../src/orderFlow.ts';

const now=Date.parse('2026-10-22T10:00:00Z');
const account={initialized:true,available_paise:1000000,fee_bps:10,positions:[{symbol:'WIPRO',quantity:3}]};
const quote={symbol:'WIPRO',isin:'INE075A01022',source_type:'DEMO_SYNTHETIC',eligible_for_demo:true,price_paise:12345,
 market_timestamp:new Date(now).toISOString(),receive_timestamp:new Date(now).toISOString()};
const input={account,quote,symbol:'WIPRO',isin:quote.isin,side:'BUY',quantity:3,acknowledged:true,busy:false,pending:false,now};
const run=changes=>orderFlow({...input,...changes});

test('no quote is unavailable, not a misleading zero-price trade',()=>{
 const f=run({quote:null,acknowledged:false});assert.equal(f.canSubmit,false);
 assert.equal(f.notional,null);assert.equal(f.fees,null);assert.equal(f.cashRequired,null);
 assert.ok(f.reasons.some(r=>r.includes('Generate a fresh synthetic quote for WIPRO')));
 assert.ok(f.reasons.some(r=>r.includes('acknowledgment')));
});
test('valid quote gives exact integer amounts and enables acknowledged buy',()=>{
 const f=run({});assert.equal(f.notional,37035);assert.equal(f.fees,38);assert.equal(f.cashRequired,37073);assert.equal(f.canSubmit,true);
});
test('acknowledgment remains required even after quote arrives',()=>{
 const f=run({acknowledged:false});assert.equal(f.canSubmit,false);assert.match(f.reasons.join(),/acknowledgment/);
});
test('uninitialized account explains required setup',()=>{
 const f=run({account:null});assert.equal(f.canSubmit,false);assert.equal(f.fees,null);assert.match(f.reasons.join(),/Initialize/);
});
for(const quantity of [0,-1,1.5,NaN,Infinity,1000001])test(`quantity ${quantity} is rejected with guidance`,()=>{
 const f=run({quantity});assert.equal(f.canSubmit,false);assert.equal(f.notional,null);assert.match(f.reasons.join(),/whole-share/);
});
test('wrong symbol or ISIN never creates a valid preview',()=>{
 for(const patch of [{symbol:'TCS'},{isin:'WRONG'}]){
  const f=run({quote:{...quote,...patch}});assert.equal(f.canSubmit,false);assert.equal(f.notional,null);assert.match(f.reasons.join(),/does not match/);
 }
});
for(const patch of [{price_paise:0},{price_paise:1.5},{source_type:'HISTORICAL_EXPLORATORY'},{source_type:'MANUAL_TEST_QUOTE'},{eligible_for_demo:false}])test('ineligible quote '+JSON.stringify(patch),()=>{
 const f=run({quote:{...quote,...patch}});assert.equal(f.canSubmit,false);assert.match(f.reasons.join(),/not eligible/);
});
test('freshness includes market and receive timestamps, including invalid/future values',()=>{
 for(const patch of [{market_timestamp:new Date(now-30001).toISOString()},{receive_timestamp:new Date(now-31000).toISOString()},
  {market_timestamp:new Date(now+1).toISOString()},{receive_timestamp:'not-a-date'}]){
  assert.equal(run({quote:{...quote,...patch}}).canSubmit,false);
 }
 assert.equal(run({now:now+30000}).canSubmit,true);assert.equal(run({now:now+30001}).canSubmit,false);
});
test('cash checks include fees, zero-fee quotes remain supported',()=>{
 const f=run({account:{...account,available_paise:37035}});assert.equal(f.canSubmit,false);assert.match(f.reasons.join(),/Insufficient available cash/);
 assert.equal(run({account:{...account,available_paise:37035,fee_bps:0}}).canSubmit,true);
});
test('sell net proceeds and naked-short prohibition',()=>{
 const f=run({side:'SELL'});assert.equal(f.canSubmit,true);assert.equal(f.cashRequired,36997);
 const bad=run({side:'SELL',quantity:4});assert.equal(bad.canSubmit,false);assert.match(bad.reasons.join(),/holdings/);
});
test('busy and invalid side do not submit',()=>{
 assert.equal(run({busy:true}).canSubmit,false);assert.equal(run({side:'SHORT'}).canSubmit,false);
});
test('uncertain retries preserve original instruction even after quote expires',()=>{
 const f=run({pending:true,now:now+31000});assert.equal(f.canSubmit,true);assert.match(f.reasons.join(),/same idempotent instruction/);
 assert.equal(run({pending:true,busy:true}).canSubmit,false);
});
