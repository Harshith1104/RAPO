import importlib.util
import io
import json
import zipfile
from pathlib import Path

import pandas as pd
import pytest

SPEC = importlib.util.spec_from_file_location('integration_under_test',Path(__file__).with_name('integrate.py'))
m = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(m)
pilot = m.read(m.ORIGINAL/m.SPEC)['pilot']


@pytest.mark.parametrize('day',m.GAPS)
def test_all_real_archives_exact_keys_crc_values_and_identifiers(day):
    name = 'cm'+pd.Timestamp(day).strftime('%d%b%Y').upper()+'bhav.csv.zip'
    p = m.DATA/'raw'/name
    rows,meta = m.archive(p.read_bytes(),day,pilot)
    assert len(rows) == 16 and meta['crc_verified']
    assert m.digest(p) == m.digest(m.ORIGINAL/'research_data/rama_x_ax2_official_recovery/v1/raw'/name)


@pytest.mark.parametrize('fault',('date','series','symbol','isin','negative_price','fractional_volume','header'))
def test_valid_zip_with_invalid_pilot_payload_is_rejected(fault):
    p = m.DATA/'raw/cm19OCT2017bhav.csv.zip'
    rows,_ = m.archive(p.read_bytes(),'2017-10-19',pilot)
    line = rows[0][1]; new = dict(line)
    if fault == 'date': new['TIMESTAMP'] = '20-OCT-2017'
    if fault == 'series': new['SERIES'] = 'BE'
    if fault == 'symbol': new['SYMBOL'] = 'UNDECLARED'
    if fault == 'isin': new['ISIN'] = 'INE009A01022'
    if fault == 'negative_price': new['OPEN'] = '-1'
    if fault == 'fractional_volume': new['TOTTRDQTY'] = '1.5'
    with zipfile.ZipFile(p) as z: body = z.read(z.namelist()[0]).decode('utf-8-sig')
    import csv
    parsed = list(csv.DictReader(io.StringIO(body)))
    parsed = [new if r == line else r for r in parsed]
    out = io.StringIO(); w = csv.DictWriter(out,fieldnames=m.HEADERS); w.writeheader(); w.writerows(parsed)
    body = out.getvalue()
    if fault == 'header': body = body.replace('TOTTRDQTY','SHARES',1)
    blob = io.BytesIO()
    with zipfile.ZipFile(blob,'w') as z: z.writestr('cm19OCT2017bhav.csv',body)
    with pytest.raises(ValueError): m.archive(blob.getvalue(),'2017-10-19',pilot)


def test_complete_source_panel_preserves_original_facts_and_never_admits_units():
    p = pd.read_csv(m.DATA/'source_recovery_fact_panel_27728.csv',keep_default_na=False)
    assert len(p) == 27728 and not p.duplicated(['symbol','session']).any()
    assert p.groupby('symbol').size().eq(1733).all()
    assert not p.historical_availability_qualified.any() and not p.analysis_admitted.any()
    a = p[p.source_kind == 'PRESERVED_ANNUAL_EXCHANGE_DERIVED'].copy()
    b = pd.read_parquet(m.ORIGINAL/m.RAW); b = b[b.symbol.isin(pilot)].copy()
    b['session'] = pd.to_datetime(b.date).dt.strftime('%Y-%m-%d')
    a = a.sort_values(['symbol','session']); b = b.sort_values(['symbol','session'])
    assert list(zip(a.symbol,a.session)) == list(zip(b.symbol,b.session))
    for field in ('open','high','low','close','volume','isin'):
        assert list(a[field]) == list(b[field])


def test_provider_conflicts_retained_and_not_rescaled():
    c = pd.read_csv(m.OUT/'provider_reconciliation_18.csv')
    assert len(c) == 18 and c.exact_ohlcv_match.sum() == 12
    q = c[~c.exact_ohlcv_match]
    assert len(q) == 6 and set(q.symbol) == {'HDFCBANK'}
    assert (q.provider_volume == 2*q.official_volume).all()
    assert (q.provider_isin == q.official_isin).all()


def test_every_historical_row_fails_frozen_gate_and_no_experiment_runs():
    q = pd.read_csv(m.OUT/'per_stock_date_qualification_27728.csv')
    assert len(q) == 27728 and not q.frozen_qualified_observation.any()
    r = m.read(m.OUT/'qualification_result.json')
    assert r['B2_market_fits'] == r['V1_market_fits'] == r['out_of_sample_predictions'] == 0
    assert r['incremental_IC'] is None and r['no_alpha_claim']
    freeze = m.read(m.ORIGINAL/'outputs/rama_x_ax2/v1/freeze_receipt.json')
    assert m.digest(m.ORIGINAL/m.SPEC) == freeze['protocol_sha256']


def test_split_unit_segment_breaks_on_exdate_before_reported_isin_change():
    p = pd.read_csv(m.DATA/'source_recovery_fact_panel_27728.csv',keep_default_na=False)
    for e in pd.read_csv(m.OUT/'split_identity_evidence.csv').to_dict('records'):
        q = p[p.symbol == e['symbol']].sort_values('session')
        before = q[q.session < e['ex_date']].iloc[-1]
        ex = q[q.session == e['ex_date']].iloc[0]
        record = q[q.session == e['record_date']].iloc[0]
        assert before['isin'] == ex['isin'] == e['old_isin']
        assert record['isin'] == e['new_isin']
        assert len({before.observed_unit_segment,ex.observed_unit_segment,record.observed_unit_segment}) == 3


def test_all_panels_have_explicit_field_mapping_and_retrieval_stays_unknown():
    c = pd.read_csv(m.OUT/'panel_field_reconciliation.csv',keep_default_na=False)
    assert len(c) == 192
    assert all(len(json.loads(v)) == 5 for v in c.original_field_mapping)
    a = m.read(m.OUT/'archive_manifest.json')
    assert a['authenticated_remote_payloads'] == 0
    assert all(r['original_download_retrieval_at'] is None and r['original_publication_at'] is None for r in a['archives'])
