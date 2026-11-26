"""Review calculations, exact bindings and scratch authorization verification only."""
import copy
import csv
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from datetime import datetime,timezone
from pathlib import Path
from statistics import NormalDist

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
A=ROOT/'outputs/rama_rank_human_decision_review/v1'
B=ROOT/'outputs/rama_x_scientific_permission_review/v1'
CODE=Path(__file__).resolve().parent
def now():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(Path(p).read_bytes())
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,obj):
 with Path(p).open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def sealcheck(p,root=ROOT):
 d=read(p);bad=[f for f,h in d['sha256'].items() if not (root/f).is_file() or digest(root/f)!=h]
 assert not bad,(str(p),bad)
 return dict(file=str(p.relative_to(root)),source_root=str(root),sha256=digest(p),files_checked=len(d['sha256']),mismatches=[])

def main():
 checks=[]
 def check(name,condition):
  assert condition,name
  checks.append(dict(check=name,result='PASS'))
 from research.safety_control_capture import binding
 from research.prospective_b45.ledger import sha
 from research.rama_unblock.v1.guard_fixtures import run_case
 p=read(binding.OUT/'candidate_protocol_revision9.json');parent=read(binding.PARENT)
 binding.validate(p,sha(p));check('exact_candidate9_dependency_closure_validates',True)
 check('candidate9_parent_and_frozen_definitions_equal',p['supersedes_protocol_hash']==sha(parent) and all(p[k]==parent[k] for k in binding.SCIENCE) and p['recorder']==parent['recorder'])
 registered=read(ROOT/'outputs/b4_9_1/v1/proposed_protocol_revision4.json')
 check('registered_science_and_recorder_equal',all(p[k]==registered[k] for k in binding.SCIENCE) and p['recorder']==registered['recorder'])
 proposal=ROOT/'outputs/rama_rank_inactive_authorization_review/v1/proposed_inactive_registration_payload.json'
 # Load the old review-only function under its own common namespace.
 sys.path.insert(0,str(ROOT/'research/rama_readiness_program/v1'))
 entry=load('_human_review_entrypoint',ROOT/'research/rama_readiness_program/v1/rank_entrypoint.py')
 identity=entry.review(proposal);check('existing_inactive_proposal_read_only_validation',identity['package_identity']=='PASS' and not identity['registry_updated'])
 preview=read(ROOT/'outputs/rama_rank_inactive_authorization_review/v1/external_record_preview_NOT_SUBMITTED.json')
 check('external_preview_pins_match_accepted_subject',preview['immutable_subject_code_pins']==p['processing']['code_hashes'] and preview['immutable_subject_data_pins']==p['processing']['data_hashes'])
 check('preview_grants_no_authority',preview['do_not_apply'] and preview['registered_at'] is None and preview['registration_authority'] is None and all(preview[k] is False for k in ['registered','design_approved','passive_authorized','activated','write_permission']))
 check('active_registry_is_immutable_subject_pin','outputs/b4_9_1/v1/active_registry.json' in p['processing']['data_hashes'])
 acceptance=read(ROOT/preview['acceptance']['file'])
 check('acceptance_exact_subject_PASS',acceptance['verdict']=='PASS' and acceptance['protocol_hash']==sha(p) and acceptance['processing_hash']==sha(p['processing']))
 # No recorder/store constructor. Actual inherited approval parser is used.
 guard=[]
 for name,qa,edit,allowed in [
  ('inherited_genuine_flag_denies',False,None,False),('synthetic_base_proofs_pass',True,None,True),
  ('OFF_denies',False,lambda c,p,d,a:c.update(mode='OFF'),False),
  ('wrong_processing_denies',False,lambda c,p,d,a:a.update(processing_hash='d'*64),False),
  ('expired_denies',False,lambda c,p,d,a:a.update(expires_at='2040-01-01T10:00:00+05:30'),False)]:
  row=run_case(A/'scratch'/name,qa=qa,edit=edit);check(name,row['allowed']==allowed and not row['ledger_created']);guard.append(dict(case=name,**row))
 check('exact_intentional_genuine_barrier',guard[0]['reason']=='UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN')
 target=ROOT/'outputs/rama_rank_external_inactive_registration/v1/registration_record.json'
 check('proposed_external_registration_target_absent',not target.exists())
 save(A/'candidate_binding_review.json',dict(reviewed_at_utc=now(),protocol_hash=sha(p),processing_hash=sha(p['processing']),
  protocol_file_sha256=digest(binding.OUT/'candidate_protocol_revision9.json'),parent_protocol_hash=sha(parent),
  parent_processing_hash=sha(parent['processing']),code_pins=p['processing']['code_hashes'],data_pins=p['processing']['data_hashes'],
  code_pin_count=len(p['processing']['code_hashes']),data_pin_count=len(p['processing']['data_hashes']),
  parent_code_pin_count=len(parent['processing']['code_hashes']),read_only_proposal_result=identity,guard_probes=guard,
  registration_performed=False,accepted_code_changed=False))
 save(A/'proposed_action_scope_NOT_AUTHORIZED.json',dict(schema='HUMAN_DECISION_SCOPE_ONLY_V1',do_not_execute=True,
  proposed_future_action='EXCLUSIVE_CREATE_ONE_EXTERNAL_INACTIVE_ADMINISTRATIVE_REGISTRATION_RECORD',
  proposed_future_target=str(target.relative_to(ROOT)),target_must_not_exist=True,
  immutable_preview=dict(file=str((ROOT/'outputs/rama_rank_inactive_authorization_review/v1/external_record_preview_NOT_SUBMITTED.json').relative_to(ROOT)),sha256=digest(ROOT/'outputs/rama_rank_inactive_authorization_review/v1/external_record_preview_NOT_SUBMITTED.json')),
  subject_protocol_hash=sha(p),subject_processing_hash=sha(p['processing']),
  future_required_metadata=['explicit human instruction reference','designated registration authority','actual execution timestamp'],
  current_authorization=None,current_registration_performed=False,
  required_resulting_operational_flags=dict(design_approved=False,passive_authorized=False,activated=False,write_permission=False,recorder='OFF_PAUSED'),
  prohibited_mutations=['accepted candidate bytes','active_registry.json','recorder configs','scientific definitions','genuine ledger','runtime','collector/scheduler'],
  rollback='Append a dated withdrawal/superseding INACTIVE record; preserve originals; keep runtime OFF.'))
 # Independent normal approximation, not reuse of the prior runway calculator.
 norm=NormalDist();z=norm.inv_cdf(.975);za=norm.inv_cdf(.8);rows=[]
 for case,sigma,D,missing in [('optimistic',.06,6,.05),('base',.10,10,.10),('conservative',.15,20,.20)]:
  usable=504*(1-missing);neff=usable/D;se=sigma/math.sqrt(neff)
  for delta in [.005,.01,.02]:
   req=math.ceil((z+za)**2*sigma*sigma*D/delta**2/(1-missing))
   rows.append(dict(case=case,scheduled=504,assumed_paired_daily_IC_sd=sigma,assumed_design_effect=D,assumed_missing_fraction=missing,
    expected_usable=usable,expected_effective_dates=neff,assumed_true_delta=delta,SE=se,CI95_halfwidth=z*se,MDE80=(z+za)*se,
    nominal_two_sided_power=norm.cdf(-z-delta/se)+1-norm.cdf(z-delta/se),
    positive_CI_only_power=1-norm.cdf(z-delta/se),required_scheduled_dates_80pct=req,
    expected_coverage_gate_pass=(usable>=450 and missing<=.1)))
 old=list(csv.DictReader((ROOT/'outputs/rama_x_accelerated_prospective/v1/runway_scenarios.csv').open()))
 check('independent_power_MDE_reconstructs_prior_scenarios',all(abs(r['MDE80']-float(o['normal_approx_MDE80']))<1e-10 for r,o in zip(rows,old)))
 check('005_power_below_12pct_all_scenarios',all(r['nominal_two_sided_power']<.12 for r in rows if r['assumed_true_delta']==.005))
 check('conservative_coverage_fails',all(not r['expected_coverage_gate_pass'] for r in rows if r['case']=='conservative'))
 timeline=dict(assumed_sessions_per_year=250,first_forecast_position=62,monthly_alignment_max=21,
  preliminary_session_positions=[62+125+9,62+21+125+9],preliminary_years=[196/250,217/250],
  formal_session_positions=[62+503+9,62+21+503+9,62+63+503+9],formal_years=[574/250,595/250,637/250],
  quality_calendar_days=[30,90],quality_overlaps_price_warmup=True,permission_delay_not_included=True,
  zero_failure_20_independent_cycles_one_sided95_lower_reliability=.05**(1/20),
  original_long_runway_years=[528/250+2+3+24/250,549/250+1+2+3+24/250])
 saved=read(ROOT/'outputs/rama_x_prospective_program/v1/forward_runway_assumptions.json')
 check('long_runway_independently_matches_saved',timeline['original_long_runway_years']==[saved['completion_year_offset_min'],saved['completion_year_offset_max']])
 save(B/'independent_power_and_timeline.json',dict(calculated_at_utc=now(),method='Normal approximation, two-sided alpha .05, 80% power; assumptions not estimates; full compound gate power no larger',scenarios=rows,timeline=timeline))
 with (B/'independent_power_scenarios.csv').open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 proc=subprocess.run([sys.executable,'-B',str(CODE/'contracts.py')],cwd=ROOT,text=True,capture_output=True,check=True)
 witness=json.loads(proc.stdout);check('daily_liquidity_contract_witness',witness['daily_liquidity']['next_admitted']==99)
 check('same_date_action_basis_contract_witness',witness['action_order']['arbitrary_event_ID_order_changes_QA_return'])
 save(B/'synthetic_contract_review.json',witness)
 receipt=dict(recorded_at_utc=now(),command='PYTHONPATH=. .venv/bin/python -B research/rama_human_review/v1/review_checks.py',
  checks=checks,passed=len(checks),failed=0,scope='Read-only exact bindings, five synthetic in-memory guard cases, independent arithmetic and two fictional pure-function contract witnesses; no performance backtest',
  accepted_recorder_constructors=0,genuine_records=0,market_backtests=0,market_data_requests=0,implementation_repairs=0)
 for folder in [A,B]:save(folder/'focused_review_checks.json',receipt)
 print(json.dumps(dict(passed=len(checks),failed=0,guards=len(guard),contract_witnesses=2,power_005=[{k:r[k] for k in ['case','nominal_two_sided_power','MDE80','required_scheduled_dates_80pct']} for r in rows if r['assumed_true_delta']==.005])))
if __name__=='__main__':main()
