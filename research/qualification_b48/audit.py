"""Execute the40-stock, new-current-cutoff audit over original and fresh evidence."""
import csv,io,json
from pathlib import Path
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from research.coverage_b46 import OUT as OLD,inspect as old_inspect
from research.qualification_b46.audit import load,schedule,action_events
from research.nse_direct_a35.data import screen_symbol
from research.rama_rank.core import inputs,FEATURES
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import clock,sha,Ledger
from research.prospective_b45.operator import DB
from .prepare import OUT
from .core import PROCESSING,reconcile_events,stable_pair

def read_new(path):
    m=json.loads(path.read_text());p=ROOT/m['file'];assert digest(p)==m['sha256'];return json.loads(p.read_text()),m

def fresh_bars(body,key):
    from research.prospective_b45.data import normalize
    if body.get('status')!='success' or not isinstance(body.get('data',{}).get('candles'),list):raise ValueError('invalid daily envelope')
    result={}
    for v in body['data']['candles']:
        b=normalize(v,key);t=b['session_date']
        if not '2026-10-13'<=t<='2026-10-23' or t in result:raise ValueError('range/duplicate')
        result[t]=b
    return result

def main():
    old=json.loads((ROOT/'outputs/b4_7/v1/public_evidence.json').read_text());prior={r['symbol']:r for r in old['rows']};plan=json.loads((OUT/'evidence_plan.json').read_text())
    review=json.loads((OUT/'official_facts.json').read_text());facts=list(review['facts']);master=json.loads((OUT/'current_identity.json').read_text());anchor=json.loads((OUT/'price_anchor_comparison.json').read_text())
    previous_review=ROOT/'outputs/b4_7/v1/official_review.json'
    for f in json.loads(previous_review.read_text())['facts']:
        facts.append(dict(f,event_type='Dividend',source_url=f['sources'][0],evidence_sha256=digest(previous_review),evidence_file=str(previous_review.relative_to(ROOT)),reused_sealed_B47=True))
    spec=json.loads((ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json').read_text())['payload']
    assert all(digest(Path(p))==h for p,h in spec['code_hashes'].items()) and sha(spec['artifact'])==spec['artifact_hash']
    assert digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')==spec['original_artifact_sha256']
    dates=schedule();index=pd.to_datetime(dates);window=dates[-190:];cut=dates[-1];signal='2026-10-26';assert cut=='2026-10-23'
    old_actions=json.loads((ROOT/'outputs/b4_6/v2/corporate_actions.json').read_text());normal=[];rows=[];event_audit=[];panel={};revisions=[];sources={};missing_requests=[]
    for s,row in prior.items():
        key=row['instrument_key'];body,meta=load(OLD/'requests'/f'{s}.daily.2.json');bars,errors=old_inspect(body,key);assert not errors
        provider=old_actions[s];availability=[meta['retrieved_at']];current=False;latest='2026-10-22';refreshed=False
        rp=[OUT/'requests'/f'{s}.daily.{n}.json' for n in (1,2)]
        if all(p.exists() and json.loads(p.read_text()).get('file') for p in rp):
            b1,m1=read_new(rp[0]);b2,m2=read_new(rp[1]);a,b=fresh_bars(b1,key),fresh_bars(b2,key);refreshed=True;availability+=[m1['retrieved_at'],m2['retrieved_at']]
            current=stable_pair(a,b,m1,m2,cut)
            for t,v in b.items():
                if t in bars and bars[t]!=v:revisions.append(dict(symbol=s,session=t,previous=bars[t],current=v,source_sha256=m2['sha256']))
                if stable_pair(a,b,m1,m2,t):bars[t]=v
            if current:latest=cut
            ap=OUT/'requests'/f'{s}.actions.1.json'
            if ap.exists() and json.loads(ap.read_text()).get('file'):
                act,am=read_new(ap);provider=action_events(act,am);availability.append(am['retrieved_at'])
        else:missing_requests.append(s)
        events=reconcile_events(provider,facts,s);event_audit+=events
        d=pd.DataFrame([bars.get(t,{}) for t in dates],index=index)
        for col in ['open','high','low','close','volume']:d[col]=pd.to_numeric(d[col],errors='coerce')
        d['isin']=key.split('|')[1];d['prev_close']=np.nan
        r,flags=screen_symbol(d,pd.DataFrame({'ex_date':[e.get('ex_date') for e in events]}),index)
        panel[s]=r;valid=int(r.iloc[-189:].count());matched=next(v for v in anchor['comparisons'] if v['symbol']==s)
        newevents=[e for e in events if e.get('ex_date') and window[0]<=e['ex_date']<=cut]
        conflicts=[e for e in newevents if e['reconciliation']=='EX_DATE_CONFLICT'];known=sum(e['reconciliation'] in ('OFFICIAL_TERMS_CORROBORATED','OFFICIAL_RECORD_DATE_CORRECTED','SUPPLEMENTED_OFFICIAL_EVENT') for e in newevents)
        identity=master['report'][s].get('current_identity');current_identity=bool(identity and identity['instrument_key']==key)
        blockers=[]
        if s not in spec['universe']:blockers.append('OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE')
        if not current_identity:blockers.append('CURRENT_IDENTITY_CHANGED_OR_UNAVAILABLE')
        blockers+=['NO_SUPPORTED_IDENTITY_INTERVAL_'+window[0]+'_TO_'+cut,'NO_INDEPENDENT_RAW_BASIS_INTERVAL_'+window[0]+'_TO_'+cut]
        if conflicts:blockers.append('OFFICIAL_PROVIDER_EX_DATE_CONFLICT')
        if any(not e.get('ex_date') for e in events):blockers.append('UNRESOLVED_ACTION_EX_DATE')
        blockers.append('CURRENT_WINDOW_ACTION_COVERAGE_INSUFFICIENT; KNOWN_EVENTS_ARE_NOT_A_COMPLETE_DATE_LIST')
        if valid<126:blockers.append('INSUFFICIENT_VALID126_IN189')
        if not current:blockers.append('CURRENT_COMPLETED_2026_10_23_NOT_OBSERVED_TWICE')
        rowout=dict(symbol=s,isin=key.split('|')[1],instrument_key=key,investigation='PRIMARY24' if s in plan['primary_cohort'] else 'EXPANSION12' if s in spec['universe'] else 'VISIBLE_EXCLUDED4',
            feature_window=[window[0],cut],raw_closes=len(bars),aligned_closes=sum(t in bars for t in dates),valid_masked_returns=valid,
            current_identity=current_identity,identity_continuity=False,identity_status='DATED_CURRENT_AND_CORROBORATIVE_ANCHORS_NOT_FULL_EFFECTIVE_INTERVAL',
            identity_points=[v for v in review['identity_observations'] if v['symbol']==s],unit_anchor_agrees=matched['max_abs_ohlc_difference']<=.011,
            unit_consistency_evidence=matched,source_compatibility=False,price_basis_status='CORROBORATIVE_SINGLE_DATE_ORIGIN_UNVERIFIED; NO_SUPPORTED_INTERVAL',
            corporate_action_events=len(newevents),official_reconciled_events=known,official_provider_conflicts=len(conflicts),action_coverage=False,
            action_status='EVENT_TERMS_RECONCILED_BUT_DATE_COVERAGE_INCOMPLETE' if known else 'PROVIDER_ONLY_OR_UNRESOLVED_EVENT_TERMS',
            missing_event_requirements=[dict(type=e['event_type'],ex_date=e.get('ex_date'),amount=e.get('amount'),reason=e['reconciliation'],source=e.get('source')) for e in newevents if e['reconciliation'] not in ('OFFICIAL_TERMS_CORROBORATED','OFFICIAL_RECORD_DATE_CORRECTED','SUPPLEMENTED_OFFICIAL_EVENT')],
            current_completed_bar=current,latest_completed_session=latest,cutoff=cut,refreshed=refreshed,source_availability=max(availability),earliest_valid_inference_timestamp=None,
            timestamp_rule='After last consumed observation and validation, before next session opens; no original historical-publication requirement',
            mathematical_history_valid=valid>=126,exact_features_finite=False,data_qualified=False,final_eligible=False,blockers=blockers,first_blocker=blockers[0],
            evidence_links=sorted(set([e['source_url'] for e in facts if e['symbol']==s]+[v['source_url'] for v in review['identity_observations'] if v['symbol']==s])),
            no_lifetime_identity_or_action_rejection=True)
        rows.append(rowout)
        for t in dates:
            if t in bars:normal.append(dict(symbol=s,**bars[t],qualified=False,current_stable=t==cut and current))
    # Numerical diagnostic only; no unqualified stock is passed to Ridge.
    returns=pd.DataFrame({s:panel[s] for s in spec['universe']},index=index)
    x,elig=inputs(returns.reindex(index.append(pd.DatetimeIndex([signal]))))
    for r in rows:
        s=r['symbol'];r['exact_features_finite']=bool(s in spec['universe'] and elig.loc[signal,s] and all(np.isfinite(x[n].loc[signal,s]) for n in FEATURES))
        if not r['exact_features_finite']:r['blockers'].append('CURRENT_FROZEN_FEATURES_NONFINITE_OR_UNIVERSE_EXCLUDED')
    counts=dict(stocks=40,raw_history=sum(r['raw_closes']>=127 for r in rows),calendar_history=sum(r['aligned_closes']>=127 for r in rows),
        valid_masked_history=sum(r['mathematical_history_valid'] for r in rows),current_identity=sum(r['current_identity'] for r in rows),identity_continuity=0,
        unit_anchor_matches=sum(r['unit_anchor_agrees'] for r in rows),price_basis_compatible=0,action_coverage=0,
        known_events_reconciled_securities=sum(r['official_reconciled_events']>0 for r in rows),current_completed=sum(r['current_completed_bar'] for r in rows),numerical_frozen_features=sum(r['exact_features_finite'] for r in rows),
        data_qualified=0,fully_qualified=0,official_full_new_dividends=sum(f['event_type']=='Dividend' and f.get('ex_date') is not None for f in review['facts']),official_missing_provider_events=sum(e['reconciliation']=='SUPPLEMENTED_OFFICIAL_EVENT' for e in event_audit),
        refreshed_stocks=sum(r['refreshed'] for r in rows),distinct_observed_bars=len(normal),prior_bars=7920,new_distinct_bars=len(normal)-7920,provider_revisions=len(revisions))
    protocol=dict(schema_version='B48_PROTOCOL_DRAFT_V1',processing_version=PROCESSING,status='PREPARED_NOT_APPROVED_INPUT_GATES_FAILED',prepared_at=clock().isoformat(),
        model_hash=spec['artifact_hash'],original_model_sha256=spec['original_artifact_sha256'],feature_names=FEATURES,universe=spec['universe'],minimum_stocks=15,minimum_history=126,
        input_basis='UNADJUSTED_CLOSE_PRICE_RETURN',screening='Unchanged screen_symbol quality checks, action ex and following return; no cash or price adjustment',
        change_from_B45='Inputs/eligibility may change via event-local masks and corrected event coverage; coefficient and forecast arithmetic unchanged. Not covered by old freeze.',
        historical_training_disclosures='Exploratory dataset, retrospective vintage and survivor bias unresolved; no historical certification or new alpha claim',
        publication_rule='Fresh retrieval and review before preview suffice prospectively; do not backdate historical publication or predictions',
        horizon=20,cadence='Operator after stable completed close and before next qualified NSE session opens',comparator='Same-input20-session momentum',statistics=spec['statistics'],
        outcome_policy='20 explicit qualified session closes; event/identity/revision failures cause no score, not assumed total return or fills',
        activation='OFF; separate operator approval and new append-only processing commitment required',registered_in_genuine_ledger=False,
        input_gate_required=True,preview_only=True,account_writes=False,broker_orders=False)
    protocol['code_hashes']={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),Path(__file__).with_name('core.py')]};protocol['old_processing_hashes']=spec['code_hashes']
    preview=dict(schema_version='B48_ABSTENTION_V1',recorded_at=clock().isoformat(),status='ABSTAIN',fully_qualified=0,minimum_stocks=15,cutoff=cut,signal_session=signal,scores=None,
        reason='No independently supported full-window identity and raw-price adjustment basis; scoped action coverage incomplete. Current cutoff acquired but is not sufficient.',no_real_model_inference=True,
        model_hash=spec['artifact_hash'],processing_version=PROCESSING,recorder='OFF',genuine_predictions=0,genuine_outcomes=0,no_backfill=True)
    ledger=Ledger.readonly(DB);ev=ledger.events();assert not any(e['kind'] in ('PREDICTION','SCORE') for e in ev)
    for name,value in [('qualification_matrix.json',rows),('corporate_action_reconciliation.json',event_audit),('funnel.json',counts),('source_revisions.json',revisions),('normalized_bars.json',normal),('protocol_draft.json',protocol),('inference_receipt.json',preview)]:json_new(OUT/name,value)
    # Register original received bytes and separately labelled extraction facts.
    register=[]
    for p in sorted((OUT/'requests').glob('*.json')):
        m=json.loads(p.read_text());register.append(dict(receipt=str(p.relative_to(ROOT)),receipt_sha256=digest(p),**m))
        sources[str(p.relative_to(ROOT))]=digest(p)
        if m.get('file'):sources[m['file']]=m['sha256']
    for p in sorted((OUT/'web').glob('*')):sources[str(p.relative_to(ROOT))]=digest(p)
    for p in [OUT/n for n in ['evidence_plan.json','official_facts.json','current_identity.json','price_anchor_comparison.json','qualification_matrix.json','corporate_action_reconciliation.json','protocol_draft.json','inference_receipt.json']]:sources[str(p.relative_to(ROOT))]=digest(p)
    sources.update({str(Path(p).relative_to(ROOT)):h for p,h in spec['code_hashes'].items()});sources['outputs/b4_3/v2/models/ridge_2023.json']=spec['original_artifact_sha256']
    json_new(OUT/'source_evidence_register.json',dict(schema_version='B48_SOURCE_REGISTER_V1',provider_and_direct_requests=register,official_facts=review,source_hashes=sources,
        no_permission_inferred_from_download_link=True,local_anchor='Prior source-origin gate retained; corroboration only',no_secret_material=True))
    public=dict(schema_version='B48_PUBLIC_V1',recorded_at=clock().isoformat(),counts=counts,rows=rows,cutoff=cut,next_signal=signal,preview=preview,
        recorder='OFF',genuine_predictions=0,genuine_outcomes=0,pnl=None,predictive_edge='NOT_ESTABLISHED',tradable_alpha='NOT_ESTABLISHED',trading='NOT_AUTHORIZED',
        model_hash=spec['artifact_hash'],processing_version=PROCESSING,source_hashes=sources,cohort=plan['primary_cohort'],expansion=plan['expansion_order'],
        before_after=dict(before=old['counts'],after=counts),protocol_status=protocol['status'])
    json_new(OUT/'public_evidence.json',public);json_new(OUT/'public_manifest.json',dict(schema_version='B48_MANIFEST_V1',file='public_evidence.json',sha256=digest(OUT/'public_evidence.json')))
    buf=io.StringIO();fields=['symbol','isin','feature_window','raw_closes','valid_masked_returns','current_identity','identity_continuity','unit_anchor_agrees','source_compatibility','official_reconciled_events','action_coverage','exact_features_finite','current_completed_bar','latest_completed_session','earliest_valid_inference_timestamp','first_blocker','blockers','final_eligible'];w=csv.DictWriter(buf,fieldnames=fields);w.writeheader();w.writerows({k:r[k] for k in fields} for r in rows);write_new(OUT/'qualification_matrix.csv',buf.getvalue().encode())
    print(json.dumps(counts,indent=2));print('ABSTAIN; no model inference, no genuine ledger writes, no account mutation')

if __name__=='__main__':main()
