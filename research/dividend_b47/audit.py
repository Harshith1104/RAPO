"""Read archived data, reconstruct arithmetic and export an abstaining audit.

No provider calls, model.fit/predict, ledger writes, account initialization,
price back-adjustment or historical experiment reruns.
"""
import io,json,csv
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from research.coverage_b46 import OUT as V1,inspect
from research.qualification_b46.audit import load,schedule
from research.nse_direct_a35.data import screen_symbol,FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from research.rama_rank.core import inputs,FEATURES
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import clock,sha,Ledger
from research.prospective_b45.operator import DB
from .checkpoint import OUT,compare,metadata
from .policy import VERSION

V2=ROOT/'outputs/b4_6/v2'
TCS='https://www.tcs.com/investor-relations/dividend-payment-details'
NSE_TCS='https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=TCS'
NSE_INFY='https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=INFY&tabIndex=equity'
HDFC='https://nsearchives.nseindia.com/corporate/HDFCBANK_18042026150823_SEResultOutcome18042026.pdf'

def official_review():
    """Reviewed web extractions; hashes bind these facts, NOT unreceived PDFs.

    This deliberately does not claim independently downloaded source bytes or
    complete corporate-action coverage. Record dates are never inferred ex-dates.
    """
    facts=[]
    for ex,amount in [('2026-10-14',12.),('2026-07-15',12.),('2026-05-25',31.)]:
        facts.append(dict(symbol='TCS',ex_date=ex,amount=amount,record_date=ex,currency='INR',units='PER_SHARE',ordinary=True,status='EX_AMOUNT_RECORD_CORROBORATED',sources=[NSE_TCS,TCS]))
    facts.append(dict(symbol='INFY',ex_date='2026-06-10',amount=25.,record_date='2026-06-10',currency='INR',units='PER_SHARE',ordinary=True,status='EX_AMOUNT_RECORD_CORROBORATED',sources=[NSE_INFY,'https://www.infosys.com/investors/shareholder-services/dividend-tax.html']))
    for amount,ordinary in [(11.,True),(46.,False)]:
        facts.append(dict(symbol='TCS',ex_date=None,provider_ex_date='2026-01-16',amount=amount,record_date='2026-01-17',currency='INR',units='PER_SHARE',ordinary=ordinary,status='AMOUNT_RECORD_ONLY_EX_DATE_NOT_INDEPENDENTLY_ESTABLISHED',sources=[TCS]))
    facts.append(dict(symbol='HDFCBANK',ex_date=None,provider_ex_date='2026-06-19',amount=13.,record_date='2026-06-19',board_date='2026-04-18',currency='INR',units='PER_SHARE',ordinary=True,status='AMOUNT_RECORD_ONLY_EX_DATE_NOT_INDEPENDENTLY_ESTABLISHED',sources=[HDFC]))
    return dict(schema_version='B47_OFFICIAL_REVIEW_V1',representation='REVIEWED_STRUCTURED_FACTS_FROM_OFFICIAL_WEB_EXTRACTIONS',reviewed_at=clock().isoformat(),source_bytes_sha256=None,facts_sha256=sha(facts),facts=facts,
        limitations='Focused sample, not complete action coverage. Publication/announcement dates not inferred from record dates. Amount corroboration does not verify provider price basis.',
        documentation=[dict(url='https://upstox.com/developer/api-documentation/get-corporate-actions/',finding='Describes action fields; no complete-absence guarantee found'),dict(url='https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/',finding='OHLCV and timestamp schema documented; no dividend adjustment guarantee found')])

def training_audit():
    store=FreeSourceStore();full=store.load_returns(capability=CAPABILITY,as_of='2023-12-31')
    saved=pd.read_parquet(ROOT/'outputs/b4_3/v2/screened_returns.parquet')
    actions=pd.read_parquet(ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet')
    differences=[];samples=[];hashes={}
    references=json.loads((ROOT/'outputs/b4_3/v2/price_unit_samples.json').read_text())
    for s in full:
        path=ROOT/f'research_data/free_sources/v1/normalized/EQ40/{s}.parquet';d=pd.read_parquet(path).set_index('date').sort_index();hashes[str(path.relative_to(ROOT))]=digest(path)
        a=actions[actions.symbol.eq(s)];r,flags=screen_symbol(d,a,full.index)
        actual=full[s];good=r.notna()&actual.notna();delta=(r-actual).abs()
        differences.append(dict(symbol=s,rows=len(r),admitted=int(actual.count()),mask_mismatches=int((r.isna()!=actual.isna()).sum()),max_abs_return_difference=float(delta[good].max()),raw_basis_arithmetic='close/previous_close-1 with excluded intervals; no cash dividend added'))
        for row in [v for v in references if v['symbol']==s]:
            t=pd.Timestamp(row['date']);value=float(d.loc[t,'close'])
            samples.append(dict(symbol=s,date=row['date'],training_source_close=value,nse_close=row['nse_close'],provider_close=row['provider_close'],training_to_nse_ratio=value/row['nse_close'],provider_to_training_ratio=row['provider_close']/value,
                source_sha256=digest(path),nse_sha256=row['nse_sha256'],provider_sha256=row['provider_sha256'],scope='EXACT_SAMPLED_CLOSE_ONLY_NOT_RETURN_OR_HISTORY_CERTIFICATION'))
    common=full[saved.columns];assert common.equals(saved)
    assert all(r['mask_mismatches']==0 and r['max_abs_return_difference']<1e-12 for r in differences),differences
    archived=pd.read_parquet(ROOT/'outputs/b4_2/v1/return_reconciliation.parquet');overlap=[]
    for s,d in archived.groupby('symbol'):
        d=d.assign(date=pd.to_datetime(d.date)).set_index('date');a=full[s].reindex(d.index);b=d.provider_price_return;good=a.notna()&b.notna();diff=(a-b).abs()[good]
        overlap.append(dict(symbol=s,provider_observations=int(b.count()),joint_screened_returns=int(good.sum()),max_abs_return_difference=float(diff.max()),mean_abs_return_difference=float(diff.mean()),within_existing_5bps_threshold=int(diff.le(.0005).sum()),provider_hashes=sorted(d.sha256.unique().tolist()),scope='ACTUAL_TRAINING_ERA_ARCHIVED_PROVIDER_OVERLAP_NOT_INDEPENDENT_CERTIFICATION'))
    spec=json.loads((ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json').read_text())['payload']
    assert all(digest(Path(p))==h for p,h in spec['code_hashes'].items());assert sha(spec['artifact'])==spec['artifact_hash']
    assert digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')==spec['original_artifact_sha256']
    result=dict(schema_version='B47_TRAINING_BASIS_V1',arithmetic_verified=True,independent_whole_training_basis_verified=False,
        basis='EXPLORATORY_EXCHANGE_DERIVED_UNADJUSTED_CLOSE_PRICE_RETURNS_WITH_EVENT_AND_QUALITY_MASKS',total_return=False,dividend_cash_added=False,
        source_run=str(store.run.relative_to(ROOT)),source_period=[str(full.index.min().date()),str(full.index.max().date())],saved36_exact_match=True,
        minimum='126 valid observations in trailing189 slots plus last return,momentum20,vol60; shift1',features=FEATURES,
        reconstruction=differences,official_samples=samples,actual_training_era_provider_overlap=overlap,
        current2026_exact_training_source_overlap_sessions=0,auxiliary2026_comparison='outputs/b4_6/v2/overlap_reconciliation.json',
        frozen_artifact_hash=spec['artifact_hash'],original_model_sha256=spec['original_artifact_sha256'],training_start=spec['training_start'],training_cutoff=spec['training_cutoff'],
        preprocessing=spec['artifact'],processing=spec['code_hashes'],sources=hashes,
        no_fit=True,no_new_model_inference=True,independent_limitations='Official sample closes only; archival corporate actions/publication vintage and full raw unit continuity not independently certified. Constant split scales can leave returns similar without certifying basis.')
    json_new(OUT/'training_basis.json',result)
    return spec,result

def main():
    before=json.loads((OUT/'before.json').read_text());assert not compare(before['files'])['mismatches'];assert metadata()==before['env_metadata']
    witness=Path('/tmp/b47_policy_before.log').read_bytes();assert b'1 failed' in witness and b'ACTION_INTERVAL_EXCLUDED' in witness
    write_new(OUT/'policy_before.log',witness)
    spec,training=training_audit();review=official_review();json_new(OUT/'official_review.json',review)
    prior=json.loads((V2/'qualified_evidence.json').read_text());actions=json.loads((V2/'corporate_actions.json').read_text())
    dates=[d for d in schedule() if d<='2026-10-22'];idx=pd.to_datetime(dates);frames={};flags={};raw={};screened={};rows=[];events=[]
    for old in prior['rows']:
        s=old['symbol'];body,receipt=load(V1/'requests'/f'{s}.daily.2.json');bars,errors=inspect(body,old['instrument_key']);assert not errors
        d=pd.DataFrame([bars[t] for t in dates],index=idx);d['isin']=old['current_isin'];d['prev_close']=np.nan
        # Current key is an observation identifier, NOT independent dated history.
        ev=pd.DataFrame({'ex_date':[e['ex_date'] for e in actions[s]]});r,f=screen_symbol(d,ev,idx)
        frames[s]=d;flags[s]=f;raw[s]=d.close.pct_change(fill_method=None);screened[s]=r
        for e in actions[s]:
            record=dict(e,symbol=s,instrument_key=old['instrument_key'],currency='INR' if 'Rs.' in e['terms'].get('details','') else None,units='PER_SHARE' if 'per share' in e['terms'].get('details','').lower() else None,
                dividend_kind=e['terms'].get('dividend type'),ordinary=e['event_type']=='Dividend' and e['terms'].get('dividend type') in ('Interim','Final'),verification='PROVIDER_REPORTED_ONLY',independent_refs=[],
                actual_price_basis='UNKNOWN',total_return_eligible=False,frozen_treatment='MASK_EX_AND_FOLLOWING_RETURN_NO_CASH_ADDED',affects_frozen_window=bool(e['ex_date'] and dates[-190]<=e['ex_date']<=dates[-1]))
            fact=next((a for a in review['facts'] if a['symbol']==s and a['amount']==e['amount'] and (a.get('ex_date')==e['ex_date'] or a.get('provider_ex_date')==e['ex_date'])),None)
            if fact:record.update(verification=fact['status'],independent_refs=fact['sources'])
            events.append(record)
    # Exact saved36 cross-section, not an opportunistic change to40.
    rpanel=pd.DataFrame({s:screened[s] for s in spec['universe']},index=idx)
    diagnostic_index=idx.append(pd.DatetimeIndex(['2026-10-23']))
    x,eligible=inputs(rpanel.reindex(diagnostic_index))
    actual_index=idx.append(pd.DatetimeIndex(['2026-10-23','2026-10-26']))
    current_x,current_eligible=inputs(rpanel.reindex(actual_index))
    feature_rows=[]
    for old in prior['rows']:
        s=old['symbol'];f=flags[s];window=screened[s].iloc[-189:];ev=[e for e in events if e['symbol']==s and e['affects_frozen_window']];div=[e for e in ev if e['event_type']=='Dividend'];other=[e for e in ev if e['event_type']!='Dividend']
        in_model=s in spec['universe'];numeric=in_model and bool(eligible.loc['2026-10-23',s]) and all(np.isfinite(x[n].loc['2026-10-23',s]) for n in FEATURES)
        blockers=[]
        if not in_model:blockers.append('FROZEN_UNIVERSE_IDENTITY_EXCLUDED')
        if other:blockers.append('COMPLEX_ACTION_REQUIRES_RECONCILIATION')
        if old['unknown_action_dates']:blockers.append('UNRESOLVED_ACTION_DATE')
        blockers+=['BOUNDED_IDENTITY_NOT_INDEPENDENTLY_SUPPORTED','ACTION_COVERAGE_NOT_INDEPENDENTLY_COMPLETE','PROVIDER_PRICE_BASIS_UNKNOWN','TRAINING_INFERENCE_BASIS_NOT_INDEPENDENTLY_VERIFIED']
        if int(window.count())<126:blockers.append('INSUFFICIENT_VALID_RETURNS126_IN189')
        if in_model and not numeric:blockers.append('FROZEN_ROLLING_FEATURE_UNAVAILABLE_AFTER_EVENT_MASK')
        if old['unit_jump_dates']:blockers.append('UNIT_JUMP_REQUIRES_RECONCILIATION')
        if not old['current_cutoff_present']:blockers.append('CURRENT_CUTOFF_2026_10_23_MISSING')
        if s=='TCS':blockers.append('SPECIAL_DIVIDEND_NOT_ORDINARY_CASH_TRANSFORMATION')
        row=dict(symbol=s,instrument_key=old['instrument_key'],raw_closes=old['raw_closes'],aligned_closes=old['calendar_aligned_closes'],consecutive_raw_returns=old['consecutive_raw_returns'],stable_closes=old['completed_stable_closes'],
            valid_screened_returns=int(screened[s].count()),valid_returns_in189=int(window.count()),passes126_in189=bool(window.count()>=126),
            old_screened_consecutive_returns=old['action_screened_trailing_returns'],old_blanket_action_rejected=bool(old['events_in_frozen190']),
            dividend_events=len(div),ordinary_dividends=sum(e['ordinary'] for e in div),special_dividends=sum(e['dividend_kind']=='Special' for e in div),
            dividend_amounts_missing=sum(e['amount'] is None for e in div),independently_reconciled_dividends=sum(e['verification']=='EX_AMOUNT_RECORD_CORROBORATED' for e in div),
            unknown_ex_dates=old['unknown_action_dates'],other_actions=[dict(type=e['event_type'],ex_date=e['ex_date'],ratio=e['ratio']) for e in other],identity_status=old['identity_status'],identity_supported=False,
            price_unit_status=old['unit_status'],price_basis='PRICE_BASIS_UNKNOWN',feature_basis='NOT_INDEPENDENTLY_ESTABLISHED',formula_compatible=True,screening_diagnostic='ORIGINAL_SCREEN_REUSED; current key only, prev_close unavailable; NOT semantic qualification',
            in_frozen_universe=in_model,numeric_features_at_last_observed_cutoff=bool(numeric),latest_completed_session=old['latest_completed_session'],current_cutoff='2026-10-23',current_cutoff_present=old['current_cutoff_present'],
            numeric_features_at_required_cutoff=bool(in_model and current_eligible.loc['2026-10-26',s] and all(np.isfinite(current_x[n].loc['2026-10-26',s]) for n in FEATURES)),
            classification='CORPORATE_ACTION_REQUIRES_RECONCILIATION' if other or any(e['dividend_kind']=='Special' for e in div) else 'PRICE_BASIS_UNKNOWN',
            final_eligible=False,primary_blocker=blockers[0],blockers=blockers)
        rows.append(row)
        if in_model:feature_rows.append(dict(symbol=s,cutoff='2026-10-22',decision_slot='2026-10-23',qualified=False,features={n:float(x[n].iloc[-1][s]) if np.isfinite(x[n].iloc[-1][s]) else None for n in FEATURES}))
    counts=dict(stocks=40,candles=sum(r['raw_closes'] for r in rows),raw127=sum(r['raw_closes']>=127 for r in rows),aligned127=sum(r['aligned_closes']>=127 for r in rows),raw126=sum(r['consecutive_raw_returns']>=126 for r in rows),
        old_no_action_windows=sum(not r['old_blanket_action_rejected'] for r in rows),old_trailing_consecutive126=sum(r['old_screened_consecutive_returns']>=126 for r in rows),valid126_in189=sum(r['passes126_in189'] for r in rows),
        frozen_universe=sum(r['in_frozen_universe'] for r in rows),numeric_screened_features=sum(r['numeric_features_at_last_observed_cutoff'] for r in rows),
        identity_supported=0,action_coverage_complete=0,price_basis_supported=0,semantic_compatibility=0,current_cutoff=sum(r['current_cutoff_present'] for r in rows),current_numeric_features=sum(r['numeric_features_at_required_cutoff'] for r in rows),fully_qualified=0,
        provider_events=len(events),provider_dividends=sum(e['event_type']=='Dividend' for e in events),window_dividends=sum(e['event_type']=='Dividend' and e['affects_frozen_window'] for e in events),
        ex_amount_record_reconciled=sum(e['verification']=='EX_AMOUNT_RECORD_CORROBORATED' for e in events),partial_amount_record_reconciled=sum(e['verification']=='AMOUNT_RECORD_ONLY_EX_DATE_NOT_INDEPENDENTLY_ESTABLISHED' for e in events))
    ledger=Ledger.readonly(DB);ev=ledger.events();assert not any(e['kind'] in ('PREDICTION','SCORE') for e in ev)
    source_hashes={p:digest(ROOT/p) for p in ['outputs/b4_6/v2/qualified_evidence.json','outputs/b4_6/v2/corporate_actions.json','outputs/b4_6/v2/normalized_bars.json','outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json','outputs/b4_3/v2/screened_returns.parquet','outputs/b4_2/v1/return_reconciliation.parquet','outputs/b4_3/v2/price_unit_samples.json']}
    source_hashes.update(prior['source_hashes']);source_hashes.update(training['sources'])
    json_new(OUT/'corporate_actions.json',events);json_new(OUT/'eligibility_matrix.json',rows);json_new(OUT/'numerical_features_NOT_QUALIFIED.json',feature_rows)
    json_new(OUT/'funnel.json',counts)
    preview=dict(status='ABSTAIN',eligible_stocks=0,minimum_stocks=15,cutoff='2026-10-23',requested_signal_session='2026-10-26',no_model_inference=True,prediction=None,blockers=sorted(set(b for r in rows for b in r['blockers'])))
    public=dict(schema_version='B47_PUBLIC_V1',policy_version=VERSION,recorded_at=clock().isoformat(),counts=counts,rows=rows,preview=preview,recorder='OFF',genuine_predictions=0,genuine_outcomes=0,
        pnl=None,model_hash=spec['artifact_hash'],original_model_sha256=spec['original_artifact_sha256'],model_unchanged=True,source_hashes=source_hashes,
        correction='Event-local screening replaces blanket ordinary-dividend rejection in this read-only qualification version. Frozen features/masks and independent evidence gates unchanged.',
        deployment='READ_ONLY_AUDIT_NOT_RECORDER_AUTHORIZATION',official_review=review,no_market_requests=True,no_training=True)
    json_new(OUT/'public_evidence.json',public);json_new(OUT/'public_manifest.json',dict(schema_version='B47_MANIFEST_V1',file='public_evidence.json',sha256=digest(OUT/'public_evidence.json')))
    buf=io.StringIO();columns=[k for k in rows[0] if k not in ('blockers','other_actions')];writer=csv.DictWriter(buf,fieldnames=columns);writer.writeheader();writer.writerows({k:r[k] for k in columns} for r in rows);write_new(OUT/'eligibility_matrix.csv',buf.getvalue().encode())
    print(json.dumps(counts,indent=2));print('ABSTAIN: no model inference, no ledger mutations, no provider requests')

if __name__=='__main__':main()
