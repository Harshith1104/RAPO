import type {Account,Quote} from './api';
export type Mode='SYNTHETIC_STREAM'|'AUTHORIZED_LIVE'|'HISTORICAL_RESEARCH';
export type StreamQuote=Quote&{sequence:number;generation?:string;change_pct?:number;change_paise?:number;reference_paise?:number;previous_close_paise?:number|null;market_state?:string;change_basis?:string};
export function streamSnapshot(mode:Mode,previous:Record<string,StreamQuote>,incoming:Record<string,StreamQuote>,generation:string|undefined,now=Date.now()){
 // Authorized frames are complete snapshots, not deltas. In particular an
 // empty new upstream generation must never retain the old session's quote.
 if(mode!=='AUTHORIZED_LIVE')return mergeQuotes(mode,previous,incoming,now);
 if(!generation)return {};
 return mergeQuotes(mode,{},Object.fromEntries(Object.entries(incoming).filter(([,q])=>q.generation===generation)),now);
}
export function mergeQuotes(mode:Mode,previous:Record<string,StreamQuote>,incoming:Record<string,StreamQuote>,now=Date.now()){
 const next={...previous};
 for(const [symbol,q] of Object.entries(incoming)){
  if(q.symbol!==symbol||!Number.isSafeInteger(q.price_paise)||q.price_paise<=0)continue;
  if(mode==='HISTORICAL_RESEARCH'||(mode==='SYNTHETIC_STREAM'?q.source_type!=='DEMO_SYNTHETIC':q.source_type!=='LIVE_OR_DELAYED_AUTHORIZED'))continue;
  const stamp=Date.parse(q.market_timestamp),old=next[symbol];
  if(!Number.isFinite(stamp)||stamp>now+2000||(old&&stamp<Date.parse(old.market_timestamp)))continue;
  next[symbol]=q;
 }
 return next;
}
export function reconcileAccount(current:Account|null,incoming:Account):Account{
 return current&&(incoming.revision??0)<(current.revision??0)?current:incoming;
}
export function markAccount(account:Account|null,quotes:Record<string,StreamQuote>,mode:Mode,now:number):Account|null{
 if(mode==='HISTORICAL_RESEARCH')return null;
 if(mode==='AUTHORIZED_LIVE'&&!account?.label?.startsWith('AUTHORIZED_QUOTE_'))return null;
 if(!account?.initialized)return account;
 let valid=true,total=0,unrealized=0;
 const positions=account.positions.map(p=>{
  const q=quotes[p.symbol],age=q?now-Date.parse(q.market_timestamp):Infinity;
  const fresh=!!q&&(mode==='SYNTHETIC_STREAM'?q.source_type==='DEMO_SYNTHETIC':q.source_type==='LIVE_OR_DELAYED_AUTHORIZED'&&q.eligible_for_paper===true)&&age>=0&&age<=30000;
  if(!fresh)valid=false;
  const value=fresh?q.price_paise*p.quantity:null,pnl=value===null?null:value-p.cost_paise;
  if(value!==null){total+=value;unrealized+=pnl!}
  return {...p,mark_paise:fresh?q.price_paise:null,market_value_paise:value,unrealized_paise:pnl,mark_status:fresh?(mode==='SYNTHETIC_STREAM'?'FRESH_SYNTHETIC':'FRESH_AUTHORIZED_LTPC'):'UNAVAILABLE_OR_STALE'};
 });
 return {...account,positions,valuation_paise:valid?account.cash_paise+total:null,unrealized_paise:valid?unrealized:null,total_pnl_paise:valid?account.cash_paise+total-account.initial_paise:null};
}
