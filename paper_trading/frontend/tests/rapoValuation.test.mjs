import test from 'node:test';
import assert from 'node:assert/strict';
import {deriveRapoValuation} from '../src/rapoValuation.ts';

const now=Date.parse('2026-12-14T05:00:00Z');
const account={initialized:true,initial_paise:1_000_000,cash_paise:120_000,reserved_paise:20_000,available_paise:100_000,fee_bps:10,epoch:3,
 positions:[{symbol:'APOLLOHOSP',quantity:50,cost_paise:700_000,mark_paise:null,market_value_paise:null,unrealized_paise:null,mark_status:'Close unavailable'},
  {symbol:'INFY',quantity:2,cost_paise:30_000,mark_paise:null,market_value_paise:null,unrealized_paise:null,mark_status:'Close unavailable'}],
 valuation_paise:null,realized_net_fees_paise:0,unrealized_paise:null,total_pnl_paise:null};
const quote=(symbol,price_paise,isin='INE437A01024',last_trade_at=new Date(now).toISOString())=>({symbol,price_paise,instrument_key:`NSE_EQ|${isin}`,last_trade_at,price:price_paise/100,provider_timestamp:last_trade_at,freshness:'LIVE',age_seconds:0,market_state:'OPEN'});

test('saved holdings value from integer paise without modifying the source account',()=>{
 const result=deriveRapoValuation(account,{APOLLOHOSP:quote('APOLLOHOSP',15_000),INFY:quote('INFY',20_000,'INE009A01021')},'OPEN',now);
 assert.equal(result.current_market_value_paise,790_000);
 assert.equal(result.valuation_paise,910_000);
 assert.equal(result.unrealized_paise,60_000);
 assert.equal(result.total_pnl_paise,-90_000);
 assert.equal(result.valuation_status,'COMPLETE_LIVE');
 assert.equal(result.valuation_as_of,new Date(now).toISOString());
 assert.equal(account.positions[0].mark_paise,null);
});

test('every missing or stale holding stays listed and makes valuation incomplete',()=>{
 const data=deriveRapoValuation(account,{APOLLOHOSP:quote('APOLLOHOSP',15_000)},'OPEN',now);
 assert.equal(data.valuation_paise,null);
 assert.deepEqual(data.missing_marks,['INFY']);
 assert.equal(data.positions[0].market_value_paise,750_000);
 assert.equal(data.positions[1].mark_status,'MISSING_OR_STALE_QUOTE');
 const stale=quote('INFY',20_000,'INE009A01021',new Date(now-181_000).toISOString());
 assert.deepEqual(deriveRapoValuation(account,{APOLLOHOSP:quote('APOLLOHOSP',15_000),INFY:stale},'OPEN',now).missing_marks,['INFY']);
});

test('closed market uses last valid trade with timestamp and no synthetic mark',()=>{
 const old=quote('APOLLOHOSP',15_000,'INE437A01024',new Date(now-3*86400_000).toISOString());
 const data=deriveRapoValuation({...account,positions:account.positions.slice(0,1)},{APOLLOHOSP:old},'CLOSED',now);
 assert.equal(data.valuation_paise,870_000);
 assert.equal(data.positions[0].mark_status,'LAST_UPSTOX_TRADE');
 assert.equal(data.valuation_as_of,old.last_trade_at);
});

test('uninitialized saved account stays unavailable instead of inventing capital',()=>{
 const data=deriveRapoValuation({initialized:false,initial_paise:0,available_paise:0,positions:[],valuation_paise:null},{},'OPEN',now);
 assert.equal(data.valuation_status,'UNINITIALIZED');
 assert.equal(data.valuation_paise,null);
 assert.equal(data.current_market_value_paise,null);
});
