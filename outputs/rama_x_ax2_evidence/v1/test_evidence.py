"""Six data/provenance checks; no model fits, services or runtime imports."""
import csv
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
STAGE=ROOT/'research_data/rama_x_ax2_evidence/v1'


def read(path):return json.loads(path.read_text())
def rows(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def test_new_six_are_actual_hash_bound_hdfcbank_candles():
    inv=read(STAGE/'local_source_inventory.json')
    receipt=next(r for r in inv['authenticated_response_receipts'] if r['symbol']=='HDFCBANK')
    source=ROOT/receipt['path']
    assert digest(source)==receipt['sha256'] and digest(ROOT/receipt['manifest_file'])==receipt['manifest_sha256']
    payload=read(source)
    new=[r for r in rows(STAGE/'recovered_gap_content_18.csv') if r['new_content_recovery']=='True']
    assert len(new)==6 and {r['symbol'] for r in new}=={'HDFCBANK'}
    for r in new:
        c=next(c for c in payload['data']['candles'] if c[0][:10]==r['session'])
        assert [float(r[k]) for k in ['open','high','low','close','volume']]==list(map(float,c[1:6]))
        assert r['observed_at']==receipt['retrieved_at'] and r['observed_at'].startswith('2026-')
        assert r['historical_availability_qualified']=='False'


def test_exact128_gap_grid_and110_remaining_payloads():
    pilot=read(ROOT/'outputs/b4_9/v1/secondary16_cohort.json')
    gaps=rows(OUT/'pilot_gap_qualification_128.csv')
    assert len(gaps)==128 and len({(r['symbol'],r['session']) for r in gaps})==128
    assert {r['symbol'] for r in gaps}==set(pilot)
    assert sum(r['content_now_recovered']=='True' for r in gaps)==18
    assert len(rows(OUT/'still_missing_payloads_110.csv'))==110
    assert len({r['session'] for r in gaps})==8


def test_all27728_stock_dates_remain_unqualified_without_synthetic_timestamp():
    q=rows(OUT/'per_stock_per_date_qualification.csv')
    assert len(q)==27728 and len({(r['symbol'],r['session']) for r in q})==27728
    assert all(r['feature_qualified']==r['outcome_qualified']==r['historical_availability_qualified']=='False' for r in q)
    assert all('AVAILABILITY_VERSION_MISSING' in r['reason_codes'] for r in q)
    assert all(not r['actual_source_observed_at'] or r['actual_source_observed_at'].startswith('2026-') for r in q)
    assert sum(r['existing_annual_content']=='True' for r in q)==27600


def test_eight_actual_sessions_are_not_relabelled_holidays():
    q=rows(OUT/'eight_session_diagnosis.csv')
    assert len(q)==8 and all(r['verified_non_session']=='False' for r in q)
    assert all(r['classification']=='GENUINE_SESSION_WITH_MISSING_UPSTREAM_CONTENT' for r in q)
    assert all(r['annual_all_symbols_all_series_rows']=='0' for r in q)
    manifest=read(OUT/'source_provenance_manifest.json')
    ids={r['id'] for r in manifest['sources']}
    assert all(r['authoritative_source_id'] in ids for r in q)
    for r in manifest['sources']:
        assert digest(ROOT/r['capture_file'])==r['capture_sha256']
        assert r['original_file_sha256'] is None


def test_sampled64_archive_rows_match_without_upgrading_whole_history():
    q=rows(OUT/'local_archive_corroboration.csv')
    assert len(q)==64 and len({r['symbol'] for r in q})==16
    assert all(r['OHLC_volume_ISIN_match']=='True' and r['historical_observation_time_proved']=='False' for r in q)
    for r in q:assert digest(ROOT/r['archive'])==r['archive_sha256']


def test_frozen_experiment_binding_and_actual_training_gate_remain_blocked():
    q=read(OUT/'qualification_result.json')
    spec=ROOT/'outputs/rama_x_ax2/v1/experiment_specification.json'
    freeze=read(ROOT/'outputs/rama_x_ax2/v1/freeze_receipt.json')
    assert digest(spec)==freeze['protocol_sha256']==q['experiment_specification_sha256']
    assert read(spec)['input_gate_passed'] is False
    assert q['B2_executed'] is q['V1_executed'] is False
    assert q['market_model_fits']==q['historical_qualified_rows']==q['out_of_sample_predictions']==0
    assert q['incremental_IC'] is q['dependence_aware_CI'] is None
