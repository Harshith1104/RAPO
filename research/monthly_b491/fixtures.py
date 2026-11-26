"""Synthetic integration fixtures only. Never NSE or genuine research evidence."""
import copy
from datetime import timedelta
from pathlib import Path

import numpy as np

from research.nse_data_recovery.controls import json_new,digest
from research.prospective_b45.ledger import instant,sha
from research.protocol_b49.qa import TestClock
from research.protocol_b49.registry import read
from .registry import current_protocol
from .calendar import closed_calendar
from .adapter import MonthlyRecorder


def reference(p):return dict(file=str(p.resolve()),sha256=digest(p))


def fixture(folder,count=33,*,stage='input',p=None,calendar=None,clock=None):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    p=p or current_protocol();cal=copy.deepcopy(calendar or closed_calendar())
    t=clock or TestClock('2026-10-31T10:00:00+00:00')
    cutoff='2026-10-30' if stage=='input' else '2026-11-30'
    cal['reviewed_at']=cutoff+'T17:00:12+05:30'
    dates=[r['date'] for r in cal['sessions'] if r['date']<=cutoff]
    marker=folder/'SYNTHETIC_ORIGIN.json';json_new(marker,dict(namespace='SYNTHETIC_QA',not_official=True))
    refs=[];rows=[]
    for j,asset in enumerate(p['population']):
        s=asset['symbol'];key=asset['instrument_key'];i=np.arange(len(dates))
        closes=100*np.exp(.0002*j*i/40+.006*np.sin(i*.19+j*.14))
        candles=[[d+'T00:00:00+05:30',float(v),float(v*1.01),float(v*.99),float(v),10000+j,0] for d,v in zip(dates,closes)]
        payload=folder/(s+'.SYNTHETIC.json');json_new(payload,dict(status='success',data=dict(candles=candles)))
        receipts=[]
        for n in [1,2]:
            meta=folder/(s+f'.receipt{n}.json')
            json_new(meta,dict(namespace='SYNTHETIC_QA',http_status=200,
                instrument_key=key,
                source_url='https://fixture.invalid/SYNTHETIC_NOT_PROVIDER',payload_file=str(payload),payload_sha256=digest(payload),
                retrieved_at=cutoff+f'T17:00:0{n*3}+05:30'))
            receipts.append(reference(meta))
        refs.append(dict(symbol=s,cutoff=cutoff,receipts=receipts))
        support=dict(supported=j<count,start=dates[0],end=cutoff,source_refs=[str(marker.resolve())])
        rows.append(dict(symbol=s,instrument_key=key,cutoff=cutoff,origin_verified=True,
            identity=copy.deepcopy(support),basis=copy.deepcopy(support),actions=copy.deepcopy(support)|dict(events=[]),
            closing_class='CAS' if j%2 else 'NON_CAS',final_daily_close_supported=True,blockers=[]))
    review=folder/'review.json';json_new(review,dict(schema_version='B491_SCOPED_REVIEW_V1',namespace='SYNTHETIC_QA',
        reviewed_at=cutoff+'T17:00:09+05:30',source_refs=[reference(marker)],rows=rows))
    bundle=folder/'snapshot.json';json_new(bundle,dict(schema_version='B491_SOURCE_SNAPSHOT_V1',namespace='SYNTHETIC_QA',
        cutoff=cutoff,review=reference(review),series=refs))
    return p,cal,t,bundle


def approved_adapter(folder,*,p=None,clock=None,mode='PASSIVE'):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);p=p or current_protocol()
    path=folder/'protocol.json';json_new(path,p)
    ledger=str(folder/'ISOLATED_DRY_RUN.sqlite3')
    approvals=[]
    for n,kind in enumerate(['B491_DESIGN_APPROVAL','B491_PASSIVE_ACTIVATION']):
        f=folder/(kind+'.SYNTHETIC.json')
        json_new(f,dict(kind=kind,approved=True,namespace='SYNTHETIC_QA',protocol_hash=sha(p),
            model_hash=p['model']['artifact_hash'],processing_hash=sha(p['processing']),ledger=ledger,
            operator_instruction_ref='SYNTHETIC_TEST_ONLY_NOT_USER_APPROVAL',approved_at=f'2026-10-25T00:00:0{n}+00:00',
            expires_at='2027-01-01T00:00:00+00:00',first_signal='2026-11-02',mode='PASSIVE_ONLY',trading=False))
        approvals.append(reference(f))
    config=folder/'config.json';json_new(config,dict(schema_version='B491_OPERATOR_CONFIG_V1',namespace='SYNTHETIC_QA',
        mode=mode,paused=mode!='PASSIVE',protocol_file=str(path),protocol_sha256=digest(path),protocol_hash=sha(p),
        processing_hash=sha(p['processing']),ledger=ledger,design_approval=approvals[0],passive_approval=approvals[1],first_signal='2026-11-02'))
    return MonthlyRecorder(config,qa=True,now=clock or TestClock('2026-10-31T10:00:00+00:00'))
