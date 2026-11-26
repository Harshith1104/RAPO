"""Exclusive-create proposed configuration and offline subject review."""
from common import *
def main():
 old=read(ROOT/'outputs/rama_x_accelerated_prospective/v1/protocol_config.json')
 cfg=json.loads(canonical(old))
 cfg.update(schema='RAMA_X_STAGED_REVERSAL_ESTIMATION_REVISION1',state='PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW',
  design_id='AX_STAGED_REVERSAL5_ESTIMATION_100_R1',created_at_utc=now(),
  supersedes_for_future_consideration=dict(file='outputs/rama_x_accelerated_prospective/v1/protocol_config.json',sha256=digest(ROOT/'outputs/rama_x_accelerated_prospective/v1/protocol_config.json'),canonical_hash=sha(old)),
  hypothesis='Estimate mean paired date-level rank IC increment of fixed5-session reversal blend over older20-session momentum; no powered .005 efficacy promise.',
  objective='C_STAGED_QUALITY_THEN_PRECISION_ESTIMATION_THEN_SEPARATE_CONFIRMATION_IF_JUSTIFIED')
 cfg['universe']['daily_status']='Every decision re-screen current effective master/status,listing support,60 compatible bars,units/actions and unchanged liquidity threshold;intersect immutable monthly100;no replacement or midmonth additions;re-entry only for original monthly members when all timely gates recover.'
 cfg['milestones']['quality']='Separate future source-quality authorization;30-90 calendar days,>=20 scheduled cycles,>=99% objects,>=95% complete cycles,zero unresolved critical defects;budget/time stop90days if not qualified;not reliability proof or efficacy.'
 cfg['milestones']['preliminary'].update(use='One descriptive estimate/coverage/dependence report at126 scheduled matured dates;no stop,tuning,coefficient change or sample-size adaptation based on results')
 cfg['milestones']['final'].update(min_usable_dates=454,min_effective_dates=40,CI95_maximum_halfwidth=.03,stopping='Exactly504 scheduled decision slots plus label/grace;no post-result extension;misses remain denominators')
 cfg['inference'].update(primary='Mean date-level paired SpearmanIC(R1,5-session wealth)-SpearmanIC(R0,same observed wealth),conditional on supported preforecast admissions and observable labels;not full-cohort estimand under informative censoring',
  minimum_practical_delta=None,reference_delta_not_economic_break_even=.005,
  primary_interval='Union of fixed circular gap-preserving block-bootstrap95% intervals at20 and60 scheduled sessions,2000 replicates each,seeds49/50;report each and union;conservative dependence sensitivity,not guaranteed nonstationary coverage',
  effective_dates='HAC Bartlett lags20 and60 on scheduled grid with pairwise finite covariance;D=max(5,LRV20/variance,LRV60/variance);n_eff=usable/D,minimum40;diagnostic proxy not independence proof',
  positive='All mandatory gates,union95% lower>0 and maximum halfwidth<=.03:POSITIVE_PREDICTIVE_ESTIMATE_ONLY',
  negative='All mandatory gates,union95% upper<0 and maximum halfwidth<=.03:NEGATIVE_PREDICTIVE_ESTIMATE_ONLY',
  inconclusive='Valid sample but interval includes0 or precision target missed;negative point estimate alone is not evidence against value',
  blocked='Missing rights/authorization,source identity/units/snapshot,maturity,coverage,breadth,454dates,halves,stride5 or effective-date gate;no completed genuine inference in QA',
  multiple_testing='One primary horizon,feature blend,universe and estimand;one descriptive126-date interim;20/60 interval union prespecified robustness not signal search;no confirmatory rejection claim',
  confirmation='No stage3 confirmatory study is specified or authorized;economic target,variance/dependence justification,new preregistration and untouched future sample must precede it')
 cfg['actions']=dict(schema='EXPLICIT_UNIT_ENTITLEMENT_R1',structural_order='Provider-supported economic_order per security/effective date;never event_id lexical',
  dividends='cash_per_share times holdings in explicit entitlement_unit,with entitlement evidence;pre/post transformation basis never inferred',
  entry='Official ex-open units;exclude entry-day events only with explicit EXCLUDED_OFFICIAL_EX_OPEN evidence and matching post-action unit',
  complex='Rights/merger/conversion unknown unless complete terminal cash_per_original_share entitlement valuation is supplied;otherwise pending then censored',
  terminal_scope='TOTAL_WINDOW_WEALTH_PER_ENTRY_SHARE includes terminal proceeds and all distributions within the label;bare offer/close-out/settlement cash alone is insufficient',
  volume='Actual traded shares in declared source unit;no pre/post-unit concatenation;structural transitions in60-session feature window excluded conservatively')
 cfg['snapshots']=dict(retain=['exact raw source bytes','amendment lineage and source IDs','full scope-review body and clock evidence','full canonical snapshot bytes','forecast and first-terminal assessment','receipt manifest'],
  source_terms_required=True,missing_retention_rights='BLOCKED',primary_corrections='Precutoff latest unique amendment only;no forecast backfill;first terminal assessment frozen,later version sensitivity')
 cfg['costs'].update(economic_break_even_IC=None,economic_threshold_status='UNRESOLVED_NO_NET_ALPHA_CLAIM',
  benchmark='Matched baseline sleeve plus same-universe equalweight reference;unhedged predictive diagnostic only',
  accounting='5 distinct20% sleeves;each entry/exit and cashflow;consolidate holdings,fees/spread/slippage/impact without netting away forced exits;10/25/50bps illustrative only',
  capital_sensitivity_INR=[100000,1000000,10000000],fully_replaced_daily_total_capital_turnover=.4,
  actual_cost_sources_required=['dated fee/tax schedule','spread/auction evidence','order-size/impact support','settlement and exit costs'])
 cfg['authority']={k:False for k in cfg['authority']}
 cfg['implementation_scope']='SYNTHETIC_QA_ONLY;reuse sealed inactive collector,snapshot resolver,feature/scoring/matched-IC/bootstrap functions privately;focused wrappers for retained snapshots,entitlements,precision;no network or genuine mode'
 cfg['essential_pending']=['Provider entitlement/zero-cost complete scope/current UDiFF normalization','Human acceptance of .03 interval objective and budget','Human scientific approval and new version freeze','Separate source-quality capture,forecast recording andscheduler authorities','Real economic break-even and dated cost evidence for any net interpretation']
 save(OUT/'protocol_config.json',cfg)
 from research.safety_control_capture import binding
 from research.prospective_b45.ledger import sha as ranksha
 p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,ranksha(p))
 external=ROOT/'outputs/rama_rank_external_inactive_registration/v1/registration_record.json'
 assert not external.exists()
 preview=ROOT/'outputs/rama_rank_inactive_authorization_review/v1/external_record_preview_NOT_SUBMITTED.json'
 subject=read(preview)
 save(RANK/'registration_record_PROPOSED.json',dict(schema='EXTERNAL_INACTIVE_CANDIDATE9_ADMINISTRATIVE_RECORD_PROPOSAL_R1',
  do_not_execute=True,status='PROPOSED_INACTIVE',registration_performed=False,registration_authorized=False,
  target=str(external.relative_to(ROOT)),subject_protocol=subject['subject_protocol'],processing_hash=subject['processing_hash'],
  adapter_entrypoint=subject['adapter_entrypoint'],model_reference=subject['model_reference'],
  immutable_subject_code_pins=subject['immutable_subject_code_pins'],immutable_subject_data_pins=subject['immutable_subject_data_pins'],
  acceptance=subject['acceptance'],OFF_configuration=subject['OFF_configuration'],
  prior_preview=dict(file=str(preview.relative_to(ROOT)),sha256=digest(preview)),
  expected_active_registry_sha256=subject['expected_active_registry_sha256'],
  future_event_values=dict(status='INACTIVE',administrative_registration_recorded=True,runtime_registration_changed=False),
  registration_authority=None,operator_instruction_ref=None,registered_at=None,
  scientific_approved=False,passive_authorized=False,genuine_recording_authorized=False,activated=False,scheduling_authorized=False,trading_authorized=False,
  rollback='Append linked withdrawal/supersession;never delete or overwrite registration/ledger history'))
 save(RANK/'subject_validation.json',dict(validated_at_utc=now(),protocol_hash=ranksha(p),processing_hash=ranksha(p['processing']),
  protocol_file_sha256=digest(binding.OUT/'candidate_protocol_revision9.json'),parent_protocol_hash=p['supersedes_protocol_hash'],
  parent_processing_hash=p['processing']['parent_processing_hash'],code_pin_count=len(p['processing']['code_hashes']),data_pin_count=len(p['processing']['data_hashes']),
  current_external_target='ABSENT',candidate_changed=False,registration_executed=False,independent_acceptance_scope='Exact candidate9 inactive processing only;proposed publishing invocation is separately reviewed administrative tooling,not genuine entrypoint acceptance'))
 print(canonical(dict(design_id=cfg['design_id'],protocol_hash=sha(cfg),rank='AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION')))
if __name__=='__main__':main()
