import type {Account} from './api';
import type {RapoLiveQuote} from './useRapoLiveFeed';

export function deriveRapoValuation(account:Account|null,quotes:Record<string,RapoLiveQuote>,marketState:string,now=Date.now()):Account|null{
 if(!account)return null;
 if(!account.initialized)return {...account,valuation_paise:null,current_market_value_paise:null,
  unrealized_paise:null,total_pnl_paise:null,valuation_status:'UNINITIALIZED',valuation_as_of:null,missing_marks:[]};
 const closed=marketState==='CLOSED';
 const positions=account.positions.map(position=>{
  const quote=quotes[position.symbol];const stamp=quote?Date.parse(quote.last_trade_at):NaN;
  const age=(now-stamp)/1000;const identity=quote?.instrument_key.startsWith('NSE_EQ|')===true;
  const fresh=identity&&Number.isSafeInteger(quote.price_paise)&&quote.price_paise>0&&age>=0&&(closed||age<=180);
  const value=fresh?position.quantity*quote.price_paise:null;
  return {...position,mark_paise:fresh?quote.price_paise:null,market_value_paise:value,
   unrealized_paise:value===null?null:value-position.cost_paise,
   mark_status:fresh?(closed?'LAST_UPSTOX_TRADE':'LIVE_UPSTOX'):'MISSING_OR_STALE_QUOTE'};
 });
 const missing=positions.filter(position=>position.market_value_paise===null).map(position=>position.symbol);
 const complete=missing.length===0;
 const marketValue=complete?positions.reduce((total,position)=>total+(position.market_value_paise??0),0):null;
 const unrealized=complete?positions.reduce((total,position)=>total+(position.unrealized_paise??0),0):null;
 const asOf=complete&&positions.length?new Date(Math.min(...positions.map(position=>Date.parse(quotes[position.symbol].last_trade_at)))).toISOString():null;
 const valuation=marketValue===null?null:account.cash_paise+marketValue;
 return {...account,positions,current_market_value_paise:marketValue,valuation_paise:valuation,
  unrealized_paise:unrealized,total_pnl_paise:valuation===null?null:valuation-account.initial_paise,
  valuation_status:complete?(marketState==='OPEN'?'COMPLETE_LIVE':closed?'COMPLETE_LAST_TRADE':'COMPLETE_RECENT_UNCONFIRMED'):'INCOMPLETE_MARKS',
  valuation_as_of:asOf,missing_marks:missing};
}
