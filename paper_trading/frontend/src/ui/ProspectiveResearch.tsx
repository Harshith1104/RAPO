import {useEffect,useState} from 'react';
import {createPortal} from 'react-dom';
import {api} from '../api';
import {GlassPanel,StatusBadge} from './primitives';
import './prospective.css';

type Instrument={symbol:string;completed_bars:number;current_identity:boolean;identity_history_supported:boolean;actions_supported:boolean;reasons:string[]};
type Status={mode:string;namespace:string;genuine_predictions:number;dry_run_predictions:number;pending:number;scored:number;invalidated:number;latest_event:string|null;latest_completed_session:string|null;revisions:number;bar_events:number;historical_ridge_ic:number;prospective_ic:string|null;
 model:{version:string;training_cutoff:string;freeze_at:string;hash:string;horizon:number}|null;warnings:string[];
 readiness:{feature_cutoff:string|null;signal_session:string|null;eligible_stocks:number;minimum_stocks:number;minimum_history:number;feature_check:string;source_events:number;source_failures:number;instruments:Instrument[]}};
type Event={seq:number;kind:string;created_at:string;hash:string;session:string|null;status:string|null;synthetic:boolean};
type Page={events:Event[];next_after:number|null};

export function ProspectiveResearch(){
 const [data,setData]=useState<Status|null>(null),[page,setPage]=useState<Page|null>(null),[error,setError]=useState(''),[refresh,setRefresh]=useState(0),[after,setAfter]=useState(0),[busy,setBusy]=useState(true);
 useEffect(()=>{let active=true;setBusy(true);setError('');Promise.all([api<Status>('/research/prospective/status'),api<Page>(`/research/prospective/events?limit=10&after=${after}`)]).then(([s,p])=>{if(active){setData(s);setPage(p)}}).catch(()=>{if(active)setError('Prospective evidence is unavailable or failed its integrity check. Start the B4.5 read-only backend and inspect the local ledger. No replacement observations are shown.')}).finally(()=>{if(active)setBusy(false)});return()=>{active=false}},[refresh,after]);
 if(error)return <GlassPanel><h2>Prospective Research</h2><p role="alert">{error}</p><button className="q-secondary" onClick={()=>setRefresh(x=>x+1)}>Refresh prospective evidence</button></GlassPanel>;
 if(!data)return <GlassPanel><h2>Prospective Research</h2><p role="status">Checking the research ledger…</p></GlassPanel>;
 const r=data.readiness;
 return <section className="prospective-research" aria-label="Prospective Research" aria-busy={busy}>
 <GlassPanel><div className="mq-section-header"><div><h2>Prospective Research</h2><p>A separate frozen experiment. Observation only.</p></div><StatusBadge tone="caution">Recorder {data.mode}</StatusBadge></div>
 <p className="q-warning">Observation only. No automated trading. No brokerage order placement.</p>
 <p>This ledger is separate from the archived B4.3 forward state above and from all virtual accounts. Namespace: {data.namespace}.</p>
 <button className="q-secondary" disabled={busy} onClick={()=>setRefresh(x=>x+1)}>Refresh prospective evidence</button><span role="status">{busy?' Checking stored evidence…':''}</span>
 </GlassPanel>
 <GlassPanel><h3>Data readiness</h3><dl className="prospective-facts"><div><dt>Source</dt><dd>Upstox daily candles, not live LTPC</dd></div><div><dt>Latest completion-qualified session</dt><dd>{data.latest_completed_session??'Unavailable'}</dd></div><div><dt>Feature cutoff / next signal session</dt><dd>{r.feature_cutoff??'Unavailable'} / {r.signal_session??'Unavailable'}</dd></div><div><dt>Eligible current feature inputs</dt><dd>{r.eligible_stocks} stocks; minimum {r.minimum_stocks}, {r.minimum_history} prior returns</dd></div></dl>
 <p>Feature check: {r.feature_check}. {r.source_events} source receipts; {r.source_failures} failures; {data.bar_events} bar observations; {data.revisions} revisions.</p>
 <p>Completed does not mean model-eligible. Source publication times are unknown; availability starts at observed retrieval and validation.</p>
 <details><summary>Instrument exclusions and identity/action evidence</summary><div className="q-table" tabIndex={0} role="region" aria-label="Instrument readiness"><table><caption>Each required interval must be supported; no global certification upgrade</caption><thead><tr><th>Stock</th><th>Stable bars</th><th>Current / historical identity</th><th>Action coverage</th><th>Exclusion reasons</th></tr></thead><tbody>{r.instruments.map(i=><tr key={i.symbol}><th scope="row">{i.symbol}</th><td>{i.completed_bars}</td><td>{i.current_identity?'Resolved':'Missing'} / {i.identity_history_supported?'Supported':'Unsupported'}</td><td>{i.actions_supported?'Supported':'Unsupported'}</td><td>{i.reasons.join('; ')||'See numerical feature check'}</td></tr>)}</tbody></table></div></details>
 </GlassPanel>
 <GlassPanel><h3>Frozen experiment</h3>{data.model?<><p>Ridge and fixed 20-session momentum. Existing saved model; no refit.</p><dl className="prospective-facts"><div><dt>Version</dt><dd>{data.model.version}</dd></div><div><dt>Training cutoff</dt><dd>{data.model.training_cutoff} (historical exploratory training, not newly certified)</dd></div><div><dt>Frozen at (UTC)</dt><dd>{data.model.freeze_at}</dd></div><div><dt>Horizon</dt><dd>{data.model.horizon} qualified sessions</dd></div><div><dt>Commitment hash</dt><dd>{data.model.hash}</dd></div></dl></>:<p>No experiment frozen. Inference is blocked.</p>}</GlassPanel>
 <GlassPanel><h3>Forward ledger</h3><p>Genuine predictions: {data.genuine_predictions}. Pending: {data.pending}. Scored: {data.scored}. Invalidated: {data.invalidated}. Isolated dry-run predictions: {data.dry_run_predictions}.</p><p>Latest observation (UTC): {data.latest_event??'None'}.</p>
 {data.genuine_predictions===0&&<p>No genuine future predictions exist. Resolve the eligibility checks before explicit operator opt-in; this view cannot activate recording.</p>}
 <div className="q-table" tabIndex={0} role="region" aria-label="Append-only research events"><table><caption>Stored event history; no forecasts are generated by this view</caption><thead><tr><th>Sequence</th><th>Event</th><th>Recorded at (UTC)</th><th>Session / state</th></tr></thead><tbody>{page?.events.map(e=><tr key={e.hash}><td>{e.seq}</td><td>{e.kind}{e.synthetic?' (test fixture)':''}</td><td>{e.created_at}</td><td>{e.session??e.status??'Evidence metadata'}</td></tr>)}</tbody></table></div>
 <div className="prospective-controls"><button className="q-secondary" disabled={busy||after===0} onClick={()=>setAfter(0)}>First research events</button><button className="q-secondary" disabled={busy||page?.next_after==null} onClick={()=>setAfter(page!.next_after!)}>Next research events</button></div>
 </GlassPanel>
 <GlassPanel><h3>Evaluation, not investment performance</h3><p>Historical exploratory Ridge rank IC: {data.historical_ridge_ic.toFixed(6)}. Retrospective, not evidence from this ledger.</p><p>Genuine prospective IC: {data.prospective_ic??'Not estimable — no matured genuine outcomes.'}</p><p>Financial P&amp;L: unavailable. No equity curve, executable return, or trading permission.</p>{data.warnings.map(w=><p key={w}>{w}</p>)}</GlassPanel>
 </section>;
}

// Compose beside the archived Strategy Lab evidence without editing sealed B4.3 files.
export function ProspectiveMount(){
 const [target,setTarget]=useState<Element|null>(null);
 useEffect(()=>{const check=()=>setTarget(document.querySelector('.rank-research'));const observer=new MutationObserver(check);observer.observe(document.getElementById('root')!,{childList:true,subtree:true});check();return()=>observer.disconnect()},[]);
 return target?createPortal(<ProspectiveResearch/>,target):null;
}
