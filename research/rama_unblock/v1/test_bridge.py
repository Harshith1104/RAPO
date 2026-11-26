"""New adversarial cases against the unchanged frozen eligibility diagnostic.

Synthetic complete scopes exercise rules; real incomplete scopes never inherit
the fixtures' flags. These are authored checks, not an external acceptance.
"""
import copy
import csv
import sys
from pathlib import Path
import pytest

sys.path.insert(0,str(Path(__file__).parent))
import bridge
from common import ROOT,B,PRIOR,CUTOFF,DAY,read,digest


def data():
    window=read(B/'proof_specification.json')['exact60_sessions']
    support=dict(source_hash_verified=True,source_sha256='d'*64,source_version='SYNTHETIC_V1',
        observed_at='2021-12-31T17:00:00+05:30',completed_at='2021-12-31T16:00:00+05:30',
        identity_scope_supported=True,unit_scope_supported=True,action_scope_complete=True)
    member=dict(support,security_id='SYNTH_A',symbol='HISTORICAL_NAME',isin='SYNTH_ISIN_A',series='EQ',
        valid_from='2020-01-01',valid_to=None,status='ACTIVE',instrument_type='ORDINARY_FULLY_PAID_EQUITY',
        listing_history_scope_supported=True,observed_listing_sessions=500)
    bars=[dict(support,security_id='SYNTH_A',symbol='HISTORICAL_NAME',isin='SYNTH_ISIN_A',session=s,
        volume=1000,turnover=30000000,turnover_unit='INR',volume_unit='SHARES') for s in window]
    return dict(records=[member],bars=bars,decision_session=DAY,cutoff=CUTOFF,information_session=window[-1],lookback_sessions=window,
        universe_scope=dict(support,membership_export_complete=True))


def test_future_listed_security_cannot_enter_past_even_with_large_liquidity():
    d=data();d['records'][0]['valid_from']='2022-01-04'
    assert bridge.frozen.liquid_universe(**d)['selected']==[]


def test_later_delisting_does_not_retroactively_remove_historical_name():
    d=data();later=dict(d['records'][0],valid_from='2022-01-12',status='DELISTED',observed_at='2022-01-10T17:00:00+05:30',completed_at='2022-01-10T16:00:00+05:30')
    d['records'].append(later)
    before=bridge.frozen.liquid_universe(**d)
    assert before['selected'][0]['symbol']=='HISTORICAL_NAME'
    active,_=bridge.frozen.membership_at(d['records'],'2022-01-13','2022-01-13T09:00:00+05:30')
    assert not active


def test_announced_future_series_change_does_not_hide_current_EQ():
    d=data();d['records'].append(dict(d['records'][0],valid_from='2022-01-04',series='BE'))
    assert len(bridge.frozen.liquid_universe(**d)['selected'])==1


@pytest.mark.parametrize('change',[
    dict(isin='INCOMPATIBLE_NEW_SHARE_UNIT'),dict(volume_unit='LOTS'),
    dict(action_scope_complete=False),dict(source_hash_verified=False),
    dict(observed_at='2026-10-30T10:00:00+05:30'),dict(volume=0),
])
def test_unknown_revised_or_incompatible_bar_cannot_be_silently_used(change):
    d=data();d['bars'][0].update(change)
    assert bridge.frozen.liquid_universe(**d)['selected']==[]


def test_missing_canonical_session_not_replaced_or_zero_filled():
    d=data();d['bars'].pop()
    r=bridge.frozen.liquid_universe(**d)
    assert not r['selected'] and any('MISSING_CANONICAL_LIQUIDITY_SESSION' in x['reason'] for x in r['rejections'])


def test_duplicate_security_session_is_an_error():
    d=data();d['bars'].append(copy.deepcopy(d['bars'][0]))
    with pytest.raises(ValueError,match='DUPLICATE_SECURITY_SESSION'):bridge.frozen.liquid_universe(**d)


def test_different_securities_sharing_live_symbol_are_not_merged():
    d=data();d['records'].append(dict(d['records'][0],security_id='SYNTH_B',isin='SYNTH_ISIN_B'))
    with pytest.raises(ValueError,match='AMBIGUOUS_LIVE_SYMBOL_IDENTITY'):bridge.frozen.liquid_universe(**d)


def test_d_minus_one_and_decision_day_liquidity_cannot_change_selection():
    d=data();original=bridge.frozen.liquid_universe(**d)['selected']
    for s in ['2021-12-31',DAY]:d['bars'].append(dict(d['bars'][0],session=s,turnover=9000000000000))
    assert bridge.frozen.liquid_universe(**d)['selected']==original
    assert original[0]['median_turnover_inr']==30000000


def test_availability_at_cutoff_is_too_late_and_lag_assumption_is_insufficient():
    d=data();d['universe_scope']['observed_at']=CUTOFF
    assert not bridge.frozen.liquid_universe(**d)['selected']
    d['universe_scope'].update(observed_at='2026-10-30T10:00:00+05:30',availability_upper_bound='2021-12-31T18:00:00+05:30',bound_documented=False,contemporaneous_version_supported=False)
    assert not bridge.frozen.liquid_universe(**d)['selected']


def test_timezone_free_cutoff_rejected():
    with pytest.raises(ValueError,match='TIMEZONE_REQUIRED'):bridge.frozen.aware('2022-01-03T09:00:00')


def test_exact_archived_payload_hash_and_bound_not_transferable_to_revisions():
    receipt=next(r for r in read(PRIOR/'archived_master_replay_receipts.json') if r.get('cdx_sha1_match'))
    raw=(ROOT/receipt['file']).read_bytes()
    assert bridge.exact_version_bound(raw,receipt)=='2022-01-02T15:49:32+00:00'
    with pytest.raises(ValueError,match='DIGEST_MISMATCH'):bridge.exact_version_bound(raw+b'\n',receipt)


def test_actual_master_contains_duplicate_series_and_partly_paid_equity():
    with (B/'security_qualification_matrix.csv').open() as f:rows=list(csv.DictReader(f))
    nat=[r for r in rows if r['symbol']=='NATNLSTEEL']
    assert {r['reported_series'] for r in nat}=={'EQ','BE'}
    assert all('MULTIPLE_MASTER_SERIES_SAME_ISIN' in r['reason'] for r in nat)
    assert all(not r['qualified']=='True' for r in rows)
    assert any(r['symbol']=='PATINTPP' and 'PARTLY_PAID_SOURCE_FIELDS' in r['reason'] for r in rows)


def test_real_unknown_full_scope_denies_even_if_individual_rows_look_liquid():
    r=read(B/'frozen_eligibility_denial.json')
    assert r['selected']==[] and 'COMPLETE_DATED_UNIVERSE_SCOPE_REQUIRED' in r['rejections'][0]['reason']
    d=data();d['universe_scope']['membership_export_complete']=False
    assert bridge.frozen.liquid_universe(**d)['selected']==[]


def test_ambiguous_payoffs_remain_unknown_and_non_survivors_are_retained():
    with (B/'exit_and_non_survivor_coverage.csv').open() as f:rows=list(csv.DictReader(f))
    assert {r['symbol'] for r in rows}>={'SINTEX','DHFL','GTNTEX','PATSPINLTD','GDL','NTL'}
    assert all(r['cash_or_conversion_payoff']=='UNKNOWN' and r['excluded_because_later_disappeared']=='False' for r in rows)


def test_SINTEX_future_effective_change_and_GULPOLY_current_change_kept_distinct():
    facts=bridge.events()
    assert next(r for r in facts if r['symbol']=='SINTEX')['effective_date']=='2022-01-04'
    g=next(r for r in facts if r['symbol']=='GULPOLY')
    assert g['effective_date']==DAY and g['exact_version_available_by_cutoff']=='UNKNOWN'


def test_original_canonical_special_is_in_exact60_window():
    spec=read(B/'proof_specification.json')
    assert spec['information_session']=='2021-12-30' and len(spec['exact60_sessions'])==60
    assert '2021-11-04' in spec['exact60_sessions'] and '2021-12-31' not in spec['exact60_sessions']


def test_no_qualified100_or_changed_protocol():
    spec=read(B/'proof_specification.json')
    assert digest(ROOT/spec['frozen_source'])==spec['sha256']
    counts=read(B/'reconstruction_counts.json')
    assert counts['historically_qualified_securities']==0 and counts['certified_selected100']==[]
