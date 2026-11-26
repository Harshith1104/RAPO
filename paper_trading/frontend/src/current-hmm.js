// Additive read-only panel inside the existing React QuantLab workspace.
// Original bundles, routes and providers remain unchanged; no build required.
const css=document.createElement('style');
css.textContent='.current-markowitz{display:none!important}.current-hmm{min-width:0;overflow-wrap:anywhere;display:grid;gap:20px}.current-hmm code{overflow-wrap:anywhere;word-break:break-all}.current-hmm .q-panel{min-width:0}.current-hmm .q-table{overflow-x:auto}.current-hmm button{white-space:normal}.current-hmm .ls-tabs{display:flex;flex-wrap:wrap;gap:8px}';
document.head.append(css);
let host=null,data=null,pending=false,tab='HMM Regime',error='';
const tabs=['Signal Monitor','HMM Regime','Portfolio Targets','Paired Comparison','Strategy Monitoring'];
const escape=value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const panel=(title,body)=>`<section class="q-panel"><h2>${escape(title)}</h2>${body}</section>`;
const pct=value=>(value*100).toFixed(4)+'%';
function render(){
 if(!host)return;
 let body='';
 if(data){
  const reasons=data.hmm.admission.reasons.map(r=>`<li>${escape(r)}</li>`).join('');
  if(tab==='HMM Regime')body=panel('Current HMM qualification',`<p>BLOCKED · ${data.hmm.current_qualified_names} of at least ${data.hmm.required_cross_section} qualified current stock returns.</p><p>Original observation universe: ${data.hmm.original_universe} stocks. Latest supported feature-input cutoff: ${escape(data.hmm.last_supported_feature_input_cutoff)}. The full causal continuation path remains unqualified.</p><ul>${reasons}</ul><p>Current filtered probabilities and next-session probabilities: NOT_ESTIMABLE. No current filtering executed.</p><p>Frozen parameter cutoff ${escape(data.hmm.model_parameter_cutoff)} · model <code>${escape(data.hmm.model_hash)}</code>.</p>`);
  if(tab==='Signal Monitor')body=panel('Qualified Rank and saved S2',`<p>Original Rank inference ${escape(data.rank.inference_at)}. Refresh does not run Ridge again.</p><p>S2 computed ${escape(data.s2.computed_at)} using ${data.s2.input_covariance_rows} common rows. S2 remains qualified independently of S3.</p><p>Current cutoff ${escape(data.cutoff)} · intended session ${escape(data.signal_session)}.</p>`);
  if(tab==='Portfolio Targets')body=panel('S2 versus S3 targets',`<p>Saved S2: QUALIFIED_SHADOW_TARGET · cash ${pct(data.s2.cash)}. Current S3: BLOCKED; weights and cash NOT_ESTIMABLE.</p><div class="q-table"><table><thead><tr><th>Stock</th><th>Saved S2 target</th><th>Current S3 target</th></tr></thead><tbody>${Object.entries(data.s2.weights).map(([s,w])=>`<tr><td>${escape(s)}</td><td>${pct(w)}</td><td>NOT_ESTIMABLE</td></tr>`).join('')}</tbody></table></div><p>Long-only · 90% equity / 10% cash · 10% stock cap. No account holdings, orders or quote values are inferred.</p>`);
  if(tab==='Paired Comparison')body=panel('Common-matrix risk and allocation comparison',`<p>Current S2 daily model-estimated volatility under conventional C: ${pct(data.s2.risk_daily)}.</p><p>S3 risk under C, both portfolios under HMM covariance, L1, one-way reallocation, expected-return and concentration differences: NOT_ESTIMABLE.</p><p>${escape(data.comparison.reason)}</p><p>The frozen method also changes the covariance-derived regularization reference. Covariance-only isolation and independent HMM benefit are not established.</p>`);
  if(tab==='Strategy Monitoring')body=panel('Evidence and execution controls',`<p>SHADOW_ONLY · saved S2 preserved · S3 solves 0 · HMM fits 0 · new provider requests 0.</p><p>Genuine ledger 47 events; predictions 0; outcomes 0; recorder OFF; candidate 9 inactive; approvals unchanged.</p><p>No unattended evaluation, collection or rebalance. Operational 20% target-distance / HHI guards remain unchanged; no virtual or brokerage orders.</p><button disabled>Execution disabled</button><p>RAMA-X source permission and scientific design remain separate. No HMM alpha or independent risk reduction claim.</p>`);
 }
 host.innerHTML=`<div><p class="q-eyebrow">CURRENT S2 · HMM / S3 QUALIFICATION</p><h1>Live Strategies</h1><p>Qualified S2, blocked HMM-conditioned S3</p><p>SHADOW_ONLY · EXECUTION DISABLED</p><button class="q-secondary" data-refresh ${pending?'disabled':''}>${pending?'Reading evidence…':'Refresh sealed qualification'}</button>${error?`<p role="alert">${escape(error)}</p>`:''}${data?`<p>Source cutoff <strong>${escape(data.cutoff)}</strong> · intended session <strong>${escape(data.signal_session)}</strong>.</p>${data.dated_snapshot_only?'<p role="status">DATED SNAPSHOT ONLY — recorded decision deadline passed.</p>':''}`:''}</div><div class="ls-tabs" role="tablist">${tabs.map(name=>`<button role="tab" aria-selected="${tab===name}" data-tab="${escape(name)}">${escape(name)}</button>`).join('')}</div><div role="tabpanel">${body}</div>`;
 host.querySelector('[data-refresh]').addEventListener('click',load);
 for(const button of host.querySelectorAll('[data-tab]'))button.addEventListener('click',()=>{tab=button.dataset.tab;render();});
}
async function load(){
 pending=true;error='';render();
 try{const response=await fetch('/api/v2/live-hmm');if(!response.ok)throw Error('Sealed qualification unavailable. No S3 output.');data=await response.json();}
 catch(e){data=null;error=String(e);}
 finally{pending=false;render();}
}
function attach(){
 const target=location.pathname==='/live-strategies'?document.getElementById('main-content'):null;
 if(!target){host?.remove();host=null;return;}
 if(host?.parentElement===target)return;
 host?.remove();host=document.createElement('section');host.className='live-strategies current-hmm';host.setAttribute('aria-label','Current HMM qualification');target.append(host);render();if(!data&&!pending)load();
}
new MutationObserver(attach).observe(document.body,{childList:true,subtree:true});
addEventListener('popstate',attach);attach();
