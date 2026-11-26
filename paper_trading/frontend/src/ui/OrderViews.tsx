import {useEffect,useState} from 'react';
import {AnimatePresence} from 'motion/react';
import {money,type Account} from '../api';
import type {Mode,StreamQuote} from '../marketState';
import type {orderFlow} from '../orderFlow';
import {AccessibleDialog,Icon,StatusBadge} from './primitives';
import {ist} from './MarketViews';

export function useMedia(query:string){
 const [matches,setMatches]=useState(()=>window.matchMedia(query).matches);
 useEffect(()=>{const m=window.matchMedia(query),change=()=>setMatches(m.matches);change();m.addEventListener('change',change);return()=>m.removeEventListener('change',change)},[query]);return matches;
}
type TicketProps={symbol:string;mode:Mode;quote?:StreamQuote;account:Account|null;side:'BUY'|'SELL';quantity:number;ack:boolean;busy:boolean;locked:boolean;flow:ReturnType<typeof orderFlow>;fresh:boolean;now:number;statusLabel?:string;statusReason?:string;onSide:(side:'BUY'|'SELL')=>void;onQuantity:(quantity:number)=>void;onAck:(value:boolean)=>void;onReview:()=>void;onRefresh:()=>void};
export function OrderTicket(p:TicketProps){
 const age=p.quote?Math.max(0,Math.floor((p.now-Date.parse(p.quote.market_timestamp))/1000)):null;
 return <section className="q-order-ticket" aria-label="Virtual order ticket"><div className="mq-section-header"><h2>Paper order</h2><StatusBadge tone={p.mode==='AUTHORIZED_LIVE'?'positive':'caution'}>{p.mode==='AUTHORIZED_LIVE'?'Upstox quote':'Synthetic demo'}</StatusBadge></div><div className="q-segment q-sides" role="group" aria-label="Order side">{(['BUY','SELL'] as const).map(s=><button key={s} aria-pressed={p.side===s} className={p.side===s?'active '+s.toLowerCase():''} disabled={p.locked} onClick={()=>p.onSide(s)}>{s}</button>)}</div>
  <div className="mq-ticket-symbol"><strong>{p.symbol}</strong><small>Whole shares · virtual execution</small></div><p className="q-muted">{p.fresh?(p.mode==='AUTHORIZED_LIVE'?'Fresh provider-issued reference':'Fresh server-issued demo quote'):'Waiting for a valid reference'}</p>
  {p.statusLabel&&<p className="b31-ticket-status"><strong>{p.statusLabel}</strong>{!p.fresh&&<span>{p.statusReason}</span>}</p>}
  <label className="mq-quantity-label" htmlFor="order-quantity">Quantity <span>Shares</span></label><input id="order-quantity" name="order-quantity" type="number" inputMode="numeric" min="1" max="1000000" value={p.quantity} disabled={p.locked} onChange={e=>p.onQuantity(Number(e.target.value))} aria-describedby="order-guidance"/>
  <div className="q-order-estimate"><span>Quote price</span><b>{money(p.quote?.price_paise)}</b><span>Notional</span><b>{money(p.flow.notional)}</b><span>Estimated fees</span><b>{money(p.flow.fees)}</b><span className="mq-estimate-total">{p.side==='BUY'?'Cash required':'Net proceeds'}</span><b className="mq-estimate-total">{money(p.flow.cashRequired)}</b><span>Available cash</span><b>{money(p.account?.available_paise)}</b><span>Shares held</span><b>{p.account?.positions.find(x=>x.symbol===p.symbol)?.quantity??0}</b></div>
  <div className="mq-ticket-freshness"><span><span className={'mq-dot '+(p.fresh?'positive':'caution')}/>{age==null?'No quote':`Last trade ${age}s ago`}</span><small>{p.quote?.market_state??'Unknown session'}</small></div>
  {!p.fresh&&p.mode==='SYNTHETIC_STREAM'&&<button className="q-secondary" onClick={p.onRefresh}>Refresh Quote</button>}
  <label className="q-check"><input id="order-ack" type="checkbox" checked={p.ack} onChange={e=>p.onAck(e.target.checked)}/><span>{p.mode==='AUTHORIZED_LIVE'?'I accept LTP-based virtual fills, not exchange execution or guaranteed liquidity.':'I approve synthetic demo conditions; these are not real NSE fills.'}</span></label>
  <div id="order-guidance" className="q-reasons" role="status">{p.mode==='HISTORICAL_RESEARCH'?<p>Historical data is read-only and cannot fill current orders.</p>:p.flow.reasons.map(r=><p key={r}>{r}</p>)}</div>
  <button className={'q-primary q-submit '+p.side.toLowerCase()} disabled={!p.flow.canSubmit||p.mode==='HISTORICAL_RESEARCH'} onClick={p.onReview}>{p.busy?'Working…':`Review ${p.side}`}<Icon name="arrow"/></button><p className="q-fine">{p.mode==='AUTHORIZED_LIVE'?'Accepted LTP reference only.':'Immediate full synthetic fill.'} No modeled spread, slippage, queue, liquidity or taxes. No real order is sent.</p>
 </section>;
}
export function OrderSheet({children,onClose}:{children:React.ReactNode;onClose:()=>void}){
 return <AccessibleDialog className="mq-order-sheet" labelledBy="sheet-title" onCancel={onClose}><div className="mq-sheet-handle"/><div className="mq-row mq-sheet-header"><h2 id="sheet-title">Virtual trading ticket</h2><button aria-label="Close trading ticket" onClick={onClose}><Icon name="close"/></button></div>{children}</AccessibleDialog>;
}
export type Review={quote:StreamQuote;quantity:number;side:'BUY'|'SELL';epoch:number};
export function OrderConfirmation(p:{review:Review;mode:Mode;reviewAck:boolean;onAck:(value:boolean)=>void;busy:boolean;pending:boolean;changed:boolean;expired:boolean;fresh:boolean;error:string;feesBps:number;onUpdate:()=>void;onCancel:()=>void;onPlace:()=>void}){
 const r=p.review;
 return <AccessibleDialog className="q-modal" labelledBy="review-title" locked={p.busy||p.pending} onCancel={p.onCancel}><div className="mq-confirmation-icon"><Icon name="shield"/></div><StatusBadge tone={p.mode==='AUTHORIZED_LIVE'?'positive':'caution'}>{p.mode==='AUTHORIZED_LIVE'?'Upstox LTP virtual fill':'Synthetic demo'} · Explicit confirmation</StatusBadge><h2 id="review-title">Confirm {r.side} {r.quantity} {r.quote.symbol}</h2><p>These are virtual instructions. No real brokerage order will be placed.</p><div className="mq-review-price"><small>Exact accepted reference</small><strong>{money(r.quote.price_paise)}</strong><small>{ist(r.quote.market_timestamp)} IST</small></div><div className="q-order-estimate"><span>Notional</span><b>{money(r.quote.price_paise*r.quantity)}</b><span>Estimated fee</span><b>{money(Math.ceil(r.quote.price_paise*r.quantity*p.feesBps/10000))}</b></div><p className="q-muted">The server rechecks this accepted price, source, quote age, session, fees, cash and holdings. It never silently substitutes a new price.</p>
 {(p.changed||p.expired||p.error.includes('Price changed')||p.error.includes('Unknown server-issued quote'))&&<div className="q-warning"><Icon name="info"/><div><strong>{p.expired?'Quote expired.':'Reference changed or unavailable.'}</strong><p>Review a fresh quote and acknowledge it again.</p><button className="q-secondary" disabled={!p.fresh||p.pending} onClick={p.onUpdate}>Review updated quote</button></div></div>}
 <label className="q-check"><input id="review-ack" type="checkbox" checked={p.reviewAck} disabled={p.busy} onChange={e=>p.onAck(e.target.checked)}/><span>{p.mode==='AUTHORIZED_LIVE'?'I approve these exact provider-reference virtual conditions.':'I approve these exact synthetic demo conditions.'}</span></label>{p.error&&<p className="q-error" role="alert">{p.error}</p>}{p.pending&&<p role="status">If the response is uncertain, retry only this same idempotent instruction.</p>}<div className="q-modal-actions"><button className="q-secondary" data-initial-focus disabled={p.busy||p.pending} onClick={p.onCancel}>Cancel</button><button className="q-primary" disabled={p.busy||!p.reviewAck||(!p.pending&&(p.changed||p.expired||!p.fresh))} onClick={p.onPlace}>{p.busy?'Submitting…':p.pending?'Retry same instruction':`Place ${p.mode==='AUTHORIZED_LIVE'?'virtual':'synthetic'} ${r.side}`}</button></div>
 </AccessibleDialog>;
}
