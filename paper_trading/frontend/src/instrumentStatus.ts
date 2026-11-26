import type {Mode,StreamQuote} from './marketState';
export type CurrentIdentity={symbol:string;trading_symbol:string;isin:string;instrument_key:string;name?:string;exchange:string;segment:string};
export type InstrumentStatus={symbol:string;state:string;reason:string;mapping_status:string;current_identity:CurrentIdentity|null;identity_relationship?:string;subscription_requested:boolean;provider_snapshot_received:boolean;eligible_for_paper:boolean;market_state:string;market_timestamp:string|null;provider_timestamp:string|null;receive_timestamp:string|null;metrics?:{received_frames?:number;price_changes?:number}};
const labels:Record<string,string>={MAPPING_VERIFIED:'Mapping verified',CONNECTING:'Connecting',RECONNECTING:'Reconnecting',WAITING_FIRST_SNAPSHOT:'Waiting for first snapshot',QUOTE_RECEIVED:'Quote received · not eligible',FRESH_QUOTE:'Fresh quote',STALE_QUOTE:'Stale quote',MARKET_CLOSED:'Market closed · last trade',DISCONNECTED:'Disconnected',INSTRUMENT_UNAVAILABLE:'Instrument unavailable',FEED_ERROR:'Feed error'};
export function quoteState(mode:Mode,quote:StreamQuote|undefined,state:InstrumentStatus|undefined,connection:string,now:number){
 if(mode==='HISTORICAL_RESEARCH')return {label:'Historical research',reason:'Read-only archive; no current execution reference.',fresh:false};
 if(mode==='SYNTHETIC_STREAM')return {label:quote?'Synthetic demonstration':'Waiting for synthetic quote',reason:'Independent demo prices. Not NSE market data.',fresh:!!quote&&now-Date.parse(quote.market_timestamp)<=30000&&now>=Date.parse(quote.market_timestamp)};
 if(connection.includes('DISCONNECTED')||connection==='PAUSED')return {label:'Disconnected',reason:'Browser stream disconnected or paused. Retained prices cannot authorize orders.',fresh:false};
 if(connection==='CONNECTING'||connection==='RECONNECTING')return {label:connection==='CONNECTING'?'Connecting':'Reconnecting',reason:'Waiting for the browser stream. A retained instrument status is not a fresh quote.',fresh:false};
 if(state?.state==='MARKET_CLOSED')return {label:labels.MARKET_CLOSED,reason:state.reason,fresh:false};
 if(!quote&&state?.state==='FRESH_QUOTE')return {label:'Waiting for valid quote',reason:'Provider status does not substitute for a valid instrument quote in this browser.',fresh:false};
 if(quote&&[quote.market_timestamp,quote.receive_timestamp].some(t=>!Number.isFinite(Date.parse(t))||now-Date.parse(t)>30000||now<Date.parse(t)))return {label:'Stale quote',reason:'Actual trade or receipt time is outside the permitted freshness window.',fresh:false};
 if(!state)return {label:'Checking instrument',reason:'Waiting for current identity and subscription status. Global connectivity is not a quote.',fresh:false};
 if(state.state==='FRESH_QUOTE'&&quote?.eligible_for_paper!==true)return {label:labels.QUOTE_RECEIVED,reason:'Received reference is not paper-eligible; wait for a valid continuous-session quote.',fresh:false};
 return {label:labels[state.state]??'Quote unavailable',reason:state.reason,fresh:state.state==='FRESH_QUOTE'&&!!quote&&quote.eligible_for_paper===true};
}
