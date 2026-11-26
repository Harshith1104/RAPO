import copy
import sys
from pathlib import Path
import pytest
import pandas as pd

sys.path.insert(0,str(Path(__file__).parent))
from eligibility import qualification,membership_at,liquid_universe

CUTOFF='2020-05-01T09:00:00+05:30'


def evidence():
    return dict(observed_at='2020-04-30T18:00:00+05:30',completed_at='2020-04-30T17:00:00+05:30',source_sha256='a'*64,source_hash_verified=True,source_version='SYNTHETIC_NOT_NSE',identity_scope_supported=True,unit_scope_supported=True,action_scope_complete=True)


def member(sid='A'):
    return evidence()|dict(security_id=sid,symbol='SYMBOL_'+sid,isin='TEST_'+sid,series='EQ',status='ACTIVE',instrument_type='ORDINARY_FULLY_PAID_EQUITY',valid_from='2015-01-01',valid_to=None,listing_history_scope_supported=True,observed_listing_sessions=300)


def test_later_download_never_backdates_membership():
    m=member();m['observed_at']='2026-10-30T10:00:00+05:30'
    active,rejected=membership_at([m],'2020-05-01',CUTOFF)
    assert active=={} and rejected


def test_documented_bound_can_qualify_without_original_download():
    m=member();m['observed_at']='2026-10-30T10:00:00+05:30';m.update(availability_upper_bound='2020-04-30T19:00:00+05:30',bound_documented=True,contemporaneous_version_supported=True)
    assert 'A' in membership_at([m],'2020-05-01',CUTOFF)[0]
    m['contemporaneous_version_supported']=False
    assert not membership_at([m],'2020-05-01',CUTOFF)[0]


@pytest.mark.parametrize('stamp',[None,'2020-05-01T09:00:00+05:30','2020-05-02T09:00:00+05:30'])
def test_unknown_equal_future_availability_reject(stamp):
    m=member();m['observed_at']=stamp
    assert not qualification(m,CUTOFF)['eligible']


def test_naive_datetime_rejects():
    m=member();m['observed_at']='2020-04-30T18:00:00'
    with pytest.raises(ValueError,match='TIMEZONE'):qualification(m,CUTOFF)


def test_future_delisting_does_not_remove_present_security():
    first=member();later=member();later.update(valid_from='2021-01-01',status='DELISTED')
    assert 'A' in membership_at([first,later],'2020-05-01',CUTOFF)[0]


def test_known_effective_delisting_is_preserved_without_survivor_filter():
    first=member();later=member();later.update(valid_from='2020-04-30',status='DELISTED')
    assert not membership_at([first,later],'2020-05-01',CUTOFF)[0]


def test_later_revision_cannot_retroactively_remove_security():
    first=member();revised=member();revised.update(valid_from='2020-04-01',status='DELISTED',observed_at='2021-01-01T10:00:00+05:30')
    assert 'A' in membership_at([first,revised],'2020-05-01',CUTOFF)[0]


def test_symbol_reuse_conflict_rejected():
    a=member('A');b=member('B');b['symbol']=a['symbol']
    with pytest.raises(ValueError,match='AMBIGUOUS_LIVE_SYMBOL'):membership_at([a,b],'2020-05-01',CUTOFF)


def test_conflicting_equal_version_rejected():
    a=member();b=member();b['isin']='DIFFERENT'
    with pytest.raises(ValueError,match='AMBIGUOUS_MEMBERSHIP'):membership_at([a,b],'2020-05-01',CUTOFF)


def fixture():
    sessions=pd.bdate_range(end='2020-04-29',periods=60).strftime('%Y-%m-%d').tolist()
    members=[member('A'),member('B')];bars=[]
    for m in members:
        for day in sessions:bars.append(evidence()|dict(security_id=m['security_id'],session=day,isin=m['isin'],turnover=30000000 if m['security_id']=='A' else 40000000,volume=100000,turnover_unit='INR',volume_unit='SHARES'))
    return dict(records=members,bars=bars,decision_session='2020-05-01',cutoff=CUTOFF,information_session=sessions[-1],lookback_sessions=sessions,top_k=1,universe_scope=evidence()|dict(membership_export_complete=True))


def test_past_liquidity_selects_deterministically():
    result=liquid_universe(**fixture());assert result['selected'][0]['security_id']=='B' and not result['performance_used']


@pytest.mark.parametrize('fault',['partial','future'])
def test_partial_or_future_master_cannot_certify_representative_universe(fault):
    a=fixture()
    if fault=='partial':a['universe_scope']['membership_export_complete']=False
    else:a['universe_scope']['observed_at']='2026-10-30T10:00:00+05:30'
    result=liquid_universe(**a)
    assert not result['selected'] and result['rejections'][0]['security_id']=='ENTIRE_CANDIDATE_POOL'


def test_future_liquidity_cannot_select_current_universe():
    a=fixture();b=copy.deepcopy(a);new=copy.deepcopy(b['bars'][0]);new.update(session='2020-05-04',turnover=1e15)
    b['bars'].append(new)
    assert liquid_universe(**a)['selected']==liquid_universe(**b)['selected']


@pytest.mark.parametrize('fault',['missing_session','duplicate','unit','unknown_actions','late_source','identity','listing_age'])
def test_data_integrity_is_not_coerced(fault):
    a=fixture()
    if fault=='missing_session':a['bars']=[r for i,r in enumerate(a['bars']) if i!=60]
    elif fault=='duplicate':
        a['bars'].append(a['bars'][60].copy())
        with pytest.raises(ValueError,match='DUPLICATE'):liquid_universe(**a)
        return
    elif fault=='listing_age':a['records'][1]['listing_history_scope_supported']=False
    else:
        row=a['bars'][60]
        if fault=='unit':row['volume_unit']='ADJUSTED_SHARES'
        elif fault=='unknown_actions':row['action_scope_complete']=False
        elif fault=='late_source':row['observed_at']='2021-01-01T10:00:00+05:30'
        else:row['isin']='INCOMPATIBLE'
    result=liquid_universe(**a)
    assert result['selected'][0]['security_id']=='A' and any(v['security_id']=='B' for v in result['rejections'])
