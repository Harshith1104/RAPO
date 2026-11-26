"""V3 source/scope adversaries and read-only real-evidence regression checks."""
import copy

import pytest

from research.qualification_b48.review_v3 import (
    ROOT, BASE, PRIOR, OUT, AUTH, START, END, SIGNAL, read, byte_authentication,
    composite_conclusion, scoped_export, reconstruct,
)
from research.qualification_b48.core import available_before, frozen_preview
from research.nse_data_recovery.controls import digest
from research.dividend_b47.checkpoint import compare, metadata
from research.prospective_b45.ledger import Ledger, sha
from research.prospective_b45.operator import DB
from research.rama_rank.core import require_execution


def test_authentication_now_does_not_recover_original_download_time():
    r=byte_authentication('a'*64,'a'*64,'https://www.nseindia.com/all-reports',
                          observed_at='2030-01-01T10:00:00+00:00',context_valid=True)
    assert r['status']==AUTH and r['original_download_time'] is None
    assert not r['original_download_provenance_recovered']


@pytest.mark.parametrize('fault',['hash','host','http','context','short_hash'])
def test_filename_or_hash_alone_does_not_authenticate_source(fault):
    a=b='a'*64; url='https://www.nseindia.com/all-reports'; context=True
    if fault=='hash': b='b'*64
    if fault=='host': url='https://www.nseindia.com.attacker.invalid/all-reports'
    if fault=='http': url='http://www.nseindia.com/all-reports'
    if fault=='context': context=False
    if fault=='short_hash': a=b='a'
    r=byte_authentication(a,b,url,observed_at='2030-01-01T10:00:00+00:00',context_valid=context)
    assert r['status']=='NOT_AUTHENTICATED'


def real_scope():
    browser=OUT/'verified_selection_browser_v3'
    return read(browser/'actions_range_verified.json'),read(browser/'actions_last_page.json')


def test_full_export_not_only_first_page_or_upcoming_six_rows():
    first,last=real_scope()
    r=scoped_export(first,last,1856,[START,END])
    assert r['scope_supported'] and r['pages']==38 and r['last_page_rows']==6
    with pytest.raises(ValueError): scoped_export(first,last,50,[START,END])
    with pytest.raises(ValueError): scoped_export(first,last,6,['2026-10-26','2026-10-30'])


@pytest.mark.parametrize('fault',['company','purpose','from','to','last_page','outside_interval','wrong_host'])
def test_wrong_filter_scope_or_pagination_not_accepted(fault):
    first,last=real_scope(); first=copy.deepcopy(first); last=copy.deepcopy(last)
    controls={'company':('EQcompanyWrap','INFY'),'purpose':('CorporateActionsEqtyPLbl','Dividend'),
              'from':('EQfromCA','01-10-2026'),'to':('EQtoCA','24-10-2026')}
    if fault in controls:
        marker,replacement=controls[fault]
        next(c for c in first['visible_controls'] if marker in c['html'])['value']=replacement
    if fault=='last_page': last['body']=first['body']
    if fault=='wrong_host': first['url']='https://unofficial.invalid/companies-listing/corporate-filings-actions'
    dates=[START,END,'2026-10-26'] if fault=='outside_interval' else [START,END]
    with pytest.raises(ValueError): scoped_export(first,last,1856,dates)


def supported_facts():
    return dict(read(OUT/'interval_price_identity_review.json')[0]['facts'])


def test_three_point_matches_are_not_an_interval_attestation():
    c=composite_conclusion(dict(independent_ohlc_anchors_agree=True))
    assert not c['identity_supported'] and not c['price_basis_supported']


@pytest.mark.parametrize('requirement',[
    'sources_authenticated','master_identity_coherent','current_list_identity_coherent',
    'stable_security_id_and_face_value','no_unresolved_identity_change',
    'action_scope_supported','no_unresolved_structural_event',
    'independent_ohlc_anchors_agree','frozen_basis_is_unadjusted_screened',
    'all_consumed_bars_same_instrument','provider_observations_hash_bound',
    'no_unexplained_integrity_trigger','all_known_events_retained',
])
def test_composite_review_fails_closed_on_each_material_safeguard(requirement):
    facts=supported_facts(); facts[requirement]=False
    assert not composite_conclusion(facts)['price_basis_supported']


def test_scoped_support_is_never_historical_execution_or_total_return_certificate():
    c=composite_conclusion(supported_facts())
    assert c['identity_supported'] and c['price_basis_supported']
    assert not c['historical_execution_certificate'] and not c['verified_analytical_return_certificate']
    with pytest.raises(PermissionError): require_execution(c)


def test_real_ten_official_copies_match_originals_without_renaming():
    rows=read(OUT/'source_authentication_table.json')
    assert len(rows)==10 and all(r['status']==AUTH for r in rows)
    for r in rows:
        assert digest(ROOT/r['filename'])==r['original_sha256']==digest(ROOT/r['independent_copy'])
        assert digest(ROOT/r['recorded_context'])==r['context_sha256']
        assert r['original_download_time'] is None


def test_bajaj_and_wipro_masks_are_retained_without_cohort_contamination():
    _,_,_,events,masks,_=reconstruct()
    assert '2026-06-24' in masks['BAJAJ-AUTO']['effective_dates']
    assert {'2026-06-24','2026-06-25'}.issubset(masks['BAJAJ-AUTO']['masked_sessions'])
    assert '2026-06-05' in masks['WIPRO']['effective_dates']
    fixed=read(OUT/'sixteen_stock_evidence_matrix.json')
    assert len(fixed)==16 and 'WIPRO' not in [r['symbol'] for r in fixed]
    assert sum(e['symbol'] in {r['symbol'] for r in fixed} for e in events)==17


def test_real_window_does_not_consume_return_crossing_unaudited_endpoint():
    returns,_,_,_,_,_=reconstruct()
    assert str(returns.index[0].date())==START and str(returns.index[-1].date())==END
    assert len(returns)==190 and returns.iloc[0].isna().all()
    assert len(returns.iloc[1:])==189


def test_current_masks_and_missing_bars_still_block_stocks():
    rows={r['symbol']:r for r in read(OUT/'forty_stock_evidence_matrix.json')}
    for s in ['HCLTECH','TCS','TECHM']:
        assert not rows[s]['full_inference_eligibility']
        assert 'FROZEN_CURRENT_FEATURES_NONFINITE_AFTER_UNCHANGED_EVENT_MASKS' in rows[s]['blockers']
    for s in ['BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND']:
        assert not rows[s]['full_inference_eligibility'] and not rows[s]['current_completed_bar']


def test_frozen_model_features_threshold_and_cohort_are_unchanged():
    p=read(OUT/'reviewed_preview_policy.json'); old=read(BASE/'protocol_draft.json')
    assert p['feature_names']==old['feature_names'] and p['minimum_stocks']==old['minimum_stocks']==15
    assert p['minimum_history']==old['minimum_history']==126
    assert p['model_hash']==old['model_hash'] and p['universe']==old['universe']
    expected=read(BASE/'manual_evidence_requirements.json')['current_best_evidence_group_in_preregistered_order']
    assert [r['symbol'] for r in read(OUT/'sixteen_stock_evidence_matrix.json')]==expected
    assert p['status']=='REVIEWED_PREVIEW_ONLY' and old['status']=='PREPARED_NOT_APPROVED_INPUT_GATES_FAILED'


def test_current_source_availability_does_not_claim_historical_vintage():
    r=read(OUT/'inference_preview_receipt.json')
    assert available_before(r['source_availability'],r['preview_at'])
    assert not available_before(r['source_availability'],'2026-10-23T11:00:00+00:00')


def test_two_real_input_reconstructions_and_frozen_matrix_predictions_are_identical():
    a=read(OUT/'read_only_preview_run1.json'); b=read(OUT/'read_only_preview_run2.json')
    assert a==b and a['status']=='INFERENCE_VERIFIED_PREVIEW_ONLY'
    assert len(a['scores'])==33 and a['recorder']=='OFF' and not a['recorded']
    assert a['genuine_predictions']==a['genuine_outcomes']==0
    spec=read(ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
    returns,_,_,_,_,_=reconstruct()
    r=read(OUT/'inference_preview_receipt.json')
    reproduced=frozen_preview(returns,read(OUT/'forty_stock_evidence_matrix.json'),spec,
                             read(OUT/'reviewed_preview_policy.json'),cutoff=END,signal_session=SIGNAL,
                             preview_at=r['preview_at'],source_availability=r['source_availability'])
    assert reproduced==a and sha(reproduced)==r['preview_output_sha256']


def test_no_source_review_or_preview_mutated_prior_seals_or_accounts():
    b=read(OUT/'before.json')
    assert not compare(b['files'])['mismatches'] and not compare(b['runtime'])['mismatches']
    assert metadata()==b['env_metadata']
    events=Ledger.readonly(DB).events()
    assert not any(e['kind'] in {'PREDICTION','SCORE'} for e in events)
    # Prior blocked projections remain blocked; the V3 preview is not silently
    # published through the existing API or promoted to a genuine commitment.
    assert read(BASE/'inference_receipt.json')['status']=='ABSTAIN'
    assert read(PRIOR/'inference_receipt.json')['status']=='ABSTAIN'
