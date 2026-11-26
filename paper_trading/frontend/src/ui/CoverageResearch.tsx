import {useEffect,useState} from 'react';
import {createPortal} from 'react-dom';
import {api} from '../api';
import {GlassPanel,StatusBadge} from './primitives';
import './coverage.css';
type Row={symbol:string;calendar_aligned_closes:number;consecutive_raw_returns:number;action_screened_trailing_returns:number;first_blocker:string;blockers:string[];identity_status:string;action_status:string;numeric_features_finite:boolean;latest_completed_session:string;final_eligible:boolean};
type Evidence={stocks:number;candles:number;start:string;end:string;latest_completed_session:string;requested_cutoff:string;revisions:number;counts:Record<string,number>;rows:Row[];explanation:string;preview:{status:string;blockers:string[]};model:{version:string;freeze_hash:string;artifact_hash:string;training_cutoff:string;feature_count:number};recorder:string;genuine_predictions:number;genuine_outcomes:number};
export function CoverageResearch(){
 const [data,setData]=useState<Evidence|null>(null),[error,setError]=useState(''),[query,setQuery]=useState(''),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;setError('');api<Evidence>('/research/coverage').then(v=>{if(active)setData(v)}).catch(()=>{if(active)setError('B4.6 evidence is unavailable or failed source-hash verification. Start the B4.6 backend and check the versioned audit; no replacement data is shown.')});return()=>{active=false}},[retry]);
 if(error)return <GlassPanel><h2>B4.6 historical qualification</h2><p role="alert">{error}</p><button className="q-secondary" onClick={()=>setRetry(x=>x+1)}>Retry coverage evidence</button></GlassPanel>;
 if(!data)return <GlassPanel><h2>B4.6 historical qualification</h2><p role="status">Verifying historical coverage…</p></GlassPanel>;
 const rows=data.rows.filter(r=>r.symbol.includes(query.trim().toUpperCase()));
 const stages=[['Raw history ≥127','raw127'],['Calendar-aligned ≥127','calendar127'],['Consecutive raw returns ≥126','consecutive126'],['Current identities resolved','current_identity'],['Historical identity supported','identity_supported'],['Action/unit basis supported','action_unit_basis_supported'],['Numerically finite features (not qualified)','numerical_features'],['Semantically compatible features','feature_compatible'],['Requested current cutoff present','current_cutoff'],['Fully qualified for Ridge','fully_qualified']];
 return <section className="coverage-research" aria-label="B4.6 historical qualification">
 <GlassPanel><div className="mq-section-header"><div><h2>B4.6 historical qualification</h2><p>{data.stocks} inspected stocks; {data.candles.toLocaleString('en-IN')} distinct candles.</p></div><StatusBadge tone="caution">Recorder {data.recorder}</StatusBadge></div>
 <p>Authorized Upstox daily history: {data.start} to {data.end}. Latest completion-qualified source session: {data.latest_completed_session}; requested cutoff: {data.requested_cutoff}. Changed snapshots: {data.revisions}.</p>
 <p className="q-warning">Calendar repaired: 15 January was a holiday; 1 February was a special Sunday session. The requested 23 October close is missing. Historical identity and action/adjustment basis remain unsupported.</p><p>{data.explanation}</p>
 <div className="q-table" tabIndex={0} role="region" aria-label="Qualification funnel"><table><caption>Independent checks; later stages are evaluated even when an earlier check fails</caption><thead><tr><th>Evidence stage</th><th>Stocks</th></tr></thead><tbody>{stages.map(([label,key])=><tr key={key}><th scope="row">{label}</th><td>{data.counts[key]}</td></tr>)}</tbody></table></div>
 </GlassPanel>
 <GlassPanel><h3>Instrument evidence</h3><label>Filter qualification by symbol<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="For example, HDFCBANK"/></label><p role="status">{rows.length} matching instruments</p>
 <div className="q-table" tabIndex={0} role="region" aria-label="B4.6 instrument eligibility"><table><caption>Session-aligned counts are not adjustment-certified returns</caption><thead><tr><th>Stock</th><th>Aligned closes / consecutive raw returns</th><th>First blocker</th><th>Other evidence</th><th>Latest completed</th></tr></thead><tbody>{rows.map(r=><tr key={r.symbol}><th scope="row">{r.symbol}</th><td>{r.calendar_aligned_closes} / {r.consecutive_raw_returns}</td><td>{r.first_blocker}</td><td><details><summary>Evidence for {r.symbol}</summary><p>Identity: {r.identity_status}. Actions: {r.action_status}. Numeric features: {r.numeric_features_finite?'Finite, not semantically qualified':'Unavailable or excluded'}.</p><p>{r.blockers.join('; ')}</p><p>Consecutive action-screened trailing returns: {r.action_screened_trailing_returns}.</p></details></td><td>{r.latest_completed_session}</td></tr>)}</tbody></table></div>{rows.length===0&&<p>No matching instrument. Clear the filter to inspect all stocks.</p>}</GlassPanel>
 <GlassPanel><h3>Frozen Ridge: {data.preview.status}</h3><p>{data.model.version}; {data.model.feature_count} required features. Training cutoff {data.model.training_cutoff}; minimum 15 simultaneous eligible stocks. Currently {data.counts.fully_qualified}.</p><p>Freeze hash: {data.model.freeze_hash}</p><p>Model artifact hash: {data.model.artifact_hash}</p><p>No qualified real-input preview or model ranking was generated. The model and preprocessing were not changed.</p>
 <p>Genuine predictions: {data.genuine_predictions}. Genuine matured outcomes: {data.genuine_outcomes}. Passive recording: OFF / NOT ELIGIBLE.</p><p className="q-warning">Observation only. No automated trading. No brokerage order placement.</p><p>B4.3 historical IC and B4.4 audit are archived research; B4.5 was the two-stock pilot; B4.6 is coverage qualification. Prospective IC and financial P&amp;L remain unavailable.</p></GlassPanel>
 </section>;
}
export function CoverageMount(){
 const [target,setTarget]=useState<Element|null>(null);
 useEffect(()=>{const check=()=>setTarget(document.querySelector('.prospective-research'));const o=new MutationObserver(check);o.observe(document.getElementById('root')!,{childList:true,subtree:true});check();return()=>o.disconnect()},[]);
 return target?createPortal(<CoverageResearch/>,target):null;
}
