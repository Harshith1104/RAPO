import test from 'node:test';
import assert from 'node:assert/strict';
import {orderFlow} from '../src/orderFlow.ts';
import {markAccount,mergeQuotes} from '../src/marketState.ts';
const now=Date.parse('2026-10-23T06:00:00Z');
const account={label:'AUTHORIZED_QUOTE_FORWARD_PAPER_PNL_NOT_EXCHANGE_EXECUTION',initialized:true,epoch:1,fee_bps:10,initial_paise:1000000,cash_paise:900000,available_paise:900000,positions:[{symbol:'RELIANCE',quantity:5,cost_paise:100000}]};
const quote={id:'server-id',symbol:'RELIANCE',isin:'INE002A01018',source_type:'LIVE_OR_DELAYED_AUTHORIZED',eligible_for_demo:false,eligible_for_paper:true,price_paise:20000,market_timestamp:new Date(now).toISOString(),receive_timestamp:new Date(now).toISOString(),market_state:'MARKET_OPEN'};
const input={authorized:true,account,quote,symbol:'RELIANCE',isin:quote.isin,side:'BUY',quantity:5,acknowledged:true,busy:false,pending:false,now};
test('authorized acknowledged fresh paper reference enables exact fee preview',()=>{
 const r=orderFlow(input);assert.equal(r.canSubmit,true);assert.equal(r.cashRequired,100100);
});
test('authorized contract remains explicit and cannot grant synthetic eligibility',()=>{
 assert.equal(orderFlow({...input,acknowledged:false}).canSubmit,false);
 assert.equal(orderFlow({...input,authorized:false}).canSubmit,false);
});
for(const patch of [{eligible_for_paper:false,market_state:'MARKET_CLOSED'},{source_type:'DEMO_SYNTHETIC'},{source_type:'HISTORICAL_EXPLORATORY'},{receive_timestamp:'bad'},{market_timestamp:new Date(now-31000).toISOString()},{market_timestamp:new Date(now+1000).toISOString()}])test('invalid provider reference blocks '+JSON.stringify(patch),()=>{
 assert.equal(orderFlow({...input,quote:{...quote,...patch}}).canSubmit,false);
});
test('missing provider source gives no-fallback explanation',()=>{
 const r=orderFlow({...input,quote:null});assert.equal(r.notional,null);assert.match(r.reasons.join(),/no synthetic fallback/);
});
test('authorized valuations require a segregated account label and valid source',()=>{
 assert.equal(markAccount({...account,label:'SYNTHETIC'}, {RELIANCE:quote},'AUTHORIZED_LIVE',now),null);
 const a=markAccount(account,{RELIANCE:quote},'AUTHORIZED_LIVE',now);assert.equal(a.valuation_paise,1000000);
 assert.equal(markAccount(account,{RELIANCE:{...quote,source_type:'DEMO_SYNTHETIC'}},'AUTHORIZED_LIVE',now).valuation_paise,null);
 assert.equal(markAccount(account,{RELIANCE:quote},'AUTHORIZED_LIVE',now+31000).valuation_paise,null);
});
test('authorized funds and holdings remain enforced',()=>{
 assert.equal(orderFlow({...input,quantity:1000}).canSubmit,false);
 assert.equal(orderFlow({...input,side:'SELL',quantity:6}).canSubmit,false);
 assert.equal(orderFlow({...input,side:'SELL',quantity:2}).canSubmit,true);
});
test('late synthetic frames cannot contaminate provider quote store',()=>{
 assert.deepEqual(mergeQuotes('AUTHORIZED_LIVE',{}, {RELIANCE:{...quote,source_type:'DEMO_SYNTHETIC'}},now),{});
});
