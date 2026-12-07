import {ClosingPrice, useCloseSnapshot} from './RapoClose';
import type {ReactNode} from 'react';
import {AnimatePresence,motion,useIsPresent} from 'motion/react';
import {money,pct,type Account,type Instrument,type Ledger} from '../api';
import type {Mode,StreamQuote} from '../marketState';
import {quoteState,type InstrumentStatus} from '../instrumentStatus';
import {GlassPanel,Icon,StatusBadge,EmptyState} from './primitives';

export const companyNames:Record<string,string>={ADANIPORTS:'Adani Ports & SEZ',RELIANCE:'Reliance Industries',HDFCBANK:'HDFC Bank',ICICIBANK:'ICICI Bank',INFY:'Infosys',TCS:'Tata Consultancy Services',WIPRO:'Wipro',ITC:'ITC',HINDUNILVR:'Hindustan Unilever',BHARTIARTL:'Bharti Airtel',SBIN:'State Bank of India',LT:'Larsen & Toubro',AXISBANK:'Axis Bank',KOTAKBANK:'Kotak Mahindra Bank',MARUTI:'Maruti Suzuki',SUNPHARMA:'Sun Pharmaceutical',TATAMOTORS:'Tata Motors'};
export const ist=(value?:string)=>value?new Date(value).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}):'No trade timestamp';
export function CompanyAvatar({symbol}:{symbol:string}){return <span className={'mq-company-avatar avatar-'+symbol.charCodeAt(0)%5} aria-hidden="true">{symbol.slice(0,2)}</span>}
export function PriceChange({quote,mode}:{quote?:StreamQuote;mode:Mode}){
 if(quote?.change_pct==null)return <span className="q-muted">Change unavailable</span>;
 return <span className={quote.change_pct>=0?'positive':'negative'}>{quote.change_pct>=0?'+':''}{money(quote.change_paise)} <span>({quote.change_pct>=0?'+':''}{quote.change_pct.toFixed(2)}%)</span><small>{mode==='AUTHORIZED_LIVE'?'vs provider previous close':'vs synthetic reference'}</small></span>;
}
type MarketsProps={instruments:Instrument[];quotes:Record<string,StreamQuote>;watch:string[];mode:Mode;choose:(s:string)=>void;toggle:(s:string)=>void;busy:boolean;onlyWatch?:boolean;query?:string;instrumentStatuses?:Record<string,InstrumentStatus>;connection?:string;now?:number;exchangeClose?:boolean};
function MarketRow({children}:{children:ReactNode}){
 const present=useIsPresent();
 // A fading-out search result is no longer an actionable instrument.
 return <motion.tr inert={!present} aria-hidden={present?undefined:true} initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} transition={{duration:.12}}>{children}</motion.tr>;
}
export function MarketTable(p:MarketsProps){
 const closes=useCloseSnapshot();
 const list=p.instruments.filter(i=>(!p.onlyWatch||p.watch.includes(i.symbol))&&(!p.query||(i.symbol+' '+(companyNames[i.symbol]??p.instrumentStatuses?.[i.symbol]?.current_identity?.name??'')).toLowerCase().includes(p.query.toLowerCase())));
 return <div className="q-table mq-market-table"><table><caption className="sr-only">NSE research equities with current available quotes; missing prices are not estimated</caption><thead><tr><th>Company</th><th>{p.exchangeClose?'Closing price':'Last traded price'}</th><th>Change</th><th>{p.exchangeClose?'Source':'Source / last trade (IST)'}</th><th><span className="sr-only">Watchlist</span></th></tr></thead><tbody><AnimatePresence initial={false}>{list.map(i=>{const q=p.quotes[i.symbol];return <MarketRow key={i.symbol}>
  <td><div className="mq-company-cell"><CompanyAvatar symbol={i.symbol}/><a href={'/stocks/'+i.symbol} className="q-stock-link" onClick={e=>{if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;e.preventDefault();p.choose(i.symbol)}}><strong>{companyNames[i.symbol]??p.instrumentStatuses?.[i.symbol]?.current_identity?.name??i.symbol}</strong><small>{i.symbol} <span>· NSE EQ</span></small></a></div></td>
  <td className="mq-table-price">{p.exchangeClose?<ClosingPrice symbol={i.symbol}/>:q?money(q.price_paise):<span className="q-muted">Unavailable</span>}</td><td>{p.exchangeClose?<ExchangeChange symbol={i.symbol}/>:<PriceChange quote={q} mode={p.mode}/>}</td>
  <td>{p.exchangeClose?(closes?.prices[i.symbol]!=null?'NSE daily report':'Awaiting NSE close'):<><span className="mq-source-name">{q?.source_type==='DEMO_SYNTHETIC'?'Synthetic demo':q?'Upstox V3':'No qualified quote'}</span><small>{quoteState(p.mode,q,p.instrumentStatuses?.[i.symbol],p.connection??'',p.now??Date.now()).label}</small><small>{q?ist(q.market_timestamp):p.instrumentStatuses?.[i.symbol]?.reason??'No synthetic fallback'}</small></>}</td>
  <td><button className={'q-star '+(p.watch.includes(i.symbol)?'selected':'')} disabled={p.busy} aria-pressed={p.watch.includes(i.symbol)} aria-label={`Toggle ${i.symbol} watchlist`} onClick={()=>p.toggle(i.symbol)}><Icon name="star"/></button></td>
 </MarketRow>})}</AnimatePresence></tbody></table>{!list.length&&<EmptyState title={p.query?'No matching instruments':'Your shortlist starts here'}>{p.query?'Try an NSE symbol or company name.':'Add stocks from Markets to keep their qualified prices in view.'}</EmptyState>}</div>;
}
export function MarketCards(p:MarketsProps){
 const selected=p.instruments.filter(i=>p.watch.includes(i.symbol)).slice(0,5);
 return <div className="mq-quote-rail">{selected.map(i=>{const q=p.quotes[i.symbol];return <article className="mq-quote-card" key={i.symbol}><div className="mq-row"><CompanyAvatar symbol={i.symbol}/><button className="q-star selected" aria-label={`Toggle ${i.symbol} watchlist`} disabled={p.busy} onClick={()=>p.toggle(i.symbol)}><Icon name="star"/></button></div><button className="q-stock-link" onClick={()=>p.choose(i.symbol)}><span>{i.symbol}</span>{p.exchangeClose?<ClosingPrice symbol={i.symbol}/>:<strong>{q?money(q.price_paise):'Unavailable'}</strong>}</button>{p.exchangeClose?<ExchangeChange symbol={i.symbol}/>:<PriceChange quote={q} mode={p.mode}/>}</article>})}</div>;
}
function ExchangeChange({symbol}:{symbol:string}){
 const snapshot=useCloseSnapshot(), close=snapshot?.prices[symbol], previous=snapshot?.previous_closes?.[symbol];
 if(close==null||previous==null||previous<=0)return <span className="q-muted">—</span>;
 const change=close/previous-1;
 return <span className={change>=0?'positive':'negative'}>{change>=0?'+':''}{pct(change)}</span>;
}
export function PortfolioSummary({account,mode,fees=0}:{account:Account|null;mode:Mode;fees?:number|null}){
 const invested=account?.positions.reduce((s,p)=>s+p.cost_paise,0);
 return <section className="mq-portfolio-summary" aria-label="Virtual portfolio summary"><div className="mq-equity-block"><span className="mq-metric-label">Total virtual equity</span><strong>{money(account?.valuation_paise)}</strong><p>{mode==='AUTHORIZED_LIVE'?'Upstox-quote paper account':mode==='HISTORICAL_RESEARCH'?'Saved paper account':'Synthetic demonstration account'} <span className="mq-label-note">Not investment performance</span></p></div><div className="mq-summary-grid">
  <div><small>Available cash</small><strong>{money(account?.available_paise)}</strong></div><div><small>Invested cost</small><strong>{money(invested)}</strong></div><div><small>Unrealized paper P&amp;L</small><strong>{money(account?.unrealized_paise)}</strong></div><div><small>Holdings / fees</small><strong>{account?.initialized?account.positions.length:'—'} <small>positions · {money(account?.initialized?fees:null)}</small></strong></div>
 </div></section>;
}
export function HoldingsTable({account,choose}:{account:Account|null;choose:(s:string)=>void}){
 return <GlassPanel><div className="mq-section-header"><div><h2>Your holdings</h2><p>Long-only virtual positions. Stale or absent marks are withheld.</p></div><StatusBadge>{account?.positions.length??0} instruments</StatusBadge></div><div className="q-table"><table><thead><tr><th>Instrument</th><th>Quantity</th><th>Avg. cost</th><th>Cost basis</th><th>Qualified mark</th><th>Unrealized</th></tr></thead><tbody>{account?.positions.map(p=><tr key={p.symbol}><td><button className="link-button" onClick={()=>choose(p.symbol)}>{p.symbol}</button><small>{p.mark_status.replaceAll('_',' ')}</small></td><td>{p.quantity}</td><td>{money(p.cost_paise/p.quantity)}</td><td>{money(p.cost_paise)}</td><td>{money(p.mark_paise)}</td><td className={p.unrealized_paise!=null&&p.unrealized_paise<0?'negative':'positive'}>{money(p.unrealized_paise)}</td></tr>)}</tbody></table></div>{!account?.positions.length&&<EmptyState title="No positions in this environment">Your confirmed virtual BUY orders will appear here. Other account modes stay separate.</EmptyState>}</GlassPanel>;
}
export function OrdersTable({activity,compact=false}:{activity:Ledger|null;compact?:boolean}){
 const rows=compact?activity?.orders.slice(0,4):activity?.orders;
 return <div className="q-table"><table><thead><tr><th>Instruction</th>{!compact&&<th>Time (IST)</th>}<th>Price / fee</th><th>Status</th></tr></thead><tbody>{rows?.map(o=><tr key={o.id}><td><strong className={o.side==='BUY'?'positive':'negative'}>{o.side} {o.quantity} {o.symbol}</strong><small>{o.source_type==='DEMO_SYNTHETIC'?'Synthetic virtual fill':'Provider-quote virtual fill'}</small></td>{!compact&&<td>{ist(o.created_at)}<small>Epoch {o.epoch} · {o.id.slice(0,8)}</small></td>}<td>{money(o.price_paise)}<small>Fee {money(o.fee_paise)}</small></td><td><StatusBadge tone={o.status==='FILLED'?'positive':o.status==='REJECTED'?'negative':'caution'}>{o.status}</StatusBadge>{o.reason&&<small>{o.reason.replaceAll('_',' ')}</small>}</td></tr>)}</tbody></table>{!rows?.length&&<EmptyState title="No virtual orders yet">Every confirmed instruction will leave an auditable record here.</EmptyState>}</div>;
}
