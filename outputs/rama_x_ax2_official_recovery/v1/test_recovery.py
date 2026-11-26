"""Targeted integration checks. Mutations are in tmp_path, never source data."""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(OUT))
import integrate as recovery
from research.rama_x_ax2 import core
from preserve import digest

DATA=ROOT/'research_data/rama_x_ax2_official_recovery/v1'

def read(name):return json.loads((OUT/name).read_text())

@pytest.mark.parametrize('day',core.GAPS)
def test_actual_archives_all_crc_dates_members_exact16_and_provenance(day):
    m=next(r for r in read('archive_manifest.json')['archives'] if r['session']==day)
    blob=(ROOT/m['file']).read_bytes()
    rows,info=recovery.archive_bytes(blob,day)
    assert recovery.hashbytes(blob)==m['sha256']
    assert info['member_sha256']==m['member_sha256']
    assert len(rows)==16 and {r['SYMBOL'] for r in rows}==set(core.PILOT)
    assert m['retrieval_at'] is None and m['historical_publication_at'] is None
    assert not m['source_url_confirmed'] and not m['historical_availability_qualified']

@pytest.mark.parametrize('fault,reason',[
 ('duplicate','EXACT16_EQ_UNIQUE'),('date','TRADING_DATE'),('header','CSV_HEADER'),
 ('volume','INTEGER_VOLUME_TRADES'),('ohlc','OHLC_RANGE'),('isin','ISIN_CHECKSUM')])
def test_malformed_source_is_rejected_without_repairing_values(tmp_path,fault,reason):
    m=read('archive_manifest.json')['archives'][0]
    with zipfile.ZipFile(ROOT/m['file']) as z:
        reader=csv.DictReader(io.StringIO(z.read(m['member']).decode()))
        header=reader.fieldnames;rows=list(reader)
    row=next(r for r in rows if r['SYMBOL'] in core.PILOT and r['SERIES']=='EQ')
    if fault=='duplicate':rows.append(row.copy())
    elif fault=='date':row['TIMESTAMP']='20-OCT-2017'
    elif fault=='header':header=['WRONG_SYMBOL' if h=='SYMBOL' else h for h in header]
    elif fault=='volume':row['TOTTRDQTY']='2.5'
    elif fault=='ohlc':row['LOW']=str(float(row['HIGH'])+10)
    elif fault=='isin':row['ISIN']=row['ISIN'][:-1]+str((int(row['ISIN'][-1])+1)%10)
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=header,extrasaction='ignore');w.writeheader();w.writerows(rows)
    p=tmp_path/'malformed.zip'
    with zipfile.ZipFile(p,'w') as z:z.writestr(m['member'],f.getvalue())
    with pytest.raises(AssertionError,match=reason):recovery.archive_bytes(p.read_bytes(),m['session'])

def test_corrupted_zip_rejected_in_scratch(tmp_path):
    m=read('archive_manifest.json')['archives'][0]
    b=(ROOT/m['file']).read_bytes();p=tmp_path/'truncated.zip';p.write_bytes(b[:len(b)//2])
    with pytest.raises(zipfile.BadZipFile):recovery.archive_bytes(p.read_bytes(),m['session'])

def test_panel_all_original_values_unchanged_and_gaps_exactly_filled():
    p=pd.read_csv(DATA/'source_recovery_fact_panel_27728.csv',float_precision='round_trip')
    assert len(p)==27728 and not p.duplicated(['symbol','session']).any()
    assert list(p.groupby('symbol').size())==[1733]*16 and set(p.symbol)==set(core.PILOT)
    q=pd.read_parquet(ROOT/'research_data/free_sources/v1/normalized/raw_exchange_derived_EQ40.parquet')
    q=q[q.symbol.isin(core.PILOT)].copy();q['session']=q.date.dt.strftime('%Y-%m-%d')
    q=q.set_index(['symbol','session']).sort_index();old=p[p.source_kind=='PRESERVED_ANNUAL_EXCHANGE_DERIVED'].set_index(['symbol','session']).sort_index()
    assert q.index.equals(old.index)
    for k in recovery.FIELDS.values():assert np.array_equal(q[k].to_numpy(),old[k].to_numpy()),k
    for k in ['isin','series','source_file','source_sha256']:assert q[k].equals(old[k]),k
    official=p[p.source_kind=='STAGED_NSE_CM_BHAVCOPY']
    assert set(zip(official.symbol,official.session))=={(s,d) for s in core.PILOT for d in core.GAPS}
    assert not p.analysis_admitted.any() and not p.historical_availability_qualified.any()

def test_provider_conflicts_exact_positions_and_no_provider_values_spliced():
    r=pd.read_csv(OUT/'provider_reconciliation_18.csv')
    assert len(r)==18 and r.exact_match.sum()==12
    bad=r[~r.exact_match];assert len(bad)==6 and set(bad.symbol)=={'HDFCBANK'}
    assert set(bad.conflicting_fields)=={'open;high;low;close;volume'}
    assert (bad.provider_volume_over_official==2).all()
    assert bad.official_close_over_provider.between(1.999,2.001).all()
    p=pd.read_csv(DATA/'official_gap_source_rows_128.csv').set_index(['symbol','session'])
    for row in r.itertuples():
        q=p.loc[(row.symbol,row.session)]
        assert q.close==row.official_close and q.volume==row.official_volume

def test_documented_ex_dates_split_units_even_before_raw_isin_switch():
    p=pd.read_csv(DATA/'source_recovery_fact_panel_27728.csv')
    e=pd.read_csv(OUT/'dated_split_identity_evidence.csv')
    assert len(e)==5
    for row in e.itertuples():
        q=p[p.symbol==row.symbol].set_index('session').sort_index()
        pre=q[q.index<row.ex_date].iloc[-1];ex=q.loc[row.ex_date];rec=q.loc[row.record_date]
        assert ex['isin']==row.old_isin and rec['isin']==row.new_isin
        assert pre.unit_segment!=ex.unit_segment and ex.unit_segment!=rec.unit_segment
        assert not q.analysis_admitted.any()

def test_current_observation_cannot_qualify_historical_decisions():
    now=read('archive_manifest.json')['verified_at']
    for day in core.GAPS:
        r=dict(observed_at=now,completed_at=day+'T20:00:00+05:30',source_hash_verified=True,
            **{k:True for k in core.SUPPORT})
        cutoff=(pd.Timestamp(day,tz='Asia/Kolkata')+pd.Timedelta(days=1)).isoformat()
        assert not core.qualified_observation(r,cutoff)
    p=pd.read_csv(OUT/'per_stock_date_qualification_27728.csv')
    assert len(p)==27728 and p.content_present.all()
    assert not p[['frozen_qualified_observation','feature_qualified','outcome_qualified']].any().any()
    assert not p.reason_codes.str.contains('MISSING_OHLCV_CONTENT').any()

def test_frozen_gate_blocks_before_any_estimator(monkeypatch):
    spec=json.loads((ROOT/'outputs/rama_x_ax2/v1/experiment_specification.json').read_text())
    assert spec['pilot']==list(core.PILOT) and spec['input_gate_passed'] is False
    def forbidden(*a,**k):raise AssertionError('ESTIMATOR_MUST_NOT_BE_REACHED')
    monkeypatch.setattr(core,'fit_linear',forbidden)
    with pytest.raises(PermissionError,match='AX2_DATA_GATE_BLOCKED_BEFORE_FIT'):core.matched_experiment(None,spec)
    with pytest.raises(PermissionError,match='AX2_PIT_INPUTS_REQUIRED'):core.build_matrices(None,None,None,{'all_observations_qualified':False})

def test_sealed_37_case_receipt_and_frozen_implementation_bindings():
    manifest=json.loads((ROOT/'outputs/rama_x_ax2/v1/implementation_manifest.json').read_text())
    for name,h in manifest['source_hashes'].items():assert digest(ROOT/name)==h
    cases=list(ET.parse(ROOT/'outputs/rama_x_ax2/v1/targeted_peer_verified.xml').iter('testcase'))
    assert len(cases)==37 and all(c.find('failure') is None and c.find('error') is None and c.find('skipped') is None for c in cases)
    result=read('qualification_result.json')
    assert result['frozen_specification_sha256']=='6ae0a1266ca06d0355424934bdc2cc6d9f4647323ff0bef8417a6fcbc89b449c'
    assert result['model_fits']==result['predictions']==0 and result['incremental_IC'] is None

def test_all_gap_neighbors_and_action_identity_mismatches_remain_explicit():
    g=pd.read_csv(OUT/'gap_reconciliation_128.csv');assert len(g)==128 and g.neighbor_isins_agree.all()
    a=pd.read_csv(OUT/'action_identity_crosscheck.csv');assert len(a)==150 and (~a.isin_match).sum()==63
    assert set(a[~a.isin_match].resolution)=={'KEEP_POSITIVE_ACTION_FACT;DO_NOT_USE_ACTION_ISIN_AS_DATED_MASTER'}
