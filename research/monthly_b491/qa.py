"""Exclusive real historical dry-run and isolated synthetic production-path QA."""
import copy
from pathlib import Path

import numpy as np
import pandas as pd

from research.nse_data_recovery.controls import digest,json_new
from research.prospective_b45.ledger import clock,instant,sha
from research.protocol_b49.registry import read,OLD as B48,SPEC
from research.protocol_b49.core import ranks,target_weights
from research.rama_rank.core import FEATURES,inputs
from research.qualification_b48.core import frozen_preview
from .evidence import ROOT,OUT
from .calendar import closed_calendar
from .registry import current_protocol,default_paths
from .fixtures import reference,fixture,approved_adapter
from .ingress import load_snapshot
from .evaluation import evaluate


def real_bundle(folder):
    folder.mkdir(parents=True,exist_ok=False);wrappers=folder/'receipt_adapters';wrappers.mkdir()
    matrix=read(B48/'forty_stock_evidence_matrix.json')
    reviews={r['symbol']:r for r in read(B48/'interval_price_identity_review.json')}
    refs=[reference(B48/n) for n in ['interval_price_identity_review.json','source_authentication_table.json']]
    def wrap(path,base,s,n,label):
        old=read(path);payload=ROOT/old['file'] if old['file'].startswith('outputs/') else base/old['file']
        assert digest(payload)==old['sha256']
        file=wrappers/(s+f'.{label}{n}.json')
        json_new(file,dict(namespace='REAL_OBSERVATION',source_url=old['url'],http_status=old['http_status'],
            instrument_key=old['instrument_key'],
            retrieved_at=old['retrieved_at'],payload_file=str(payload),payload_sha256=old['sha256'],
            original_receipt=reference(path),adaptation='Schema wrapper only;original source bytes/timestamps unchanged'))
        return reference(file)
    series=[];rows=[]
    for r in matrix:
        s=r['symbol'];history=[wrap(ROOT/f'outputs/b4_6/v1/requests/{s}.daily.{n}.json',ROOT/'outputs/b4_6/v1',s,n,'history') for n in [1,2]]
        current=[]
        for n in [1,2]:
            f=ROOT/f'outputs/b4_8/v1/requests/{s}.daily.{n}.json'
            if f.exists() and read(f).get('file'):current.append(wrap(f,ROOT/'outputs/b4_8/v1',s,n,'current'))
        series.append(dict(symbol=s,cutoff='2026-10-23',receipts=current or history,history_receipts=history if current else []))
        row=dict(symbol=s,instrument_key='NSE_EQ|'+r['isin'],cutoff='2026-10-23',origin_verified=True,
                 final_daily_close_supported=r['current_completed_bar'],closing_class='UNKNOWN',blockers=[])
        for kind,key in [('identity','identity_interval_supported'),('basis','price_basis_supported'),('actions','action_coverage_supported')]:
            row[kind]=dict(supported=r[key],start='2026-01-16',end='2026-10-23',source_refs=[ref['file'] for ref in refs])
        row['actions']['events']=reviews[s]['action_events'];rows.append(row)
    review=folder/'historical_scoped_review_adapter.json'
    json_new(review,dict(schema_version='B491_SCOPED_REVIEW_V1',namespace='REAL_OBSERVATION',
        reviewed_at=clock().isoformat(),classification='HISTORICAL_REAL_INPUT_DRY_RUN',source_refs=refs,rows=rows))
    bundle=folder/'historical_snapshot.json'
    json_new(bundle,dict(schema_version='B491_SOURCE_SNAPSHOT_V1',namespace='REAL_OBSERVATION',cutoff='2026-10-23',review=reference(review),series=series))
    return bundle


def real_dry_run(tag=''):
    p=current_protocol();cal=read(default_paths()[1])
    bundle=OUT/'historical_real_input/historical_snapshot.json' if tag else real_bundle(OUT/'historical_real_input')
    # All replay observations below are consumed NOW,not backdated publication.
    snap=load_snapshot(bundle,p,cal,now=clock(),namespace='REAL_OBSERVATION')
    old=read(B48/'read_only_preview_run1.json');assets=list(old['scores']);signal='2026-10-26'
    r=snap['returns'][assets].reindex(snap['returns'].index.append(pd.DatetimeIndex([signal])))
    matrix0=None;results=[]
    spec=read(SPEC)['payload'];policy=read(B48/'reviewed_preview_policy.json')
    saved=read(B48/'inference_preview_receipt.json')
    for _ in [1,2]:
        x,e=inputs(r);matrix=np.array([[x[n].loc[signal,s] for n in FEATURES] for s in assets])
        rows=read(B48/'forty_stock_evidence_matrix.json')
        value=frozen_preview(snap['returns'],rows,spec,policy,cutoff='2026-10-23',signal_session=signal,
            preview_at=saved['preview_at'],source_availability=saved['source_availability'])
        # This is literal reconstruction with the saved original replay clock,
        # NOT a claim that today's new wrapper review existed at that time.
        assert value==old
        moment={s:float(x['momentum20'].loc[signal,s]) for s in assets}
        assert sha(dict(assets=assets,matrix=matrix.tolist()))==old['input_hash']
        results.append(dict(ridge=value['scores'],momentum=moment,ridge_order=ranks(value['scores']),
            momentum_order=ranks(moment),top10=target_weights(value['scores']),input_hash=old['input_hash']))
    assert results[0]==results[1]
    json_new(OUT/f'historical_real_input_dry_run{tag}.json',dict(classification='HISTORICAL_REAL_INPUT_DRY_RUN',
        recorded_at=clock().isoformat(),cutoff='2026-10-23',two_equal=True,original_preview_equal=True,
        proposed_protocol_hash=sha(p),processing_hash=sha(p['processing']),
        original_input_hash=old['input_hash'],model_hash=spec['artifact_hash'],feature_order=FEATURES,
        ridge_and_momentum=results[0],new_qualified_review_for_November=False,
        prospective_statistical_sample_inclusion=False,genuine_ledger_writes=False,
        note='Source/receipt adapters are new derived evidence only. Real rawUpstox bytes and observations preserved;October26 not monthly. No new real monthly prediction.'))
    print('Historical real-input source bridge reproduces original33scores,momentum/ranks/top10 exactly;not a genuine observation')


def synthetic_dry_run(tag=''):
    receipts=[]
    for count in [33,31,36,14]:
        p,cal,t,bundle=fixture(OUT/f'synthetic{count}{tag}/input',count)
        adapter=approved_adapter(OUT/f'synthetic{count}{tag}/operator',p=p,clock=t)
        e=adapter.record(cal,bundle,'2026-11-02')
        receipts.append(dict(namespace='SYNTHETIC_QA',eligible_requested=count,event=e.get('kind'),
            status=e.get('status'),reason=e.get('reason'),eligible_actual=e.get('payload',{}).get('eligible_count'),
            genuine=False))
        if count==14:
            assert e['status']=='ABSTAIN';continue
        assert e['payload']['eligible_count']==count
        assert adapter.record(cal,bundle,'2026-11-02')['record_hash']==e['record_hash']
        if count==33:
            p,cal,t,out=fixture(OUT/f'synthetic33{tag}/outcome',count,stage='outcome',p=p,calendar=cal,clock=t)
            cal['reviewed_at']='2026-10-30T17:00:12+05:30'
            assert adapter.mature_due(cal,out)[0]['status']=='PREDICTIONS_PENDING_MATURITY'
            t.value=instant('2026-11-30T18:00:00+05:30')
            cal['reviewed_at']='2026-11-30T17:00:12+05:30'
            assessed=adapter.mature_due(cal,out)[0]
            assert assessed['payload']['metrics']['n']==33
            evaluation=evaluate(adapter._events(),p,sha(p),now=t(),namespace='SYNTHETIC_QA')
            assert evaluation['status']=='INSUFFICIENT_MATURED_OBSERVATIONS' and evaluation['genuine_predictions']==0
            json_new(OUT/f'synthetic_evaluation_receipt{tag}.json',dict(classification='SYNTHETIC_QA_NOT_GENUINE_OUTCOMES',
                matched_count=assessed['payload']['metrics']['n'],status=evaluation['status'],
                formal_inference=None,recorder_actual='OFF',no_performance_claim=True))
    json_new(OUT/f'synthetic_recorder_receipts{tag}.json',receipts)


if __name__=='__main__':
    real_dry_run();synthetic_dry_run()
