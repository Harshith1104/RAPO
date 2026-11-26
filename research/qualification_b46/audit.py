"""Deterministic independent checks; structural success never implies certification."""
import json
from datetime import datetime,timedelta,date
from pathlib import Path
import numpy as np
import pandas as pd
from research.coverage_b46 import OUT as V1,START,END,ordered,universe,sessions as old_sessions,inspect
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import sha,instant,clock,Ledger
from research.prospective_b45.operator import DB
from research.prospective_b45.service import ResearchService
from research.rama_rank.core import FEATURES,inputs
from paper_trading.b3_config import ROOT
from .prepare import OUT

EXCLUDED={'BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND'}
def schedule():
    days=set(old_sessions());days.discard('2026-01-15');days.add('2026-02-01')
    return sorted(days)
def load(receipt,base=V1):
    r=json.loads(Path(receipt).read_text());p=base/r['file'];raw=p.read_bytes()
    if digest(p)!=r['sha256']:raise ValueError('source hash mismatch')
    return json.loads(raw),r
def action_events(body,receipt):
    if body.get('status')!='success' or not isinstance(body.get('data'),list):raise ValueError('invalid action envelope')
    results=[]
    for a in body['data']:
        fields={d['name'].lower():d['value'] for d in a.get('event_details',[])}
        def parsed(value):
            try:return datetime.strptime(value,'%d %b %Y').date().isoformat() if value else None
            except (ValueError,TypeError):return None
        ex=next((parsed(v) for k,v in fields.items() if k.startswith('ex ') and parsed(v)),None)
        results.append(dict(event_type=a.get('name'),announcement_date=parsed(fields.get('announcement date')),ex_date=ex,record_date=parsed(fields.get('record date')),
            effective_date=parsed(fields.get('effective date')),amount=a.get('amount'),ratio=a.get('ratio'),terms=fields,
            source=receipt['url'],source_sha256=receipt['sha256'],retrieved_at=receipt['retrieved_at'],independently_known_publication_at=None,
            adjustment_applied=False,policy='EXCLUDE_EX_AND_FOLLOWING_RETURN; FROZEN_SERVICE_EXCLUDES_ACTION_CROSSING_WINDOW'))
    return results
def longest_run(dates,bars,invalid=()):
    run=best=0;segments=[];start=None
    for d in dates:
        if d in bars and d not in invalid:
            if not run:start=d
            run+=1;best=max(best,run)
        else:
            if run:segments.append(dict(start=start,end=previous,closes=run,returns=max(run-1,0)))
            run=0
        previous=d
    if run:segments.append(dict(start=start,end=dates[-1],closes=run,returns=max(run-1,0)))
    return best,run,segments
def classify_reasons(row):
    reasons=[]
    if row['calendar_aligned_closes']<127 or row['consecutive_raw_returns']<126:reasons.append('INSUFFICIENT_CONSECUTIVE_HISTORY')
    if row['missing_in_feature_window']:reasons.append('REQUIRED_SESSION_GAP')
    if row['identity_status']!='SUPPORTED':reasons.append('KNOWN_ISIN_CHAIN_EXCLUDED' if row['symbol'] in EXCLUDED else 'BOUNDED_IDENTITY_WINDOW_NOT_INDEPENDENTLY_SUPPORTED')
    if row['events_in_candidate127']:reasons.append('DOCUMENTED_ACTION_IN_CANDIDATE_WINDOW')
    elif row['unknown_action_dates']:reasons.append('UNRESOLVED_ACTION_DATE')
    if row['unit_jump_dates']:reasons.append('UNIT_JUMP_REQUIRES_RECONCILIATION')
    if row['price_basis']!='VERIFIED_CONSISTENT_PRICE_RETURN':reasons.append('PROVIDER_ADJUSTMENT_BASIS_NOT_VERIFIED_AGAINST_TRAINING_SOURCE')
    if not row['frozen_features_compatible']:reasons.append('FROZEN_FEATURE_SEMANTICS_NOT_VERIFIED')
    if not row['current_cutoff_present']:reasons.append('CURRENT_CUTOFF_2026_10_23_MISSING')
    return reasons
def main():
    OUT.mkdir(parents=True,exist_ok=True);cal=schedule();cut=END;latest='2026-10-22';available=cal[:cal.index(latest)+1];window=available[-190:];candidate=available[-127:];current_window=cal[-190:]
    sources={};rows=[];all_events={};closes={};normal=[]
    frozen_path=ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json';f=json.loads(frozen_path.read_text());spec=f['payload']
    code_valid=all(digest(Path(p))==h for p,h in spec['code_hashes'].items());assert code_valid and sha(spec['artifact'])==spec['artifact_hash']
    old_actions=json.loads((ROOT/'outputs/b4_5/v1/snapshots/final-v1/source_availability.json').read_text())['sources']
    historical={r['symbol']:r for r in json.loads((ROOT/'outputs/b4_3/v2/observed_identity_mapping.json').read_text())}
    vendor_bounds=[]
    for symbol in ordered():
        key=universe()[symbol]['current_identity']['instrument_key'];snapshots=[];receipts=[];errors=[]
        for n in (1,2):
            rp=V1/'requests'/f'{symbol}.daily.{n}.json';body,receipt=load(rp);bars,err=inspect(body,key);snapshots.append(bars);receipts.append(receipt);errors+=err
            sources[str(rp.relative_to(ROOT))]=digest(rp);sources[str((V1/receipt['file']).relative_to(ROOT))]=receipt['sha256']
        b=snapshots[-1];best,trailing,segments=longest_run(available,b);closes[symbol]=[b[d]['close'] if d in b else np.nan for d in available]
        rp=V1/'requests'/f'{symbol}.actions.1.json'
        if rp.exists():body,r=load(rp);sources[str(rp.relative_to(ROOT))]=digest(rp);sources[str((V1/r['file']).relative_to(ROOT))]=r['sha256']
        else:
            r=next(e['payload'] for e in old_actions if e['payload'].get('symbol')==symbol and e['payload'].get('kind')=='actions');path=ROOT/r['path'];assert digest(path)==r['payload_hash'];body=json.loads(path.read_text());r=r|dict(sha256=r['payload_hash']);sources[str(path.relative_to(ROOT))]=r['sha256']
        events=action_events(body,r);all_events[symbol]=events;invalid=set()
        for e in events:
            d=e['ex_date']
            if d in cal:
                invalid.add(d);idx=cal.index(d)
                if idx+1<len(cal):invalid.add(cal[idx+1])
        screened_best,screened_tail,screened_segments=longest_run(available,b,invalid)
        jumps=[d for p,d in zip(available,available[1:]) if p in b and d in b and abs(b[d]['close']/b[p]['close']-1)>.30]
        stable_dates=[]
        for d,bar in b.items():
            same=snapshots[0].get(d)==bar
            after=instant(d+'T16:00:00+05:30')
            if same and all(instant(r['retrieved_at'])>=after for r in receipts) and (instant(receipts[1]['retrieved_at'])-instant(receipts[0]['retrieved_at'])).total_seconds()>=2:stable_dates.append(d)
            normal.append(dict(symbol=symbol,**bar,source_sha256=receipts[-1]['sha256'],completion_qualified=d in stable_dates,source_published_at=None))
        row=dict(symbol=symbol,instrument_key=key,current_isin=key.split('|')[1],current_identity_valid=True,
            raw_closes=len(b),structural_closes=len(b),rejected_records=len(errors),calendar_aligned_closes=sum(d in cal for d in b),
            consecutive_raw_closes=best,consecutive_raw_returns=max(best-1,0),action_screened_trailing_closes=screened_tail,action_screened_trailing_returns=max(screened_tail-1,0),
            action_screened_intervals=screened_segments,completed_stable_closes=len(stable_dates),latest_completed_session=max(stable_dates) if stable_dates else None,
            candidate_interval=[candidate[0],candidate[-1]],frozen_190_window=[window[0],window[-1]],current_feature_window=[current_window[0],current_window[-1]],
            identity_status='KNOWN_HISTORICAL_CURRENT_ISIN_MISMATCH' if symbol in EXCLUDED else 'PROVISIONAL_SAME_KEY_NO_DATED_2026_CONTINUITY_DOCUMENT',
            historical_isins=historical[symbol]['observed_historical_isins'],identity_accepted_interval=None,
            events_in_candidate127=[e for e in events if e['ex_date'] and candidate[0]<=e['ex_date']<=candidate[-1]],
            events_in_frozen190=[e for e in events if e['ex_date'] and window[0]<=e['ex_date']<=window[-1]],unknown_action_dates=sum(e['ex_date'] is None for e in events),
            action_status='OBSERVED_EVENTS_REVIEWED_NOT_ADJUSTMENT_CERTIFIED',unit_jump_dates=jumps,unit_status='NO_LARGE_JUMP_DETECTED' if not jumps else 'SUSPECT_DISCONTINUITY',price_basis='UNKNOWN_PROVIDER_POLICY',
            current_cutoff_present=cut in b,missing_in_feature_window=[d for d in window if d not in b],current_missing_sessions=[d for d in current_window if d not in b],
            before_missing=sorted(set(old_sessions())-set(b)),before_unexpected=sorted(set(b)-set(old_sessions())),after_missing=sorted(set(cal)-set(b)),after_unexpected=sorted(set(b)-set(cal)),
            frozen_features_compatible=False,final_eligible=False,review_state='REVIEWED_BLOCKED',source_refs=[receipts[-1]['url'],r['url']],numeric_features_finite=False,
            snapshot_revised=snapshots[0]!=snapshots[1])
        row['blockers']=classify_reasons(row);row['first_blocker']=row['blockers'][0] if row['blockers'] else None;rows.append(row)
        vp=ROOT/f'research_data/normalized/daily/aswinv90/{symbol}.parquet';vendor=pd.read_parquet(vp);dates=pd.to_datetime(vendor['date'] if 'date' in vendor else vendor.index)
        vendor_bounds.append(dict(symbol=symbol,start=str(dates.min().date()),end=str(dates.max().date()),overlap_sessions=len(set(str(d.date()) for d in dates)&set(b)),source_hash=digest(vp)));sources[str(vp.relative_to(ROOT))]=digest(vp)
    # Numerical availability only: do NOT run Ridge on unqualified inputs.
    panel=pd.DataFrame({s:closes[s] for s in spec['universe']},index=pd.to_datetime(available));returns=panel.pct_change(fill_method=None)
    returns=returns.reindex(returns.index.append(pd.DatetimeIndex(['2026-10-23'])))
    x,elig=inputs(returns);numeric={s:all(np.isfinite(x[n].loc['2026-10-23',s]) for n in FEATURES) and bool(elig.loc['2026-10-23',s]) for s in panel}
    for row in rows:row['numeric_features_finite']=bool(numeric.get(row['symbol'],False))
    counts=dict(raw127=sum(r['raw_closes']>=127 for r in rows),calendar127=sum(r['calendar_aligned_closes']>=127 and not r['after_unexpected'] for r in rows),consecutive126=sum(r['consecutive_raw_returns']>=126 for r in rows),
        action_screened_consecutive126=sum(r['action_screened_trailing_returns']>=126 for r in rows),identity_supported=sum(r['identity_status']=='SUPPORTED' for r in rows),
        current_identity=sum(r['current_identity_valid'] for r in rows),no_large_unit_jump=sum(not r['unit_jump_dates'] for r in rows),observed_action_in_candidate=sum(bool(r['events_in_candidate127']) for r in rows),
        numerical_features=sum(r['numeric_features_finite'] for r in rows),action_unit_basis_supported=sum(r['price_basis']=='VERIFIED_CONSISTENT_PRICE_RETURN' and not r['events_in_frozen190'] for r in rows),
        feature_compatible=sum(r['frozen_features_compatible'] for r in rows),current_cutoff=sum(r['current_cutoff_present'] for r in rows),fully_qualified=sum(r['final_eligible'] for r in rows))
    feature_notes={'ret1':'r[t-1]','ret5':'compound5 complete returns','momentum20':'compound20 complete returns','logsum60':'log1p sum60 slots,min50','vol20':'sample SD20,min15','vol60':'sample SD60,min50',
        'downside20':'RMS negative return20,min15','beta60':'stock/cross-sectional basket covariance60,min50 divided by basket variance','relative20':'stock20 return minus basket20 return','momentum_rank':'cross-sectional percentile rank20 return',
        'volatility_rank':'cross-sectional percentile volatility rank','market20':'compound20 equal-weight basket returns; >=15 observations','market_vol20':'sample SD20 basket returns','breadth':'positive/count current return cross-section','dispersion':'sample cross-sectional SD'}
    compatibility=[dict(name=n,order=i,formula=feature_notes[n],mathematics='EXACTLY_COMPATIBLE: unchanged production core',units='dimensionless' if n in ('beta60','momentum_rank','volatility_rank','breadth') else 'daily decimal price-return derived',
        frequency='NSE session daily',availability='one-session shifted; actual retrieval before new inference only',volume_requirement=False,external_benchmark=False,
        preprocessing='Saved training-only medians/indicator/scale; no new fit',semantic_status='NOT YET VERIFIED',reason='2026 provider adjustment/event screening basis not reconciled to2017-2020 screened exchange-derived training returns') for i,n in enumerate(FEATURES)]
    calendar=dict(version='B46_NSE_CM_2026_RECONCILED_V2',sources=[json.loads((OUT/'official'/f'CMTR{n}.json').read_text()) for n in ('71775','72260','72349')],
        sessions=[dict(session_date=d,type='SPECIAL' if d=='2026-02-01' else 'REGULAR',start=d+'T09:15:00+05:30',end=d+'T15:30:00+05:30',status='HISTORICAL_SCHEDULE_CONFIRMED') for d in cal],
        corrections=[dict(date='2026-01-15',classification='HOLIDAY',source='CMTR72260'),dict(date='2026-02-01',classification='SPECIAL_LIVE_SESSION',source='CMTR72349')],future_sessions_status='NOT_ASSUMED_REALIZED; FUTURE_CALENDAR_EXTENSION_REQUIRED',
        latest_source_session=latest,requested_cutoff=cut,additional_discrepancies=sorted(set(d for r in rows for d in r['after_unexpected'])),remaining_missing=sorted(set(d for r in rows for d in r['after_missing'])))
    def save(name,value):json_new(OUT/name,value)
    save('calendar.json',calendar);save('corporate_actions.json',all_events);save('identity_matrix.json',[{k:r[k] for k in ('symbol','instrument_key','historical_isins','candidate_interval','current_feature_window','identity_status','identity_accepted_interval','source_refs')} for r in rows])
    save('qualification_matrix.json',rows);save('funnel.json',counts);save('normalized_bars.json',normal);save('feature_compatibility.json',compatibility);save('source_overlap.json',vendor_bounds)
    save('model_hashes.json',dict(freeze_record_hash=f['record_hash'],model_artifact_hash=spec['artifact_hash'],original_model_sha256=spec['original_artifact_sha256'],code_verified=code_valid,feature_names=FEATURES,training_start=spec['training_start'],training_cutoff=spec['training_cutoff'],processing=spec['code_hashes']))
    status=ResearchService(Ledger.readonly(DB)).status();assert status['mode']=='OFF' and status['genuine_predictions']==0
    preview=dict(status='ABSTAIN',requested_signal_session='2026-10-26',cutoff=END,eligible_stocks=counts['fully_qualified'],minimum_stocks=15,blockers=sorted(set(x for r in rows for x in r['blockers'])),prediction=None,model_hash=spec['artifact_hash'],no_model_inference=True,mode=status['mode'])
    save('inference_preview.json',preview);save('recorder_state.json',status)
    for p in (OUT/'official').glob('*'):sources[str(p.relative_to(ROOT))]=digest(p)
    sources[str(frozen_path.relative_to(ROOT))]=digest(frozen_path)
    public=dict(schema_version='B46_PUBLIC_V2',provider='Authorized Upstox daily history',start=START,end=END,stocks=40,candles=len(normal),latest_completed_session=latest,
        requested_cutoff=END,counts=counts,rows=rows,calendar=calendar,feature_compatibility=compatibility,preview=preview,model=dict(version=spec['version'],freeze_hash=f['record_hash'],artifact_hash=spec['artifact_hash'],training_cutoff=spec['training_cutoff'],feature_count=15),
        revisions=sum(r['snapshot_revised'] for r in rows),recorder='OFF',genuine_predictions=0,genuine_outcomes=0,trading='NOT AUTHORIZED',prospective_ic=None,pnl=None,
        explanation='Calendar repaired; raw consecutive returns are not adjustment-qualified returns. Exact formulas are available but feature semantics/current cutoff remain unsupported.',source_hashes=sources)
    save('public_evidence.json',public);save('public_manifest.json',dict(schema_version='B46_MANIFEST_V2',file='public_evidence.json',sha256=digest(OUT/'public_evidence.json')))
    print(json.dumps(counts,indent=2));print('Candidate127',candidate[0],candidate[-1],'frozen190',window[0],window[-1])
if __name__=='__main__':main()
