import {useEffect,useState} from 'react';
import {createPortal} from 'react-dom';
import {api} from '../api';
import {GlassPanel,StatusBadge} from './primitives';
import './dividend.css';
type Row={symbol:string;aligned_closes:number;valid_returns_in189:number;dividend_events:number;independently_reconciled_dividends:number;numeric_features_at_last_observed_cutoff:boolean;primary_blocker:string;blockers:string[];classification:string;identity_status:string;latest_completed_session:string;special_dividends:number};
type Evidence={counts:Record<string,number>;rows:Row[];recorder:string;model_hash:string;correction:string;preview:{status:string;cutoff:string};};
export function DividendResearch(){
 const [data,setData]=useState<Evidence|null>(null),[error,setError]=useState(''),[query,setQuery]=useState(''),[retry,setRetry]=useState(0),[descending,setDescending]=useState(false);
 useEffect(()=>{let active=true;setError('');api<Evidence>('/research/dividends').then(d=>{if(active)setData(d)}).catch(()=>{if(active)setError('B4.7 evidence failed to load or verify. Start the B4.7 backend and check the versioned manifest. No substitute data or model scores are shown.')});return()=>{active=false}},[retry]);
 if(error)return <GlassPanel><h2>B4.7 dividend reconciliation</h2><p role="alert">{error}</p><button className="q-secondary" onClick={()=>setRetry(n=>n+1)}>Retry dividend evidence</button></GlassPanel>;
 if(!data)return <GlassPanel><h2>B4.7 dividend reconciliation</h2><p role="status">Verifying dividend evidence…</p></GlassPanel>;
 const rows=data.rows.filter(r=>r.symbol.includes(query.trim().toUpperCase())).sort((a,b)=>(descending?-1:1)*a.symbol.localeCompare(b.symbol));
 const stages=[['Raw aligned history','aligned127'],['126 valid screened returns in 189 slots','valid126_in189'],['Finite frozen features at 22 October (not qualified)','numeric_screened_features'],['Independent price basis supported','price_basis_supported'],['Current 23 October cutoff present','current_cutoff'],['Fully qualified Ridge inputs','fully_qualified']];
 return <section className="dividend-research" aria-label="B4.7 dividend reconciliation">
 <GlassPanel><div className="mq-section-header"><h2>B4.7 dividend reconciliation</h2><StatusBadge tone="caution">Recorder {data.recorder}</StatusBadge></div>
 <p>Ordinary dividends do not invalidate an entire raw-price history. Frozen Ridge still masks each event return and the following return; it never adds dividend cash.</p><p>{data.correction}</p>
 <p className="q-warning">B4.7 decision: {data.preview.status}. {data.counts.fully_qualified} fully qualified stocks; minimum 15. Passive recording remains OFF. No model scores, trades or performance estimates.</p>
 <div className="q-table" tabIndex={0} role="region" aria-label="B4.7 qualification stages"><table><caption>Independent stages, not a cumulative promotion funnel</caption><thead><tr><th>Check</th><th>Stocks</th></tr></thead><tbody>{stages.map(([label,key])=><tr key={key}><th scope="row">{label}</th><td>{data.counts[key]}</td></tr>)}</tbody></table></div>
 <p>{data.counts.ex_amount_record_reconciled} dividends corroborated for ex-date, amount and record date; {data.counts.partial_amount_record_reconciled} corroborated for amount and record date only. Provider observations are not complete independent coverage.</p></GlassPanel>
 <GlassPanel><h3>Forty-stock evidence review</h3><label htmlFor="dividend-filter">Filter dividend evidence by symbol</label><input id="dividend-filter" value={query} onChange={e=>setQuery(e.target.value)} placeholder="For example, TCS"/><p role="status" aria-atomic="true">{rows.length} matching dividend instruments</p>
 <div className="q-table" tabIndex={0} role="region" aria-label="B4.7 instrument evidence"><table><caption>Numerical availability and independent qualification are different</caption><thead><tr><th aria-sort={descending?'descending':'ascending'}><button className="q-secondary" onClick={()=>setDescending(v=>!v)}>Sort dividend symbols</button></th><th>Aligned closes / valid returns in 189</th><th>Dividends / independently corroborated</th><th>Evidence and blockers</th></tr></thead><tbody>{rows.map(r=><tr key={r.symbol}><th scope="row">{r.symbol}</th><td>{r.aligned_closes} / {r.valid_returns_in189}</td><td>{r.dividend_events} / {r.independently_reconciled_dividends}</td><td><details><summary>Dividend evidence for {r.symbol}</summary><p>{r.classification}. Identity: {r.identity_status}.</p><p>Frozen numerical features: {r.numeric_features_at_last_observed_cutoff?'Available at old cutoff, NOT qualified':'Unavailable or outside frozen universe'}. Special dividends: {r.special_dividends}.</p><p>{r.blockers.join('; ')}</p><p>Latest completed session: {r.latest_completed_session}. Current cutoff required: {data.preview.cutoff}.</p></details></td></tr>)}</tbody></table></div>
 {!rows.length&&<p>No matching dividend instrument. Clear the filter to inspect all stocks.</p>}
 <p>Frozen model hash: {data.model_hash}</p><p>Read-only B4.7 audit. Earlier B4.6 decisions below remain archived and unchanged.</p></GlassPanel></section>;
}
export function DividendMount(){
 const [target,setTarget]=useState<Element|null>(null);
 useEffect(()=>{const check=()=>setTarget(document.querySelector('.prospective-research'));const observer=new MutationObserver(check);observer.observe(document.getElementById('root')!,{childList:true,subtree:true});check();return()=>observer.disconnect()},[]);
 return target?createPortal(<DividendResearch/>,target):null;
}
