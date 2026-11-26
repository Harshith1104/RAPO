// Explicit local preview only. No quote synthesis, timer, order or activation API.
export const pct = v => v == null ? 'Unavailable' : `${(100*v).toFixed(3)}%`;
export const money = v => v == null ? 'Unavailable' : `₹${(v/100).toFixed(2)}`;
export const escape = v => String(v ?? 'Unavailable').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let data=null,preview=null,error='',busy=false;
const style = `.current-markowitz{display:none!important}.paper-bridge{padding:24px;border:1px solid #294153;background:#101c29;border-radius:16px;margin:20px 0;color:#e5edf5;min-width:0;max-width:100%;overflow-wrap:anywhere}.paper-bridge h2{font-size:24px}.paper-bridge p{line-height:1.65}.paper-bridge .pb-scroll{overflow:auto;max-width:100%}.paper-bridge table{border-collapse:collapse;width:100%;min-width:540px}.paper-bridge td,.paper-bridge th{padding:10px;text-align:left;border-bottom:1px solid #294153}.paper-bridge button,.paper-bridge select{padding:10px;background:#1c344a;color:#e5edf5;border:1px solid #45627a;border-radius:6px;margin:8px 10px 8px 0;max-width:100%;white-space:normal}.paper-bridge button:disabled{opacity:.5}.paper-bridge .pb-warning{color:#ffc777}.paper-bridge pre{white-space:pre-wrap;overflow-wrap:anywhere}.paper-bridge details{margin:18px 0}.paper-bridge label{display:inline-block}.paper-bridge small{display:block}`;
const table=(heads,rows)=>`<div class="pb-scroll"><table><thead><tr>${heads.map(x=>`<th>${escape(x)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(x=>`<td>${escape(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
function render(){
 const root=document.querySelector('.paper-bridge');if(!root)return;
 const selected=root.querySelector('[data-strategy]')?.value||'S1';
 if(!data){root.innerHTML=`<h2>Qualified strategy paper preview</h2><p>${escape(error||'Loading sealed target evidence…')}</p>`;return;}
 const s=data.strategies[selected],a=data.account,c=data.comparison;
 root.innerHTML=`<h2>Qualified strategy paper preview</h2><p><strong>PREVIEW_ONLY · Execution authority: DISABLED</strong></p>
 <p>Saved qualified S1 and S2 targets. Source cutoff 30 October 2026; intended session 2 November 2026. Refreshing never makes them a signal for a later session. No realized alpha is claimed.</p>
 <label style="color:inherit">Strategy <select data-strategy>${['S1','S2','S3','S4'].map(x=>`<option ${x===selected?'selected':''}>${x}</option>`).join('')}</select></label>
 <label>Isolated virtual account <select data-account><option>AUTHORIZED_LIVE</option></select></label>
 <p>Account: ${a.initialized?'Initialized':'UNINITIALIZED'} · Cash ${money(a.cash_paise)} · Epoch ${escape(a.epoch)} · Revision ${escape(a.revision)}. Provider: ${escape(data.provider.status)} / ${escape(data.provider.market_state)}. Automatic quote collection OFF.</p>
 <p>Strategy ${escape(selected)}: ${escape(s.status)} · Computed ${escape(s.computed_at)} · Cutoff ${escape(s.cutoff)} · Intended session ${escape(s.signal_session)}</p>
 ${s.weights?table(['Stock / current ISIN','S1 target','S2 target'],Object.keys(data.strategies.S2.weights).map(x=>[x+' / '+s.identities[x].isin,pct(data.strategies.S1.weights[x]),pct(data.strategies.S2.weights[x])]).concat([['CASH','10.000%','10.000%']])):`<p class="pb-warning">BLOCKED: ${escape(s.reasons.join('; '))}</p>`}
 <button data-preview ${busy?'disabled':''}>${busy?'Calculating…':'Validate quotes and preview virtual trades'}</button><button disabled>Supervised virtual execution disabled</button>
 <p class="pb-warning">Market-open, intended-session, current identity, fresh authenticated Upstox quotes, funds, 20% target-distance and HHI guards apply. No synthetic quote fallback. A 90% deployment from cash breaches the 20% distance guard.</p>
 <h3>Common-matrix model comparison</h3>
 ${table(['Estimate, daily','S1','S2'],[['Volatility under the same conventional covariance',pct(c.common_covariance_risk_Rank),pct(c.common_covariance_risk_S2)],['Expected active price return, same mean vector',(10000*c.same_mu_active_return_Rank).toFixed(6)+' bp',(10000*c.same_mu_active_return_S2).toFixed(6)+' bp'],['Stock HHI',c.stock_hhi_Rank.toFixed(6),c.stock_hhi_S2.toFixed(6)]])}
 <p>Hypothetical target-to-target one-way reallocation ${pct(c.half_L1_including_cash)}. This is not account turnover, fees or evidence of realized improvement.</p>
 <div data-preview-result>${resultHtml()}</div>
 <details><summary>HMM S3 and RAMA-X S4 prerequisites</summary><p>S3 BLOCKED: 15 of at least 30 original-universe returns qualify at cutoff; 374 of 537 risk dates lack that basis. Post-December-2023 causal continuity remains unqualified. Probabilities and S3 targets are null.</p><p>S4 BLOCKED: source permissions, historical publication/corrections, identity and volume units plus scientific design remain separate gates.</p></details>`;
 root.querySelector('[data-strategy]').onchange=()=>{preview=null;error='';render();};
 root.querySelector('[data-preview]').onclick=async()=>{
   busy=true;preview=null;error='';render();
   try{
     // Read the latest account epoch/revision immediately before an explicit calculation.
     data=await get('/api/v2/paper-strategy-bridge');
     const body={request_id:crypto.randomUUID(),strategy:selected,account_id:'AUTHORIZED_LIVE',epoch:data.account.epoch??null,revision:data.account.revision??null};
     preview=await get('/api/v2/paper-strategy-bridge/preview',{method:'POST',headers:{'Content-Type':'application/json','X-B0-Local':'1'},body:JSON.stringify(body)});
   }catch(e){error=String(e.message);}finally{busy=false;render();}
 };
}
function resultHtml(){
 if(error)return `<p class="pb-warning">Preview unavailable: ${escape(error)}</p>`;
 if(!preview)return '<p>No trade preview calculated. Use the explicit preview button.</p>';
 const p=preview.preview,d=p.diagnostics;
 return `<h3>Non-executable hypothetical preview</h3><p>${escape(p.status)} · Calculated ${escape(preview.calculated_at)} · Actual provider observations read: ${preview.actual_provider_observations_read}</p>
 <p class="pb-warning">${escape(p.reasons.join('; '))}</p>
 ${d?`<p>NAV ${money(d.nav_paise)} · Available ${money(d.available_paise)} · Fees ${money(d.estimated_fee_paise)} (${d.fee_bps} bps) · One-way reallocation ${pct(d.one_way_reallocation)} · Target distance ${pct(d.target_distance)} · Stock HHI ${d.stock_hhi.toFixed(5)} · Residual above target cash ${money(d.residual_above_target_cash_paise)}</p>`:''}
 ${p.orders.length?table(['Symbol','Side','Whole shares','Price','Fee','Quote age','Reasons'],p.orders.map(o=>[o.symbol,o.side,o.quantity,money(o.price_paise),money(o.estimated_fee_paise),o.quote_age_seconds+'s',o.reasons.join('; ')||'Authority disabled'])):'<p>No proposed trades: required inputs are unavailable or target is unchanged.</p>'}
 ${p.after?`<p>Hypothetical after: cash ${money(p.after.cash_paise)}, NAV ${money(p.after.valuation_paise)}, cash weight ${pct(p.after.cash_weight)}. No account mutation occurred.</p>`:''}
 <details><summary>S1 versus S2 effects on the same account and quotes</summary>${table(['Preview','S1','S2'],[['Status',preview.paired_previews.S1.status,preview.paired_previews.S2.status],['Hypothetical fees',money(preview.paired_previews.S1.diagnostics?.estimated_fee_paise),money(preview.paired_previews.S2.diagnostics?.estimated_fee_paise)],['Hypothetical residual cash',money(preview.paired_previews.S1.after?.cash_paise),money(preview.paired_previews.S2.after?.cash_paise)]])}</details>
 <details><summary>Quote provenance and before/after review</summary><pre>${escape(JSON.stringify({proposal_id:preview.proposal_id,before:p.before,after:p.after,orders:p.orders},null,2))}</pre></details>`;
}
async function get(url,options){const r=await fetch(url,options);const j=await r.json();if(!r.ok)throw Error(j.error?.code||'REQUEST_FAILED');return j;}
function attach(){
 if(location.pathname!='/live-strategies'){document.querySelector('.paper-bridge')?.remove();return;}
 const main=document.querySelector('#main-content');if(!main||document.querySelector('.paper-bridge'))return;
 const panel=document.createElement('section');panel.className='paper-bridge';main.prepend(panel);render();
}
if(typeof document!=='undefined'){
 const sheet=document.createElement('style');sheet.textContent=style;document.head.append(sheet);
 new MutationObserver(attach).observe(document.body,{childList:true,subtree:true});addEventListener('popstate',attach);
 get('/api/v2/paper-strategy-bridge').then(x=>{data=x;attach();render();}).catch(e=>{error=e.message;attach();render();});attach();
}
