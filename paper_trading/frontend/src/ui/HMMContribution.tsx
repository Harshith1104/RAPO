import {useEffect,useState} from 'react';
import {createPortal} from 'react-dom';
import {StatusBadge} from './primitives';
type Stat={mean:number;median:number;sample_sd:number;minimum:number;maximum:number};
type Evidence={source_label:string;analysis_manifest_sha256:string;summary:{archived_dates:number;valid_archived_computational_pairs:number;strict_historical_PIT_qualified_pairs:number;date_range:string[];
 metrics:{l1_weight_distance:Stat;plain_risk_delta_bp:Stat;hmm_risk_delta_bp:Stat};fraction_lower_plain:number;fraction_lower_hmm:number;
 states:{dominant_lower_dates:number;dominant_higher_dates:number;filtered_low_gt95:number;filtered_high_gt95:number};verdict:string};
 per_date:{date:string;status:string;half_l1_hypothetical_one_way:number;plain_risk_delta_bp:number;hmm_risk_delta_bp:number;filtered_higher_probability:number}[]};
const f=(x:number,d=3)=>x.toFixed(d);
const base='/api/v1/research/hmm-contribution';
function Panel(){
 const [data,setData]=useState<Evidence|null>(null),[error,setError]=useState('');
 useEffect(()=>{const controller=new AbortController();fetch(base,{signal:controller.signal}).then(async r=>{if(!r.ok)throw Error('Sealed contribution evidence is unavailable. No recalculation or substitute data is shown.');return r.json() as Promise<Evidence>}).then(setData).catch(e=>{if(e.name!=='AbortError')setError(e.message)});return()=>controller.abort()},[]);
 if(error)return <section className="hmm-contribution"><h3>33-date HMM Contribution</h3><p role="alert">{error}</p></section>;
 if(!data)return <section className="hmm-contribution"><h3>33-date HMM Contribution</h3><p role="status">Checking sealed analysis…</p></section>;
 const s=data.summary;const distance=s.metrics.l1_weight_distance;
 return <section className="hmm-contribution" aria-label="33-date HMM Contribution" style={{borderTop:'1px solid #8290a433',paddingTop:24,marginTop:18}}>
 <div className="sd-section-title"><div><span className="sd-eyebrow">Independent archived-target audit</span><h3>33-date HMM Contribution</h3></div><StatusBadge tone="research">HISTORICAL EXPLORATORY</StatusBadge></div>
 <p>{s.valid_archived_computational_pairs}/{s.archived_dates} computational pairs · {s.date_range[0]}–{s.date_range[1]} · {s.strict_historical_PIT_qualified_pairs} fully qualified historical PIT pairs. Dates may be dependent.</p>
 <div className="sd-summary"><div className="sd-metric"><span>Mean one-way reallocation</span><strong>{f(distance.mean*50,2)}%</strong><small>Median {f(distance.median*50,2)}% · hypothetical</small></div>
 <div className="sd-metric"><span>S3−S2 · common plain risk</span><strong>+{f(s.metrics.plain_risk_delta_bp.mean)} bp</strong><small>Lower on {Math.round(s.fraction_lower_plain*33)}/33 dates</small></div>
 <div className="sd-metric"><span>S3−S2 · common HMM risk</span><strong>{f(s.metrics.hmm_risk_delta_bp.mean)} bp</strong><small>Lower on {Math.round(s.fraction_lower_hmm*33)}/33 dates</small></div></div>
 <div className="sd-callout"><p><strong>Weights changed;independent benefit not established.</strong> Each risk difference evaluates both portfolios under the same matrix. No independent realized risk reduction or improved returns are estimable. Covariance also changes the optimizer’s minimum-variance regularization anchor;this is not a fixed-anchor covariance-only test.</p></div>
 <p>One-way reallocation range {f(distance.minimum*50,2)}–{f(distance.maximum*50,2)}% of capital;SD {f(distance.sample_sd*50,2)}%. Lower-variance state dominates {s.states.dominant_lower_dates} dates,higher {s.states.dominant_higher_dates};{s.states.filtered_low_gt95+s.states.filtered_high_gt95}/33 samples have&gt;95% confidence in one state. Confidence is not prediction accuracy. Prior Holm p-values .2268/.3952 remain non-promotional.</p>
 <details><summary>Full33-date table and labeled figures</summary><div className="sd-table"><table><caption>All33 archived dates;positive risk difference means S3 has higher daily model-estimated volatility</caption><thead><tr><th>Date</th><th>One-way % capital</th><th>Plain Δbp</th><th>HMM Δbp</th><th>High-state p</th></tr></thead><tbody>{data.per_date.map(r=><tr key={r.date}><th scope="row">{r.date}</th><td>{r.status==='VALID_ARCHIVED_COMPUTATIONAL_PAIR'?f(r.half_l1_hypothetical_one_way*100,2):'INVALID PAIR'}</td><td>{r.plain_risk_delta_bp==null?'NOT_ESTIMABLE':f(r.plain_risk_delta_bp)}</td><td>{r.hmm_risk_delta_bp==null?'NOT_ESTIMABLE':f(r.hmm_risk_delta_bp)}</td><td>{r.filtered_higher_probability==null?'NOT_ESTIMABLE':f(r.filtered_higher_probability,5)}</td></tr>)}</tbody></table></div>
 {['allocation_distance','common_risk_difference'].map(name=><figure key={name}><img style={{display:'block',width:'100%',height:'auto',background:'white',borderRadius:8}} loading="lazy" src={`${base}/chart/${name}.svg`} alt={`${name.replaceAll('_',' ')}:all33 archived dates,2021-01-01 to2023-11-01;historical exploratory,dependent dates,no realized alpha`}/></figure>)}
 <p>Additional figures:{['state_probability_vs_distance','one_date_weights','concentration_comparison'].map(name=><span key={name}> <a href={`${base}/chart/${name}.svg`} target="_blank" rel="noreferrer">{name.replaceAll('_',' ')}</a> ·</span>)}</p></details>
 <p><a href={`${base}/file/FACULTY_EXPLANATION.md`} target="_blank" rel="noreferrer">Faculty explanation</a> · <a href={`${base}/file/PER_DATE_COMPARISON.csv`}>Full CSV</a> · <a href={`${base}/file/HMM_CONTRIBUTION_VERDICT.md`} target="_blank" rel="noreferrer">Research verdict</a></p>
 <small style={{overflowWrap:'anywhere'}}>Sealed analysis SHA256 {data.analysis_manifest_sha256}. Source label:{data.source_label}. No fitting,orders or collection on page load.</small>
 </section>;
}
export function HMMContributionMount(){
 const [target,setTarget]=useState<Element|null>(null);
 useEffect(()=>{const check=()=>{const active=document.querySelector('nav[aria-label="Research navigation"] [aria-current="page"]')?.textContent?.trim();setTarget(active==='Strategy comparison'||active==='HMM regimes'?document.querySelector('.sd-provenance'):null)};
  const observer=new MutationObserver(check);observer.observe(document.getElementById('root')!,{childList:true,subtree:true,attributes:true,attributeFilter:['aria-current']});check();return()=>observer.disconnect()},[]);
 return target?createPortal(<Panel/>,target):null;
}
