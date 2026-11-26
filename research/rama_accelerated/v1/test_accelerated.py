"""Focused QA tests only: no real data performance, fitting or live recording."""
import copy,json,sqlite3,sys,uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).parent))
from common import *
from archive import InactiveCollector,snapshot,review_for,prior
from fixtures import fixture,amended_outcome,documents
from evaluation import *
from runway import long_runway,scenarios

@pytest.fixture(scope='module')
def fx():return fixture(B/'scratch/tests'/uuid.uuid4().hex)
def alter(s,fn):
 s=copy.deepcopy(s);fn(s['documents']);s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']});return s
def source_archive():return InactiveCollector(B/'scratch/tests'/uuid.uuid4().hex,capture_class='SYNTHETIC_QA')
def bodymeta():
 body=canonical(dict(schema='RAMA_RESEARCH_SOURCE_V1',kind='STATUS',records=[dict(event_id='QA',security_id='QA',event_type='NONE',effective_date='2040-01-02')])).encode()
 return body,dict(kind='STATUS',logical_key='QA_TEST',format='RESEARCH_JSON_V1',source_url='https://fixtures.invalid/test',embedded_date='2040-01-02',version_label='QA',http_status=200)

def test_rank_exact_review_and_all_previous_seals():
 r=sealed_private('rank_entrypoint').review(A/'proposed_inactive_registration_payload.json')
 assert r['package_identity']=='PASS' and r['readiness_to_request_genuine_deployment_or_activation']=='NO_GO'
 for p in ['outputs/rama_rank_candidate9_acceptance/v1/completion_receipt.json','outputs/rama_rank_entrypoint_review/v1/completion_receipt.json','outputs/rama_x_prospective_program/v1/completion_receipt.json']:check_seal(ROOT/p)
def test_rank_genuine_mode_denies_before_any_scratch_creation():
 p=B/'scratch/tests'/uuid.uuid4().hex
 with pytest.raises(PermissionError,match='GENUINE_ENTRYPOINT_DISABLED'):sealed_private('rank_entrypoint').scratch_checkpoint(p,genuine=True)
 assert not p.exists()
def test_accepted_inherited_guard_denies_with_synthetic_approvals():
 m=module('_guard_probe',ROOT/'research/rama_unblock/v1/guard_fixtures.py')
 r=m.run_case(B/'scratch/tests'/uuid.uuid4().hex,qa=False)
 assert r['reason']=='UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN' and not r['ledger_created']
def test_rank_restart_checkpoint_reuses_one_event():
 r=sealed_private('rank_entrypoint').scratch_checkpoint(B/'scratch/tests'/uuid.uuid4().hex)
 assert r['events']==2 and r['checkpoint_count']==1 and r['retry_hash']==r['qa_checkpoint_hash']

@pytest.mark.parametrize('kind',['REAL_OBSERVATION','FORWARD_SOURCE_OBSERVATION','PROSPECTIVE_RESEARCH_PREDICTION'])
def test_no_forward_collector_mode_or_directory(kind):
 p=B/'scratch/tests'/uuid.uuid4().hex
 with pytest.raises(PermissionError,match='FORWARD_COLLECTION_DISABLED'):InactiveCollector(p,capture_class=kind)
 assert not p.exists()
def test_source_retry_concurrency_and_restart_is_idempotent():
 a=source_archive();body,meta=bodymeta();intent=a.prepare('one',body,meta)
 assert not a.events()
 restarted=InactiveCollector(a.root,capture_class='SYNTHETIC_QA');e=restarted.recover()[0]
 with ThreadPoolExecutor(max_workers=4) as pool:r=list(pool.map(lambda _:restarted.ingest('one',body,meta),range(8)))
 assert all(x['event_hash']==e['event_hash'] for x in r) and len(a.events())==1
 assert r[0]['payload']['intent']==intent
def test_missing_or_modified_raw_is_detected_and_sql_delete_denied():
 a=source_archive();a.ingest('one',*bodymeta())
 with a.connect() as c:
  with pytest.raises(sqlite3.IntegrityError,match='APPEND_ONLY'):c.execute('DELETE FROM events')
  c.execute('DROP TRIGGER no_objects_update');c.execute("UPDATE objects SET raw=X'7B7D'")
 with pytest.raises(ValueError,match='RAW_OBJECT_HASH_MISMATCH'):a.events()
def test_source_client_clock_not_accepted():
 a=source_archive();body,meta=bodymeta();meta['observed_at']='2020-01-01T00:00:00Z'
 with pytest.raises(ValueError,match='CLIENT_CLOCK'):a.ingest('one',body,meta)
def test_incomplete_scope_review_and_late_review_block(fx):
 r=copy.deepcopy(fx['review']);r['complete_scopes'].remove('EXIT')
 with pytest.raises(ValueError,match='COMPLETE_SCOPE_REVIEW'):snapshot(fx['archive'],fx['day']+'T09:00:00+05:30',r)
 r=copy.deepcopy(fx['review']);r['reviewed_at']=fx['day']+'T09:00:00+05:30'
 with pytest.raises(ValueError,match='LATE_SCOPE_REVIEW'):snapshot(fx['archive'],fx['day']+'T09:00:00+05:30',r)
def test_source_amendment_branches_are_quarantined():
 a=source_archive();body,meta=bodymeta();root=a.ingest('root',body,meta)
 a.ingest('branchA',body,dict(meta,amends=root['event_hash'],version_label='QA_A'))
 a.ingest('branchB',body,dict(meta,amends=root['event_hash'],version_label='QA_B'))
 with pytest.raises(ValueError,match='AMBIGUOUS_AMENDMENT_BRANCH'):snapshot(a,'2041-01-01T00:00:00Z',review_for(a.events()))
def test_malformed_HTTP_source_remains_raw_and_unqualified():
 a=source_archive();body,meta=bodymeta();e=a.ingest('http_failure',body,dict(meta,http_status=503))
 assert e['payload']['validation']['format_status']=='REJECTED' and not e['payload']['qualified']
 with a.connect() as c:assert c.execute('SELECT raw FROM objects').fetchone()[0]==body
def test_future_source_amendment_cannot_enter_old_snapshot(fx,monkeypatch):
 old=next(e for e in fx['events'] if e['payload']['intent']['metadata']['kind']=='ACTIONS');m=dict(old['payload']['intent']['metadata'],version_label='QA_LATE',amends=old['event_hash'])
 doc=copy.deepcopy(fx['docs']['ACTIONS']);doc['records'][0]['event_id']='QA_LATE'
 # Explicit simulated test clock; data class staysSYNTHETIC_QA. Not a claimed
 # observation of actual2040 market evidence or backdated historical availability.
 monkeypatch.setattr(prior,'now',lambda:fx['day']+'T10:00:00+05:30')
 fx['archive'].ingest('QA_LATE_ACTION',canonical(doc).encode(),m)
 again=snapshot(fx['archive'],fx['day']+'T09:00:00+05:30',fx['review'])
 assert again['snapshot_hash']==fx['snapshot']['snapshot_hash']
def test_future_listing_excluded_without_future_survivor_filter(fx):
 def change(d):d['MASTER']['records'][0]['valid_from']='2099-01-01'
 s=alter(fx['snapshot'],change);f=make_forecast(s,fx['day'])
 assert 'QA000' not in [r['security_id'] for r in f['cohort']] and len(f['cohort'])==100
def test_later_suspension_does_not_remove_current_member(fx):
 s=alter(fx['snapshot'],lambda d:d['STATUS']['records'].append(dict(event_id='future',security_id='QA000',event_type='SUSPENSION',effective_date='2099-01-01')))
 f=make_forecast(s,fx['day']);assert 'QA000' in [r['security_id'] for r in f['cohort']]
def test_current_series_or_paidup_exclusion_is_shared_by_arms(fx):
 s=alter(fx['snapshot'],lambda d:d['MASTER']['records'][0].update(series='BE'))
 f=make_forecast(s,fx['day']);assert 'QA000' not in f['monthly_universe']['members'] and all('baseline' in r and 'challenger' in r for r in f['cohort'])
def test_insufficient_breadth_cannot_use_a_smaller_unannounced_universe(fx):
 s=alter(fx['snapshot'],lambda d:d['MASTER'].update(records=d['MASTER']['records'][:99]))
 with pytest.raises(ValueError,match='FEWER_THAN100'):make_forecast(s,fx['day'])
@pytest.mark.parametrize('issue',['stale','partial','duplicate_symbol','duplicate_bar','unit','split'])
def test_ambiguous_or_incomplete_data_fail_closed_or_exclude_before_both_arms(fx,issue):
 def change(d):
  if issue=='stale':d['MASTER']['asof_session']='2030-01-01'
  elif issue=='partial':d['EXIT']['export_complete']=False
  elif issue=='duplicate_symbol':d['MASTER']['records'][1]['symbol']=d['MASTER']['records'][0]['symbol']
  elif issue=='duplicate_bar':d['BARS']['records'].append(d['BARS']['records'][0])
  elif issue=='unit':
   for r in d['BARS']['records']:
    if r['security_id']=='QA000':r['volume_unit']='LOTS'
  else:d['ACTIONS']['records'].append(dict(event_id='split',security_id='QA000',event_type='SPLIT',effective_date=d['BARS']['records'][0]['session']))
 s=alter(fx['snapshot'],change)
 if issue in ['unit','split']:
  f=make_forecast(s,fx['day']);assert 'QA000' not in f['monthly_universe']['members']
 else:
  with pytest.raises(ValueError):make_forecast(s,fx['day'])
def test_future_bars_and_liquidity_cannot_change_past_forecast(fx):
 f=make_forecast(fx['snapshot'],fx['day'])
 r=dict(fx['allbars'][-1],session=fx['day'],turnover=1e20,TR_level=1e10)
 s=alter(fx['snapshot'],lambda d:d['BARS']['records'].append(r))
 g=make_forecast(s,fx['day'])
 assert f['cohort']==g['cohort']
def test_fixed_feature_windows_and_rank_weights_match_contract(fx):
 f=make_forecast(fx['snapshot'],fx['day']);r=f['cohort'][0]
 levels=[x['TR_level'] for x in fx['docs']['BARS']['records'] if x['security_id']==r['security_id']][-26:]
 assert r['M']==pytest.approx(np.log(levels[-6]/levels[0])) and r['Q']==pytest.approx(-np.log(levels[-1]/levels[-6]))
 assert all(-.5<=v['baseline']<=.5 and -.5<=v['challenger']<=.5 for v in f['cohort'])
def test_existing_monthly_cohort_is_not_replaced_by_later_liquidity(fx):
 f=make_forecast(fx['snapshot'],fx['day']);s=copy.deepcopy(fx['snapshot']);sessions=[r['session'] for r in s['documents']['CALENDAR']['records']];tomorrow=sessions[sessions.index(fx['day'])+1]
 for kind in ['MASTER','STATUS','EXIT','ACTIONS']:s['documents'][kind]['asof_session']=tomorrow
 for r in s['documents']['BARS']['records']:
  if r['security_id']=='QA104':r['turnover']=1e20
 # Add next d-2 information slot from synthetic source; no outcome is consumed.
 nextinfo=sessions[sessions.index(tomorrow)-2]
 s['documents']['BARS']['records'] += [r for r in fx['allbars'] if r['session']==nextinfo]
 s['cutoff']=tomorrow+'T09:00:00+05:30';s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 g=make_forecast(s,tomorrow,monthly=f['monthly_universe'])
 assert g['monthly_universe']==f['monthly_universe'] and 'QA104' not in [r['security_id'] for r in g['cohort']]
def test_cost_turnover_counts_entry_and_replacement_without_net_claim(fx):
 f=make_forecast(fx['snapshot'],fx['day']);cost=sleeve_cost_sensitivity(f)
 assert cost['sleeve_one_way_turnover']==pytest.approx(.2) and sum(cost['target_weights'].values())==pytest.approx(.2)
 assert sleeve_cost_sensitivity(f,cost['target_weights'])['sleeve_one_way_turnover']==0
 assert cost['one_way_cost_fraction_total_capital']['50']==pytest.approx(.001) and cost['paper_execution'] is False
def test_deterministic_model_binding_covers_reused_collector_and_versions(fx):
 m=model_binding();assert m==model_binding() and m['training_dates']==0
 assert 'research/rama_readiness_program/v1/collector.py' in m['source_hashes'] and m['library_versions']['numpy']
def test_real_forecast_flag_and_changed_snapshot_rejected(fx):
 with pytest.raises(PermissionError,match='GENUINE_RESEARCH'):make_forecast(fx['snapshot'],fx['day'],data_class='FORWARD_SOURCE_OBSERVATION')
 s=copy.deepcopy(fx['snapshot']);s['documents']['MASTER']['asof_session']='2099-01-01'
 with pytest.raises(ValueError,match='SNAPSHOT_HASH'):make_forecast(s,fx['day'])
def test_forecast_schema_and_model_identity_tampering_rejected(fx):
 f=make_forecast(fx['snapshot'],fx['day']);f['cohort'][0]['challenger']=9
 with pytest.raises(ValueError,match='FORECAST_HASH'):validate_forecast(f)
def test_forecast_receipt_retry_is_immutable(fx):
 f=make_forecast(fx['snapshot'],fx['day']);a=source_archive();one=record_fixture(a,f,'FORECAST');two=record_fixture(a,f,'FORECAST')
 assert one['event_hash']==two['event_hash'] and len(a.events())==1
@pytest.fixture(scope='module')
def outcome_fx():
 fx=fixture(B/'scratch/tests'/uuid.uuid4().hex);f=make_forecast(fx['snapshot'],fx['day']);s=amended_outcome(fx)
 s['cutoff']=f['calendar_marks'][9]['close'];s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 return fx,f,s
def test_outcomes_not_examined_before_maturity_even_if_present(outcome_fx):
 _,f,s=outcome_fx
 s=copy.deepcopy(s);s['cutoff']=f['calendar_marks'][3]['close'];s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 # A poison bar would fail if the outcome code inspected its fields too early.
 s=alter(s,lambda d:d['BARS'].update(records=[{'must_not_read_prices':True}]))
 o=mature(f,s,f['calendar_marks'][3]['close']);assert o['status']=='PENDING' and o['returns']=={}
def test_full_synthetic_integration_and_matched_rank_IC(outcome_fx):
 _,f,s=outcome_fx;o=mature(f,s,f['calendar_marks'][9]['close']);metrics=paired_ic(f,o)
 assert len(o['returns'])==100 and metrics['n']==100 and np.isfinite(metrics['delta'])
 assert metrics['delta']==pytest.approx(metrics['challenger']-metrics['baseline'])
def test_ambiguous_exit_pending_then_censor_and_first_terminal_freezes(outcome_fx):
 _,f,s=outcome_fx
 s=alter(s,lambda d:d['EXIT']['records'].append(dict(event_id='unknown_exit',security_id='QA000',event_type='DELISTING',effective_date=f['outcome_sessions'][2],payoff_known=False)))
 s['cutoff']=f['calendar_marks'][8]['close'];s['snapshot_hash']=sha({k:v for k,v in s.items() if k not in ['snapshot_hash','genuine_forward_qualification']})
 pending=mature(f,s,f['calendar_marks'][8]['close']);assert pending['pending']['QA000']=='TERMINAL_PAYOFF_UNKNOWN'
 terminal=mature(f,s,'2041-01-01T00:00:00+00:00');assert terminal['censored']['QA000']=='TERMINAL_PAYOFF_UNKNOWN' and 'QA000' not in terminal['returns']
 a=source_archive();record_fixture(a,terminal,'OUTCOME')
 clean=mature(f,outcome_fx[2],'2041-01-02T00:00:00+00:00');record_fixture(a,clean,'OUTCOME')
 assert primary_outcome(a,f['prediction_id'])==terminal and len(a.events())==2
def test_dividend_entitlement_and_split_share_units_handled_explicitly(outcome_fx):
 _,f,s=outcome_fx
 act=dict(event_id='div',security_id='QA000',event_type='DIVIDEND',effective_date=f['outcome_sessions'][2],entitlement_supported=True,cash_per_share=2)
 s2=alter(s,lambda d:d['ACTIONS']['records'].append(act));base=mature(f,s,f['calendar_marks'][9]['close']);div=mature(f,s2,f['calendar_marks'][9]['close'])
 entry=next(r['open'] for r in s['documents']['BARS']['records'] if r['security_id']=='QA000' and r['session']==f['decision_session'])
 assert div['returns']['QA000']-base['returns']['QA000']==pytest.approx(2/entry)
 split=dict(event_id='splitlabel',security_id='QA001',event_type='SPLIT',effective_date=f['outcome_sessions'][2],entitlement_supported=True,share_factor=2)
 def apply(d):
  d['ACTIONS']['records'].append(split)
  for r in d['BARS']['records']:
   if r['security_id']=='QA001' and r['session']==f['outcome_sessions'][-1]:r['close']/=2
 split_o=mature(f,alter(s,apply),f['calendar_marks'][9]['close'])
 assert split_o['returns']['QA001']==pytest.approx(base['returns']['QA001'])
def test_calendar_revision_does_not_redefine_old_endpoint(outcome_fx):
 _,f,s=outcome_fx
 def change(d):
  d['CALENDAR']['records']=[r for r in d['CALENDAR']['records'] if r['session']!=f['outcome_sessions'][2]]
 with pytest.raises(ValueError,match='CALENDAR_REVISION_QUARANTINED'):mature(f,alter(s,change),f['calendar_marks'][9]['close'])
def test_late_outcome_source_cannot_be_read_as_earlier_assessment(outcome_fx):
 _,f,s=outcome_fx
 with pytest.raises(ValueError,match='OUTCOME_SOURCE_NOT_AVAILABLE'):mature(f,s,f['calendar_marks'][4]['close'])
def test_explicit_terminal_zero_is_not_inferred_from_missing_exit(outcome_fx):
 _,f,s=outcome_fx
 def change(d):d['EXIT']['records'].append(dict(event_id='documented_zero',security_id='QA000',event_type='DELISTING',effective_date=f['outcome_sessions'][2],payoff_known=True,entitlement_supported=True,cash_per_original_share=0))
 o=mature(f,alter(s,change),f['calendar_marks'][9]['close'])
 assert o['returns']['QA000']==-1 and 'QA000' not in o['censored']
def test_negative_and_zero_results_reportable_without_horizon_shortcuts():
 assert final_decision([-.01]*504,matched_outcome_fraction=1)['decision']=='NULL_OR_NEGATIVE'
 assert final_decision([0.]*504,matched_outcome_fraction=1)['decision']=='NULL_OR_NEGATIVE'
 assert final_decision([.1]*126,matched_outcome_fraction=1)['decision']=='BLOCKED'
 assert final_decision([.1]*504,matched_outcome_fraction=.9)['decision']=='BLOCKED'
def test_dependence_resampling_uses_dates_keeps_gaps_and_stride():
 x=[.02*np.sin(i*.2) if i%10 else None for i in range(130)]
 a=uncertainty(x,replicates=100);b=uncertainty(x,replicates=100)
 assert a==b and a['scheduled']==130 and a['usable']==117 and a['block']==20
def test_runway_exact_reconstruction_and_no_power_manufacture():
 x=long_runway();assert x['matched_saved'] and x['original_min']==pytest.approx(7.208) and x['original_max']==pytest.approx(8.292)
 r=[r for r in scenarios() if r['assumed_effect']==.005]
 assert all(r['normal_approx_MDE80']>.005 for r in r) and r[-1]['coverage_gate_expected_pass'] is False
def test_frozen_horizon_no_tuning_and_unapproved_state():
 p=read(B/'protocol_config.json');seal=read(B/'pre_evaluation_design_receipt.json')
 assert p['primary_horizon_sessions']==5 and p['features']['tuning_budget']==0 and p['universe']['size']==100
 assert p['state']=='PROPOSED_INACTIVE_AWAITING_REVIEW' and all(v is False for v in p['authority'].values())
 assert digest(B/'protocol_config.json')==seal['protocol_sha256']
