"""No ledger constructors/appends: guard fixtures are in-memory objects only."""
import base64
import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0,str(Path(__file__).parent))
from common import ROOT,A,B,dates,read,module
import pilot
from research.safety_control_capture.adapter import SafetyRecorder
from research.monthly_b491.adapter import MonthlyRecorder
from research.safety_b493 import adapter as guard_module


@pytest.mark.parametrize('qa,matching,expected',[(False,True,'UNREGISTERED'),(False,False,'START_MUST_MATCH'),(True,False,'START_MUST_MATCH'),(True,True,None)])
def test_inherited_authorization_barrier_without_constructor_or_ledger(monkeypatch,qa,matching,expected):
    obj=object.__new__(SafetyRecorder);obj.qa=qa
    obj.config=dict(first_signal='2040-01-02',passive_approval={'not_a_file':'IN_MEMORY_ONLY'})
    proof={'synthetic_proof_only':True}
    monkeypatch.setattr(MonthlyRecorder,'_approved',lambda *args,**kwargs:proof)
    monkeypatch.setattr(guard_module,'load_ref',lambda *args,**kwargs:dict(first_signal='2040-01-02' if matching else '2040-02-01'))
    if expected:
        with pytest.raises(PermissionError,match=expected):SafetyRecorder._approved(obj)
    else:assert SafetyRecorder._approved(obj)==proof
    assert not hasattr(obj,'path') and not hasattr(obj,'ledger')


def test_package_readiness_is_not_authorization():
    result=read(A/'readiness_result.json')
    assert result['package_identity']=='PASS' and result['operational_decision']=='NO_GO'
    assert result['registration']=='FAIL_NOT_REGISTERED' and not result['accepted_code_changed']


@pytest.mark.parametrize('day',dates())
def test_all_predeclared_bhavcopy_dates_exact_unique(day):
    name='cm'+__import__('pandas').Timestamp(day).strftime('%d%b%Y').upper()+'bhav.csv.zip'
    rows,meta=pilot.bhav((B/'raw'/name).read_bytes(),day)
    assert meta['zip_crc_ok'] and any(r['SERIES']=='EQ' for r in rows)
    assert len({(r['SYMBOL'],r['SERIES']) for r in rows})==len(rows)


def test_dates_not_substituted_or_protocol_changed():
    cfg=read(ROOT/'outputs/rama_x_next_program/v1/proposed_protocol_config.json')
    assert dates()==cfg['free_evidence_pilot']['dates'] and len(dates())==14
    seal=read(ROOT/'outputs/rama_x_next_program/v1/proposal_seal.json')
    assert hashlib.sha256((ROOT/'outputs/rama_x_next_program/v1/proposed_protocol_config.json').read_bytes()).hexdigest()==seal['config_sha256']


def test_archive_payload_matches_independent_capture_digest():
    r=next(r for r in read(B/'archived_master_replay_receipts.json') if r.get('cdx_sha1_match'))
    raw=(ROOT/r['file']).read_bytes()
    assert base64.b32encode(hashlib.sha1(raw).digest()).decode().rstrip('=')==r['digest']
    assert hashlib.sha256(raw).hexdigest()==r['sha256']
    assert pilot.historic_capture_valid(r,'2022-01-03T09:00:00+05:30')


@pytest.mark.parametrize('fault',['future','metadata_only','digest_mismatch'])
def test_no_false_historical_master_bound(fault):
    r=copy.deepcopy(next(r for r in read(B/'archived_master_replay_receipts.json') if r.get('cdx_sha1_match')))
    cutoff='2021-01-01T09:00:00+05:30' if fault=='future' else '2022-01-03T09:00:00+05:30'
    if fault=='metadata_only':r['http_status']=429
    if fault=='digest_mismatch':r['cdx_sha1_match']=False
    assert not pilot.historic_capture_valid(r,cutoff)


def test_later_exit_does_not_erase_prior_equity_or_promote_debt_to_equity():
    rows,_=pilot.bhav((B/'raw/cm02JAN2017bhav.csv.zip').read_bytes(),'2017-01-02')
    assert {r['SYMBOL'] for r in rows if r['SERIES']=='EQ'}>={'DHFL','LAKSHVILAS','SINTEX'}
    later,_=pilot.bhav((B/'raw/cm01JUL2021bhav.csv.zip').read_bytes(),'2021-07-01')
    assert any(r['SYMBOL']=='DHFL' for r in later)
    assert not any(r['SYMBOL']=='DHFL' and r['SERIES']=='EQ' for r in later)
    assert any(r['SYMBOL']=='SINTEX' and r['SERIES']=='BE' for r in later)


def test_equity_unit_identity_boundary_preserved():
    old,_=pilot.bhav((B/'raw/cm03JAN2022bhav.csv.zip').read_bytes(),'2022-01-03')
    new,_=pilot.bhav((B/'raw/cm02JAN2023bhav.csv.zip').read_bytes(),'2023-01-02')
    assert next(r['ISIN'] for r in old if r['SYMBOL']=='TATASTEEL' and r['SERIES']=='EQ')=='INE081A01012'
    assert next(r['ISIN'] for r in new if r['SYMBOL']=='TATASTEEL' and r['SERIES']=='EQ')=='INE081A01020'


def test_special_sessions_remain_in_canonical_source_calendar():
    cfg=read(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/protocol_config.json')
    assert set(cfg['special_sessions'])<=set(cfg['permitted_sessions'])
    assert len(cfg['special_sessions'])==8


def test_full_pool_completeness_cannot_be_inferred_from_daily_trade_list():
    sys.path.insert(0,str(ROOT/'research/rama_x_next_program/v1'))
    import eligibility
    q=eligibility.qualification(dict(observed_at='2026-10-30T10:00:00+05:30'),dates()[0]+'T09:00:00+05:30',required=('membership_export_complete',))
    assert not q['eligible'] and 'MEMBERSHIP_EXPORT_COMPLETE' in q['reasons']


@pytest.mark.parametrize('name',['DHFL_SUSPENSION','DHFL_DELISTING','LAKSHVILAS_SUSPENSION','SINTEX_CANCELLATION_ISSUER_PA'])
def test_exit_documents_are_saved_pdf_sources(name):
    raw=(B/'raw'/(name+'.pdf')).read_bytes();assert raw.startswith(b'%PDF')


def test_no_successful_route_claim_for_failed_master_probe():
    receipts=read(B/'master_archive_exit_fetch_receipts.json')
    masters=[r for r in receipts if r['kind']=='MASTER_ROUTE_PROBE']
    assert len(masters)==14 and all(r['http_status']==404 and not r.get('file') for r in masters)


def test_information_window_keeps_special_session_and_ends_at_d_minus_two():
    calendar=read(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/protocol_config.json')['permitted_sessions']
    end,window=pilot.canonical_window(calendar,'2023-01-02')
    assert len(window)==60 and '2022-10-24' in window and end=='2022-12-29'
    assert '2022-12-30' not in window and '2023-01-02' not in window
    with pytest.raises(ValueError,match='PRIOR_CANONICAL'):pilot.canonical_window(calendar,'2017-01-02')


def test_archived_listing_date_is_not_identity_or_status_effective_date():
    import csv
    with (B/'archived_master_positive_fields.csv').open() as f:rows=list(csv.DictReader(f))
    row=next(r for r in rows if r['symbol']=='TATASTEEL')
    assert row['isin']=='INE081A01012' and row['listing_date_as_reported']
    assert row['identity_effective_from']==row['status_effective_from']==row['original_publication_at']==''


def test_positive_action_observations_do_not_certify_complete_universe():
    result=read(B/'pilot_result.json')
    assert result['positive_action_observations']>0 and result['dated_exit_documents']==4
    assert result['qualified_dates']==0 and result['dynamic100_memberships_verified']==0
    assert result['full_experiment_expansion']=='NO_GO' and result['model_fits']==0


def test_snapshot_pool_contains_historical_non_survivor_in_its_actual_series():
    import csv
    with (B/'archived_master_positive_fields.csv').open() as f:rows=list(csv.DictReader(f))
    sintex=next(r for r in rows if r['symbol']=='SINTEX')
    assert sintex['series']=='BE' and sintex['isin']=='INE429C01035'


def test_special_session_recovery_uses_all_security_rows_and_existing_receipts():
    r=read(B/'special_session_reuse_manifest.json')
    assert len(r['archives'])==8 and r['raw_rows']==15745 and r['EQ_rows']==12799
    assert r['network_requests']==0 and r['original_sources_modified']==0
    for item in r['archives']:
        assert hashlib.sha256((ROOT/item['file']).read_bytes()).hexdigest()==item['sha256']
        assert item['original_publication_at'] is None
    scope=read(B/'special_session_scope_resolution.json')
    assert scope['covered_actual_sessions_2017_2023']==1733 and scope['qualified_dates']==0


def test_duplicate_trading_identity_is_rejected_instead_of_overwritten():
    import io,zipfile
    source=B/'raw/cm02JAN2017bhav.csv.zip'
    with zipfile.ZipFile(source) as z:
        name=z.namelist()[0];body=z.read(name);first=body.splitlines()[1]
    blob=io.BytesIO()
    with zipfile.ZipFile(blob,'w') as z:z.writestr(name,body.rstrip()+b'\n'+first+b'\n')
    with pytest.raises(ValueError,match='DUPLICATE_SYMBOL_SERIES'):pilot.bhav(blob.getvalue(),'2017-01-02')
