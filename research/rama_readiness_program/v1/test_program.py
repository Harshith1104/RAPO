"""Synthetic source and accepted-entrypoint probes, with no new model fits."""
import copy
import json
import sqlite3
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from pathlib import Path
import pytest

sys.path.insert(0,str(Path(__file__).parent))
from common import ROOT,A,B,read,canonical,digest,now
from collector import InactiveCollector
import collector
import rank_entrypoint
from validation import validate


def sample():
    row=dict(security_id='QA_1',session='2022-01-03',isin='INE040A01034',open=100,high=102,low=99,close=101,volume=1000,turnover=101000,volume_unit='SHARES',turnover_unit='INR')
    body=canonical(dict(schema='RAMA_RESEARCH_SOURCE_V1',kind='BARS',records=[row])).encode()
    meta=dict(kind='BARS',logical_key='QA_1/2022-01-03',format='RESEARCH_JSON_V1',source_url='https://fixtures.invalid/bar',embedded_date='2022-01-03',version_label='SYNTHETIC_V1',http_status=200)
    return body,meta


def archive(tmp_path):return InactiveCollector(tmp_path/'archive',capture_class='SYNTHETIC_QA')


@pytest.mark.parametrize('capture_class',['FORWARD_SOURCE_OBSERVATION','REAL_OBSERVATION','PROSPECTIVE_RESEARCH_PREDICTION','OFF'])
def test_forward_modes_denied_before_any_directory_creation(tmp_path,capture_class):
    p=tmp_path/'must_not_exist'
    with pytest.raises(PermissionError,match='FORWARD_COLLECTION_DISABLED'):InactiveCollector(p,capture_class=capture_class)
    assert not p.exists()


def test_runtime_destination_denied_before_any_store_access():
    p=ROOT/'paper_trading/runtime/prospective-b45.sqlite3';before=digest(p)
    with pytest.raises(PermissionError,match='MISSION_SCRATCH_ONLY'):InactiveCollector(p.parent,capture_class='SYNTHETIC_QA')
    assert digest(p)==before


def test_symlink_destination_denied(tmp_path):
    p=tmp_path/'link';p.symlink_to(ROOT/'paper_trading/runtime',target_is_directory=True)
    with pytest.raises(PermissionError,match='SYMLINK'):InactiveCollector(p,capture_class='SYNTHETIC_QA')


def test_observed_time_is_actual_ingest_not_embedded_historical_date(tmp_path):
    a=archive(tmp_path);body,meta=sample();before=datetime.now(timezone.utc)
    event=a.ingest('one',body,meta);after=datetime.now(timezone.utc)
    assert before<=datetime.fromisoformat(event['payload']['intent']['first_seen_at_utc'])<=after
    assert event['payload']['intent']['metadata']['embedded_date']=='2022-01-03'
    assert a.as_of('2022-01-03T09:00:00+05:30')==[] and event['payload']['qualified'] is False


@pytest.mark.parametrize('field',['observed_at','first_seen_at_utc','qualified','genuine'])
def test_caller_cannot_supply_backdated_clock_or_authority_flags(tmp_path,field):
    a=archive(tmp_path);body,meta=sample();meta[field]='2020-01-01T00:00:00Z'
    with pytest.raises(ValueError,match='CLIENT_CLOCK'):a.ingest('one',body,meta)
    assert not a.events()


def test_idempotency_and_restart_ack_loss(tmp_path):
    a=archive(tmp_path);body,meta=sample();first=a.ingest('one',body,meta)
    b=InactiveCollector(a.root,capture_class='SYNTHETIC_QA');again=b.ingest('one',body,meta)
    assert first==again and len(b.events())==1 and not b.recover()


def test_same_request_different_bytes_is_not_silently_overwritten(tmp_path):
    a=archive(tmp_path);body,meta=sample();original=a.ingest('one',body,meta)
    with pytest.raises(ValueError,match='IDEMPOTENCY_CONFLICT'):a.ingest('one',body+b' ',meta)
    assert a.events()==[original]


def test_concurrent_duplicate_request_commits_exactly_once(tmp_path):
    a=archive(tmp_path);body,meta=sample()
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda _:a.ingest('one',body,meta),range(12)))
    assert len({e['event_hash'] for e in results})==1 and len(a.events())==1


def test_crash_after_preparation_resumes_original_observation(tmp_path):
    a=archive(tmp_path);body,meta=sample();intent=a.prepare('one',body,meta)
    assert a.events()==[]
    b=InactiveCollector(a.root,capture_class='SYNTHETIC_QA');events=b.recover()
    assert len(events)==1 and events[0]['payload']['intent']==intent and b.recover()==[]


def test_finalize_exception_rolls_back_manifest_and_ack_together(tmp_path,monkeypatch):
    a=archive(tmp_path);body,meta=sample();a.prepare('one',body,meta)
    original=collector.validate
    def crash(*args):raise RuntimeError('SIMULATED_VALIDATOR_FAILURE')
    monkeypatch.setattr(collector,'validate',crash)
    with pytest.raises(RuntimeError):a.finalize('one')
    assert a.events()==[]
    monkeypatch.setattr(collector,'validate',original)
    assert len(a.recover())==1 and len(a.events())==1


@pytest.mark.parametrize('table',['archive_meta','objects','intents','events','commits'])
def test_sql_update_delete_are_denied(tmp_path,table):
    a=archive(tmp_path);a.ingest('one',*sample())
    with a.connect() as c:
        with pytest.raises(sqlite3.IntegrityError,match='APPEND_ONLY'):c.execute(f'DELETE FROM {table}')


def test_raw_tampering_detected_even_if_admin_removes_one_trigger(tmp_path):
    a=archive(tmp_path);a.ingest('one',*sample())
    with a.connect() as c:
        c.execute('DROP TRIGGER no_objects_update');c.execute("UPDATE objects SET raw=X'7B7D'")
    with pytest.raises(ValueError,match='RAW_OBJECT_HASH_MISMATCH'):a.events()


def test_corrections_append_and_old_asof_stays_immutable(tmp_path):
    a=archive(tmp_path);body,meta=sample();first=a.ingest('one',body,meta);cut=now()
    corrected=json.loads(body);corrected['records'][0]['close']=100
    meta=dict(meta,version_label='SYNTHETIC_V2',amends=first['event_hash'])
    second=a.ingest('two',canonical(corrected).encode(),meta)
    assert len(a.events())==2 and a.as_of(cut)==[first]
    assert second['payload']['intent']['metadata']['amends']==first['event_hash']
    with a.connect() as c:assert c.execute('SELECT count(*) FROM objects').fetchone()[0]==2


def test_unknown_or_wrong_scope_amendment_denied(tmp_path):
    a=archive(tmp_path);body,meta=sample()
    with pytest.raises(ValueError,match='AMENDMENT_REFERENCE_UNKNOWN'):a.prepare('bad',body,dict(meta,amends='0'*64))
    first=a.ingest('one',body,meta)
    with pytest.raises(ValueError,match='AMENDMENT_SCOPE_MISMATCH'):a.prepare('two',body,dict(meta,amends=first['event_hash'],logical_key='OTHER'))


def test_malformed_response_is_preserved_and_rejected(tmp_path):
    a=archive(tmp_path);_,meta=sample();event=a.ingest('one',b'{broken',meta)
    assert event['payload']['validation']['format_status']=='REJECTED' and not event['payload']['qualified']
    with a.connect() as c:assert c.execute('SELECT raw FROM objects').fetchone()[0]==b'{broken'


def test_wrong_JSON_top_level_is_quarantined_without_permanent_recovery_failure(tmp_path):
    a=archive(tmp_path);_,meta=sample();event=a.ingest('wrong_top',b'[]',meta)
    assert event['payload']['validation']['format_status']=='REJECTED' and not a.recover()


def test_zip_expansion_cap_checked_before_reading_source():
    import io,zipfile
    blob=io.BytesIO()
    with zipfile.ZipFile(blob,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('cm03JAN2022bhav.csv',b' '*5000001)
    _,meta=sample();meta['format']='NSE_BHAV_ZIP'
    assert 'ZIP_MEMBER_SCOPE' in validate(blob.getvalue(),meta)['errors']


@pytest.mark.parametrize('change',[dict(isin='BROKEN'),dict(volume=0),dict(volume_unit='LOTS'),dict(close=200),dict(turnover=float('inf'))])
def test_invalid_identity_units_or_prices_fail_format(change):
    body,meta=sample();d=json.loads(body);d['records'][0].update(change)
    body=json.dumps(d).encode() # Deliberately permit an invalid Infinity fixture.
    assert validate(body,meta)['format_status']=='REJECTED'


def test_missing_exit_entitlement_cannot_be_marked_known():
    d=dict(schema='RAMA_RESEARCH_SOURCE_V1',kind='EXIT',records=[dict(event_id='QA_EXIT',security_id='QA_1',event_type='DELISTING',effective_date='2022-01-19',payoff_known=True,cash_per_share=None)])
    _,meta=sample();meta.update(kind='EXIT')
    assert 'PAYOFF_CLAIM_WITHOUT_ENTITLEMENT' in validate(canonical(d).encode(),meta)['errors']
    d['records'][0]['payoff_known']=False
    q=validate(canonical(d).encode(),meta)
    assert q['format_status']=='PASS' and not q['historical_or_prospective_qualification']


def test_config_or_destination_drift_cannot_enable_forward_ingest(tmp_path):
    a=archive(tmp_path);a.capture_class='FORWARD_SOURCE_OBSERVATION'
    with pytest.raises(PermissionError,match='FORWARD_COLLECTION_DISABLED'):a.ingest('one',*sample())
    a.capture_class='SYNTHETIC_QA';a.path=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    with pytest.raises(PermissionError,match='DESTINATION_DRIFT'):a.ingest('one',*sample())


def test_network_and_prediction_apis_are_disabled(tmp_path):
    a=archive(tmp_path)
    with pytest.raises(PermissionError,match='NETWORK_ACQUISITION_DISABLED'):a.acquire()
    with pytest.raises(PermissionError,match='PREDICTION_RECORDING_DISABLED'):a.record_prediction()


def test_read_only_verification_never_creates_a_missing_archive(tmp_path):
    path=tmp_path/'missing'
    with pytest.raises(ValueError,match='EXISTING_CLOSED_ARCHIVE_REQUIRED'):InactiveCollector.verify_existing(path,capture_class='SYNTHETIC_QA')
    assert not path.exists()


def test_read_only_verification_preserves_exact_archive_bytes(tmp_path):
    a=archive(tmp_path);event=a.ingest('one',*sample());before=digest(a.path)
    assert InactiveCollector.verify_existing(a.root,capture_class='SYNTHETIC_QA')==[event]
    assert digest(a.path)==before


def test_rank_review_binds_exact_inactive_candidate():
    r=rank_entrypoint.review(A/'proposed_registration_payload_DRAFT.json')
    assert r['package_identity']=='PASS' and r['readiness_to_request_inactive_registration_and_design_review']=='GO'
    assert r['readiness_to_request_genuine_deployment_or_activation']=='NO_GO' and not r['activated']


def test_fabricated_registration_authority_is_denied(tmp_path):
    d=read(A/'proposed_registration_payload_DRAFT.json');d['registration_authorized']=True
    p=tmp_path/'not_authority.json';p.write_text(json.dumps(d))
    with pytest.raises(PermissionError,match='REVIEW_ONLY'):rank_entrypoint.review(p)


def test_changed_processing_subject_does_not_inherit_acceptance(tmp_path):
    d=read(A/'proposed_registration_payload_DRAFT.json');d['proposed_processing_hash']='0'*64
    p=tmp_path/'changed_subject.json';p.write_text(json.dumps(d))
    with pytest.raises(ValueError,match='PROCESSING_BINDING_MISMATCH'):rank_entrypoint.review(p)


def test_registration_payload_cannot_misstate_accepted_pin_set(tmp_path):
    d=read(A/'proposed_registration_payload_DRAFT.json');d['processing_code_pins']['research/safety_control_capture/adapter.py']='0'*64
    p=tmp_path/'wrong_pins.json';p.write_text(json.dumps(d))
    with pytest.raises(ValueError,match='REGISTRATION_PIN_SET_MISMATCH'):rank_entrypoint.review(p)


def test_review_payload_cannot_propose_an_active_registration(tmp_path):
    d=read(A/'proposed_registration_payload_DRAFT.json');d['proposed_registered_record_status']='ACTIVE'
    p=tmp_path/'wrong_status.json';p.write_text(json.dumps(d))
    with pytest.raises(PermissionError,match='INACTIVE_SUBJECT_ONLY'):rank_entrypoint.review(p)


def test_active_registry_edit_would_break_an_accepted_immutable_data_pin(monkeypatch):
    from research.safety_control_capture import binding
    p=read(binding.OUT/'candidate_protocol_revision9.json')
    path=ROOT/'outputs/b4_9_1/v1/active_registry.json';original=binding.digest
    assert p['processing']['data_hashes']['outputs/b4_9_1/v1/active_registry.json']==digest(path)
    # Pure digest-observation probe; no registry/config/source bytes change.
    monkeypatch.setattr(binding,'digest',lambda candidate:'0'*64 if Path(candidate)==path else original(candidate))
    with pytest.raises(ValueError,match='IMMUTABLE_PROCESSING_DATA_CHANGED'):binding.validate(p,rank_entrypoint.sha(p))


def test_rank_scratch_restart_retry_reuses_single_checkpoint():
    root=A/'scratch'/'tests'/uuid.uuid4().hex
    r=rank_entrypoint.scratch_checkpoint(root)
    assert r['checkpoint_count']==1 and r['qa_checkpoint_hash']==r['retry_hash'] and r['all_events_synthetic']


def test_genuine_request_denied_before_rank_fixture_creation():
    root=A/'scratch'/'tests'/uuid.uuid4().hex
    with pytest.raises(PermissionError,match='GENUINE_ENTRYPOINT_DISABLED'):rank_entrypoint.scratch_checkpoint(root,genuine=True)
    assert not root.exists()


def test_future_protocol_never_relabels_legacy_data_or_grants_execution():
    p=read(B/'prospective_momentum_protocol_PROPOSED.json')
    assert p['status']=='INACTIVE_UNREGISTERED_UNAPPROVED' and all(x is False for x in p['authority'].values())
    assert p['runway']['required_captured_price_levels']==253
    assert p['chronological_evaluation']['evaluation_years']==['Y','Y+1','Y+2']
    assert p['primary_pair']['alpha']==100 and p['maturity']['proposed_grace_sessions']==5
    assert p['execution_this_mission']['model_fits']==0 and p['sample_gates']['minimum_evaluation_dates']==500
    assert p['gate_timing']['final_analysis_requires_future_evaluation_coverage'] is True
    assert p['gate_timing']['future_test_outcomes_required_before_first_fit'] is False
