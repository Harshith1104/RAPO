import type {Mode,StreamQuote} from '../marketState';
import {quoteState,type InstrumentStatus} from '../instrumentStatus';
import {Icon,StatusBadge} from './primitives';
import {ist} from './MarketViews';

export function QuoteProvenance({symbol,mode,quote,status,connection,now}:{symbol:string;mode:Mode;quote?:StreamQuote;status?:InstrumentStatus;connection:string;now:number}){
 const view=quoteState(mode,quote,status,connection,now);
 return <section className={'b31-provenance '+(mode==='SYNTHETIC_STREAM'?'demo':'')} aria-label={symbol+' quote provenance'}>
  <div className="b31-provenance-title"><Icon name={mode==='AUTHORIZED_LIVE'?'shield':'info'}/><div><strong>{mode==='AUTHORIZED_LIVE'?'UPSTOX — NSE MARKET DATA':mode==='SYNTHETIC_STREAM'?'SYNTHETIC — DEMONSTRATION':'HISTORICAL RESEARCH DATA'}</strong>{!view.fresh&&<p>{view.reason}</p>}</div><StatusBadge tone={view.fresh?'positive':'caution'}>{view.label}</StatusBadge></div>
  {mode==='AUTHORIZED_LIVE'&&<><details><summary>Identity, subscription &amp; timestamp evidence</summary><div className="b31-evidence"><span><b>Identity</b>{status?.current_identity?'Official NSE_EQ · '+status.current_identity.trading_symbol:'Not yet resolved'}</span><span><b>Subscription</b>{status?.subscription_requested?'Binary LTPC request sent':'Not confirmed requested'}</span><span><b>Delivery</b>{status?.provider_snapshot_received?'Actual observation received':'Waiting for provider evidence'}</span></div>
  <div className="b31-evidence"><span><b>Actual last trade</b>{ist(quote?.market_timestamp)}</span><span><b>Provider message</b>{ist(status?.provider_timestamp??undefined)}</span><span><b>Backend receipt</b>{ist(status?.receive_timestamp??undefined)}</span></div><p>All times IST. Subscription intent is not a provider acknowledgment. Quote/session checks still govern every virtual order.</p></details>
  {status?.identity_relationship?.includes('IDENTITY_CHANGED')&&<p className="b31-identity-warning">Current official ISIN differs from the 2023 research identity. Historical continuity and adjustment comparisons are not established; no historical data was rewritten.</p>}</>}
 </section>;
}
