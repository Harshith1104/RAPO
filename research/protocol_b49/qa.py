"""Clearly synthetic recorder fixtures; real B48 preview reconstruction separately."""
import copy
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from research.nse_data_recovery.controls import digest,json_new
from research.prospective_b45.ledger import Ledger,instant,sha
from research.qualification_b48.review_v3 import reconstruct
from research.qualification_b48.core import frozen_preview
from .registry import ROOT,OUT,OLD,SPEC,read,planning_calendar,active_protocol
from .core import frame_payload,decision_window,make_candidate
from .recorder import DryRecorder


class TestClock:
    __test__=False
    def __init__(self,value='2026-10-31T10:00:00+00:00'): self.value=instant(value)
    def __call__(self): return self.value
    def tick(self,seconds=1): self.value+=timedelta(seconds=seconds)


def scenario(folder, count=33):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    marker=folder/'SYNTHETIC_SOURCE.json'
    if not marker.exists(): json_new(marker,dict(kind='SYNTHETIC_QA_NOT_NSE_NOT_PROVIDER_DATA'))
    p=active_protocol();h=sha(p);spec=read(SPEC)['payload']
    cal=planning_calendar();cal['version']='SYNTHETIC_QA_CALENDAR_WITH_EXPLICIT_SPECIAL_HOURS'
    cal['reviewed_at']='2026-10-30T16:00:00+00:00'
    for row in cal['sessions']:
        if row['date']=='2026-11-08':
            row.update(start='2026-11-08T18:00:00+05:30',end='2026-11-08T19:00:00+05:30',
                       status='SYNTHETIC_TEST_HOURS_NOT_OFFICIAL')
    cut,decision,horizon=decision_window(cal,'2026-11-02')
    dates=[r['date'] for r in cal['sessions']];at=dates.index('2026-11-02');history=dates[at-190:at]
    i=np.arange(190);names=[r['symbol'] for r in p['population']]
    returns=pd.DataFrame({s:.002*np.sin(i*.21+j*.17)+.00002*j for j,s in enumerate(names)},index=pd.to_datetime(history))
    returns.iloc[0]=np.nan
    source={str(marker):digest(marker)}; rows=[]
    for j,r in enumerate(p['population']):
        support=dict(supported=j<count,start=history[0],end=cut['date'],source_refs=list(source))
        rows.append(dict(symbol=r['symbol'],instrument_key=r['instrument_key'],identity=copy.deepcopy(support),
                         basis=copy.deepcopy(support),actions=copy.deepcopy(support),completed_pair=True,cutoff=cut['date'],
                         integrity_ok=True,observed_at='2026-10-30T16:00:00+00:00',blockers=[]))
    ev=dict(reviewed_at='2026-10-30T16:00:01+00:00',rows=rows,rows_hash=sha(rows),
            returns_hash=sha(frame_payload(returns)),source_hashes=source,namespace='SYNTHETIC_QA',anchor_closes={s:100. for s in names})
    t=TestClock(); ledger=Ledger(folder/'dry.sqlite3',test=True,now=t)
    recorder=DryRecorder(ledger,p,h);recorder.register();t.tick()
    return recorder,t,spec,cal,returns,ev


def outcome_fixture(candidate,source_hashes):
    dates=[candidate['cutoff']]+candidate['outcome_sessions']; result={}
    for j,s in enumerate(candidate['eligible']):
        bars=[dict(date=d,close=float(100*(1+.0002*(j+1))**i),admitted=True,stable=True,
                   observed_at=d+('T20:00:00+05:30' if d=='2026-11-08' else 'T16:00:00+05:30')) for i,d in enumerate(dates)]
        result[s]=dict(instrument_key=candidate['instrument_keys'][s],coverage_start=dates[0],coverage_end=dates[-1],
            identity_supported=True,action_coverage_supported=True,basis_supported=True,bars=bars,source_hashes=source_hashes,
            reviewed_at=dates[-1]+'T16:00:03+05:30')
    return result


def run():
    receipts=[]
    for n in [33,31,36,14]:
        recorder,t,spec,cal,r,ev=scenario(OUT/'dry_run_v2'/f'SYNTHETIC_{n}',n)
        e=recorder.attempt(spec,cal,r,ev,'2026-11-02')
        receipts.append(dict(scenario='SYNTHETIC_QA',requested_eligible=n,event_kind=e['kind'],
            actual_count=e['payload'].get('eligible_count'),reason=e['payload'].get('reason'),
            namespace=recorder.status()['namespace'],genuine=False))
        if n==14:
            assert e['kind']=='DRY_ABSTAIN';continue
        assert e['payload']['eligible_count']==n
        t.tick(); assert recorder.candidate(spec,cal,r,ev,'2026-11-02')['record_hash']==e['record_hash']
        restarted=DryRecorder(Ledger(recorder.ledger.path,test=True,now=t),recorder.protocol,recorder.protocol_hash)
        assert restarted.status()['candidates']==1
        if n==33:
            obs=outcome_fixture(e['payload'],ev['source_hashes'])
            try: restarted.outcome(e['record_hash'],cal,obs)
            except ValueError as ex: assert str(ex)=='OUTCOME_NOT_MATURE'
            else: raise AssertionError('Premature synthetic outcome accepted')
            endpoint=e['payload']['outcome_sessions'][-1];t.value=instant(endpoint+'T17:00:00+05:30')
            result=restarted.outcome(e['record_hash'],cal,obs)
            assert result['payload']['metrics']['n']==33
            obs2=copy.deepcopy(obs);obs2[e['payload']['eligible'][0]]['bars'][2]['admitted']=False
            t.tick();revised=restarted.outcome(e['record_hash'],cal,obs2)
            assert revised['record_hash']!=result['record_hash'] and len(revised['payload']['censored'])==1
            assert restarted.status()['recorder']=='OFF'
            json_new(OUT/'synthetic_outcome_dry_run_v2.json',dict(label='SYNTHETIC_QA_ONLY_NOT_REAL_OUTCOME',
                original=result,revised=revised,status=restarted.status()))
    json_new(OUT/'recorder_dry_run_receipts_v2.json',receipts)
    spec=read(SPEC)['payload'];rows=read(OLD/'forty_stock_evidence_matrix.json');policy=read(OLD/'reviewed_preview_policy.json')
    saved=read(OLD/'inference_preview_receipt.json'); values=[]
    for _ in [1,2]:
        r,*_=reconstruct()
        values.append(frozen_preview(r,rows,spec,policy,cutoff=saved['cutoff'],signal_session=saved['signal_session'],
            preview_at=saved['preview_at'],source_availability=saved['source_availability']))
    assert values[0]==values[1]==read(OLD/'read_only_preview_run1.json')
    json_new(OUT/'real_reference_reconstruction_v2.json',dict(namespace='HISTORICAL_ENGINEERING_PREVIEW_RECONSTRUCTION_ONLY',
        two_equal=True,saved_preview_equal=True,input_hash=values[0]['input_hash'],score_count=len(values[0]['scores']),
        original_preview_at=saved['preview_at'],rechecked_at=__import__('research.prospective_b45.ledger',fromlist=['clock']).clock().isoformat(),
        new_forward_prediction=False,monthly_candidate=False,genuine_ledger_writes=False,
        reason='October26 was not first exchange session of its month;do not relabel the old real-data preview as a monthly commitment'))
    print('Synthetic33/31/36 and14-abstain,append-only restart/maturity;old real33-score preview reproduced twice;genuine recorder OFF')


if __name__=='__main__': run()
