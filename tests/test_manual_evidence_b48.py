"""Synthetic adversarial parsers plus newly supported real intake observations."""
import copy
import gzip
import io
import json
import zipfile
from pathlib import Path

import pytest

from research.qualification_b48.manual import (
    ROOT, OUT, PDF_URLS, candidates, newly_supplied, csv_rows, gzip_rows,
    zip_rows, action_rows, origin_verified, identity_content,
)
from research.qualification_b48.core import source_basis, interval_supported
from research.nse_data_recovery.controls import digest
from research.dividend_b47.checkpoint import compare


def test_root_only_inventory_not_private_or_recursive(tmp_path):
    (tmp_path/'sample.csv').write_text('a\n1\n')
    (tmp_path/'.env').write_text('DO_NOT_READ')
    (tmp_path/'subdir').mkdir()
    (tmp_path/'subdir/hidden.zip').write_bytes(b'not inspected')
    assert [p.name for p in candidates(tmp_path)] == ['sample.csv']


def test_new_download_detection_preserves_known_old_october19():
    assert not newly_supplied(Path('BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip'))
    assert newly_supplied(Path('BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv (1).zip'))


@pytest.mark.parametrize('payload', [b'a,a\n1,2\n', b'a,b\n1\n', b'a,b\n1,2,3\n', b'a\n', b''])
def test_malformed_csv_not_silently_accepted(payload):
    with pytest.raises(ValueError):
        csv_rows(payload)


def test_utf8_bom_and_quoted_fields_are_supported():
    h, rows = csv_rows('\ufeffa,b\n"a,b",x\n'.encode())
    assert h == ['a','b'] and rows == [{'a':'a,b','b':'x'}]


@pytest.mark.parametrize('member', ['../payload.csv','/payload.csv','folder/payload.csv','folder\\payload.csv'])
def test_zip_path_traversal_never_extracts(tmp_path, member):
    raw = io.BytesIO()
    with zipfile.ZipFile(raw,'w') as z:
        z.writestr(member, 'bad')
    with pytest.raises(ValueError):
        zip_rows(raw.getvalue(), {'INFY'})
    assert list(tmp_path.iterdir()) == []


def test_bad_zip_and_gzip_crc_are_rejected():
    with pytest.raises(zipfile.BadZipFile):
        zip_rows(b'not a zip', {'INFY'})
    raw = bytearray(gzip.compress(b'FinInstrmId,TckrSymb,SctySrs,ISIN\n1,S,EQ,INE000000000\n'))
    raw[-5] ^= 1
    with pytest.raises((gzip.BadGzipFile, OSError)):
        gzip_rows(bytes(raw))


def test_record_date_never_becomes_ex_date():
    raw = b'SYMBOL,SERIES,PURPOSE,EX-DATE,RECORD DATE\nX,EQ,Buy Back,-,24-Jun-2026\n'
    _, events, _ = action_rows(raw)
    assert events[0]['ex_date'] is None and events[0]['record_date'] == '2026-06-24'


def test_combined_dividends_retain_two_amounts_and_one_effective_date():
    raw = b'SYMBOL,SERIES,PURPOSE,EX-DATE,RECORD DATE\nTCS,EQ,Interim Dividend Rs 11 Per Share/ Special Dividend Rs 46 Per Share,16-Jan-2026,17-Jan-2026\n'
    _, events, _ = action_rows(raw)
    assert [e['amount'] for e in events] == [11,46]
    assert {e['ex_date'] for e in events} == {'2026-01-16'}


def test_broad_export_filename_is_not_origin_or_scope_proof():
    assert not origin_verified([], 'CF-CA-equities-16-01-2026-to-23-10-2026.csv', 'a'*64)


@pytest.mark.parametrize('fault', ['hash','host','http','status','flag'])
def test_unsupported_origin_is_not_certified(fault):
    rec = dict(filename='file.pdf', status='INDEPENDENT_EXACT_BYTE_MATCH', http_status=200,
               matches_original=True, received_sha256='a'*64,
               source_url='https://www.bajajauto.com/document.pdf')
    if fault == 'hash': rec['received_sha256'] = 'b'*64
    if fault == 'host': rec['source_url'] = 'https://unauthorized.invalid/document.pdf'
    if fault == 'http': rec['http_status'] = 403
    if fault == 'status': rec['status'] = 'UNAVAILABLE'
    if fault == 'flag': rec['matches_original'] = False
    assert not origin_verified([rec], 'file.pdf', 'a'*64)


def test_matching_official_bytes_separate_from_unknown_download_date():
    rec = dict(filename='file.pdf', status='INDEPENDENT_EXACT_BYTE_MATCH', http_status=200,
               matches_original=True, received_sha256='a'*64,
               source_url='https://www.bajajauto.com/document.pdf', original_download_time=None)
    assert origin_verified([rec], 'file.pdf', 'a'*64) and rec['original_download_time'] is None


@pytest.mark.parametrize('fault', ['missing','wrong_isin','wrong_series','duplicate'])
def test_identity_content_discontinuity_not_hidden(fault):
    points = {t:[dict(ISIN='INE000000000', SctySrs='EQ')] for t in ['2026-01-16','2026-10-19','2026-10-23']}
    if fault == 'missing': points.pop('2026-01-16')
    if fault == 'wrong_isin': points['2026-01-16'][0]['ISIN'] = 'DIFFERENT'
    if fault == 'wrong_series': points['2026-01-16'][0]['SctySrs'] = 'BE'
    if fault == 'duplicate': points['2026-01-16'] *= 2
    assert not identity_content(points, 'INE000000000')


def test_local_coherent_contents_do_not_bypass_existing_interval_gates():
    assert not interval_supported(dict(kind='LOCAL_CONTENT_COHERENT_SOURCE_UNVERIFIED'), 'INE000000000', '2026-01-16','2026-10-23')
    assert not source_basis([dict(kind='SAMPLED_CLOSE', independent_origin=False)],
                            documented_basis='UNADJUSTED_CONSISTENT_PRICE_RETURN',
                            window_start='2026-01-16',window_end='2026-10-23')


def test_real_files_newly_support_three_sessions_without_renaming():
    for tag in ['20260116','20261019','20261023']:
        p = ROOT/f'BhavCopy_NSE_CM_0_0_0_{tag}_F_0000.csv.zip'
        d = zip_rows(p.read_bytes(), {'INFY','HDFCBANK','ICICIBANK','RELIANCE','TCS'})
        assert d['session'] == tag[:4]+'-'+tag[4:6]+'-'+tag[6:]
        assert len(d['rows']) == 5
    assert digest(ROOT/'BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip') == digest(ROOT/'BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv (1).zip')


def test_real_pdf_origin_verified_by_four_current_official_byte_matches():
    receipts = json.loads((OUT/'source_verification_requests.json').read_text())
    for name in PDF_URLS:
        assert origin_verified(receipts, name, digest(ROOT/name))


def test_real_intake_no_silent_inference_or_protected_rewrite():
    funnel = json.loads((OUT/'before_after_qualification_funnel.json').read_text())
    assert funnel['new_manual_files'] == 15 and funnel['fixed16_three_price_anchors_match'] == 16
    assert funnel['fixed16_content_identity_coherent'] == 16 and funnel['fully_qualified'] == 0
    receipt = json.loads((OUT/'inference_receipt.json').read_text())
    assert receipt['status'] == 'ABSTAIN' and receipt['scores'] is None and receipt['recorder'] == 'OFF'
    assert receipt['genuine_predictions'] == receipt['genuine_outcomes'] == 0
    baseline = json.loads((OUT/'before.json').read_text())
    assert not compare(baseline['files'])['mismatches'] and not compare(baseline['runtime'])['mismatches']
