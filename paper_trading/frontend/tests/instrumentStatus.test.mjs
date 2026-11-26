import test from 'node:test';
import assert from 'node:assert/strict';
import {quoteState} from '../src/instrumentStatus.ts';
import {streamSnapshot} from '../src/marketState.ts';
const now=Date.now();
const quote={id:'fixture-only',symbol:'ADANIPORTS',isin:'INE742F01042',price_paise:12345,market_timestamp:new Date(now).toISOString(),receive_timestamp:new Date(now).toISOString(),eligible_for_paper:true,source_type:'LIVE_OR_DELAYED_AUTHORIZED'};
const status={state:'FRESH_QUOTE',reason:'Verified fixture',current_identity:{isin:quote.isin}};
test('global CONNECTED is never a per-instrument price or eligibility claim',()=>{
 const s=quoteState('AUTHORIZED_LIVE',undefined,undefined,'CONNECTED',now);assert.equal(s.fresh,false);assert.equal(s.label,'Checking instrument');
 assert.equal(quoteState('AUTHORIZED_LIVE',undefined,status,'CONNECTED',now).fresh,false);
});
for(const state of ['INSTRUMENT_UNAVAILABLE','WAITING_FIRST_SNAPSHOT','FEED_ERROR','MAPPING_VERIFIED'])test('explicit unavailable state '+state,()=>{
 const s=quoteState('AUTHORIZED_LIVE',undefined,{...status,state,reason:'Exact blocker'},'CONNECTED',now);assert.equal(s.fresh,false);assert.equal(s.reason,'Exact blocker');
});
test('freshness requires actual quote, matching eligible state and valid times',()=>{
 assert.equal(quoteState('AUTHORIZED_LIVE',quote,status,'CONNECTED',now).fresh,true);
 for(const patch of [{market_timestamp:'bad'},{receive_timestamp:'bad'},{market_timestamp:new Date(now-30001).toISOString()},{receive_timestamp:new Date(now+1).toISOString()},{eligible_for_paper:false}])assert.equal(quoteState('AUTHORIZED_LIVE',{...quote,...patch},status,'CONNECTED',now).fresh,false);
});
test('closed market, disconnect and connecting override retained green state',()=>{
 assert.match(quoteState('AUTHORIZED_LIVE',quote,{...status,state:'MARKET_CLOSED'},'CONNECTED',now+31000).label,/Market closed/);
 for(const connection of ['DISCONNECTED · reconnecting','CONNECTING','RECONNECTING','PAUSED'])assert.equal(quoteState('AUTHORIZED_LIVE',quote,status,connection,now).fresh,false);
});
test('historical mode is read-only and synthetic is explicitly not NSE data',()=>{
 assert.equal(quoteState('HISTORICAL_RESEARCH',quote,status,'CONNECTED',now).fresh,false);
 assert.match(quoteState('SYNTHETIC_STREAM',quote,status,'CONNECTED',now).reason,/Not NSE market data/);
});
test('new upstream generation cannot retain or revive old-session quotes',()=>{
 const old={...quote,generation:'old-session'};
 assert.deepEqual(streamSnapshot('AUTHORIZED_LIVE',{ADANIPORTS:old},{},'new-session',now),{});
 assert.deepEqual(streamSnapshot('AUTHORIZED_LIVE',{ADANIPORTS:old},{ADANIPORTS:old},'new-session',now),{});
 const next={...quote,generation:'new-session'};
 assert.equal(streamSnapshot('AUTHORIZED_LIVE',{ADANIPORTS:old},{ADANIPORTS:next},'new-session',now).ADANIPORTS,next);
 assert.deepEqual(streamSnapshot('AUTHORIZED_LIVE',{ADANIPORTS:old},{ADANIPORTS:old},undefined,now),{});
});
test('synthetic incremental snapshots preserve their separate demonstration semantics',()=>{
 const demo={...quote,source_type:'DEMO_SYNTHETIC'};
 assert.equal(streamSnapshot('SYNTHETIC_STREAM',{ADANIPORTS:demo},{},undefined,now).ADANIPORTS,demo);
});
