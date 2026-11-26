"""Prepare inactive immutable proposals. No registration or activation."""
import copy
from urllib.request import Request,urlopen
from common import *


def main():
    draft=read(ROOT/'outputs/rama_rank_candidate9_acceptance/v1/proposed_registration_record_DRAFT.json')
    draft.update(schema='RAMA_INACTIVE_PROCESSING_REGISTRATION_REVIEW_PROPOSAL_V1',
        subject='Register accepted candidate9 processing identity as inactive only; not a genuine write deployment',
        submission_performed=False,proposed_registered_record_status='INACTIVE',
        review_entrypoint='research/rama_readiness_program/v1/rank_entrypoint.py review',
        review_harness_is_accepted_processing=False,
        processing_code_pins=read(ROOT/draft['proposed_protocol']['file'])['processing']['code_hashes'],
        processing_data_pins=read(ROOT/draft['proposed_protocol']['file'])['processing']['data_hashes'],
        entrypoint_activation_limitation='Accepted adapter deliberately rejects non-QA. Registration cannot turn it on. A future authorized registered entrypoint that changes closure needs its own identity and independent acceptance.',
        expected_unchanged_genuine_ledger_head=read(A/'preservation_baseline.json')['state']['ledger']['head'],
        evidence_references=[dict(file=p,sha256=digest(ROOT/p)) for p in [
            'outputs/rama_rank_candidate9_acceptance/v1/completion_receipt.json',
            'outputs/rama_rank_guard_unblock/v1/GENUINE_WRITE_DECISION.md',
            'outputs/rama_rank_operational_readiness/v1/OPERATOR_READINESS_DECISION.md']])
    save(A/'proposed_registration_payload_DRAFT.json',draft)
    old=read(ROOT/'outputs/rama_x_next_program/v1/proposed_protocol_config.json')
    protocol=dict(schema='RAMA_X_FORWARD_MOMENTUM_PREREGISTRATION_PROPOSAL_V1',status='INACTIVE_UNREGISTERED_UNAPPROVED',
        created_at_utc=now(),capture_start_authorized_at=None,capture_start_D0=None,
        hypothesis=old['hypothesis'],hypothesis_count=1,prior_data_exposed=True,
        predecessor_config=dict(file='outputs/rama_x_next_program/v1/proposed_protocol_config.json',sha256=digest(ROOT/'outputs/rama_x_next_program/v1/proposed_protocol_config.json')),
        scientific_history=dict(volume_V1='Retired; negative/null comparison retained',historical_dynamic100='0/14 dates; single2022 bridgeFAIL; no qualification substituted',
            archived_frozen_Ridge='Unchanged and not the newly fitted matched M0'),
        universe=copy.deepcopy(old['universe']),
        decisions=dict(score_frequency='Every actual canonical session after runway; monthly universe refresh on first actual session',
            cutoff='09:00 Asia/Kolkata',information_end='d-2',master='Complete ordinary fully paid EQ scope with status/identity as known strictly before cutoff',
            daily_exits='Known effective suspension/removal applies daily; no midmonth replacement; never use later survival'),
        provenance=dict(effective_time_separate=True,available_time='max(receiver first-seen time, durable validated manifest commit time)',
            no_client_observation_timestamp=True,raw_bytes_and_sha256=True,append_only_versions=True,
            exact_source_scope_review_required=True,no_embedded_date_as_availability=True,no_historical_vintage_backfill=True,
            access_permission='Unresolved; needs documented permitted route/use, retention and automation scope before any real source capture'),
        identity=dict(stable_security_id='Evidence-backed issuer/security lineage; not symbol or ISIN alone',
            dated_fields=['symbol','ISIN','series','instrument_type','status','listing_date','valid_from','valid_to','availability','source_version'],
            actions='Retain initial and amended ratio/cash/effective/announcement versions; never concatenate incompatible share units',
            missing='Unknown identity/action/no-action scope denies; absence of a notice is not complete action scope'),
        primary_pair=copy.deepcopy(old['primary_pair']),
        runway=dict(required_captured_price_levels=253,required_compatible_return_intervals=252,
            momentum_intervals=231,skip_latest_intervals=21,minimum_listing_sessions=252,
            bootstrap_training='At least250 distinct daily feature decision dates with fully matured20-session labels known before fold training cutoff',
            legacy_history='Exposed history may inform frozen definitions/synthetic tests, but supplies neither forward-observation status nor primary training/test rows'),
        chronological_evaluation=dict(anchor='Y is the earliest calendar year such that all runway and >=250 matured training-date gates pass strictly before January1(Y-2)',
            validation_year='Y-2',calibration_year='Y-1',evaluation_years=['Y','Y+1','Y+2'],
            annual_folds=[dict(evaluation_year=f'Y+{i}',training_and_label_versions_before=f'January1(Y+{i}-2)',validation=f'Y+{i}-2',calibration=f'Y+{i}-1') for i in range(3)],
            tuning='None; fixed alpha100 and definitions. Validation/calibration are diagnostics only. No live performance view or parameter selection during capture/evaluation',
            model_snapshot='Same cohort/labels/fit-time versions and training-only preprocessing for both arms; bind model hashes before score cutoff',
            embargo='Every training label endpoint and its usable version precedes fit cutoff; disallow overlapping future label intervals across split boundaries'),
        outcomes=copy.deepcopy(old['outcomes']),sample_gates=copy.deepcopy(old['sample_gates']),
        gate_timing=dict(before_capture='Permission and separately approved capture scope/configuration',
            before_each_fit='Qualified past training history,>=250 matured training dates,source/identity/action scopes and fit-time version availability',
            before_each_prediction='Qualified current cohort,monthly100 selection,clock/data/model/version binding and recording authority',
            final_analysis_requires_future_evaluation_coverage=True,future_test_outcomes_required_before_first_fit=False,
            final_analysis='After all three fixed evaluation years and maturity grace, enforce500/126/26 dates,80 matched names,95% coverage and<=5% unscorable dates; no result-based extension'),
        maturity=dict(endpoint='Official CLOSE on d+19; wait for actual captured qualified endpoint/cash/share entitlement evidence',
            proposed_grace_sessions=5,grace_status='New explicit operational choice in this prospective proposal, not a claim about the frozen historical protocol',
            censor='After fifth actual session following endpoint and its close, unresolved inputs/terminal entitlements become immutable primary CENSORED_UNKNOWN; count against95% coverage',
            revisions='Append later corrections and sensitivity projections; never rewrite original prediction, frozen primary maturity or censor record',
            no_fallback=['zero_payoff','forced_last_price','future_survivor_removal']),
        inference=copy.deepcopy(old['inference']),costs_and_exposures=copy.deepcopy(old['costs_and_exposures']),
        data_classes=[dict(id='RETROSPECTIVE_EXPOSED',use='Conceptual feature design and tests; never primary prospective evidence'),
            dict(id='FORWARD_SOURCE_OBSERVATION',use='New actual receiver-captured facts; data permission/capture approval required; not a prediction'),
            dict(id='PROSPECTIVE_RESEARCH_PREDICTION_AND_MATURED_OUTCOME',use='Separately preregistered hash-bound model score before open and linked later outcome; recording approval required; no RAMA-Rank ledger connection')],
        stop_rules=['Missing permission or complete source/identity/action/exit scope: do not collect/fit/score as qualified',
            'Fewer than100 selected names or other frozen coverage/sample gates: record exact blocker; do not relax thresholds',
            'No performance-based source exclusion, model/feature/window/alpha search or stop-date choice',
            'Primary evaluation is three fixed eligible calendar years; do not silently extend after results to achieve significance',
            'Null/negative momentum result retires this candidate; no automatic feature or architecture campaign',
            'Any amendment needs a new preregistration/version before applicable data/performance access, with full selection-history disclosure'],
        authority=dict(protocol_registered=False,scientific_approved=False,data_access_approved=False,forward_capture_authorized=False,
            research_prediction_recording_authorized=False,scheduling_authorized=False,Rank_activation_authorized=False),
        execution_this_mission=dict(network_market_requests=0,forward_observations=0,model_fits=0,predictions=0,outcomes=0,scheduled_jobs=0))
    protocol['universe']['historical_membership']='Complete dated captured pool from D0 onward; retain later disappearances; never substitute present survivors'
    protocol['inference']['nonoverlap']='Prescheduled every20 actual evaluation sessions, offset0 from first session of Y; retain NaN gaps'
    protocol['primary_pair']['annual_refit']=True
    save(B/'prospective_momentum_protocol_PROPOSED.json',protocol)
    save(B/'collector_OFF.json',dict(schema='RAMA_INACTIVE_COLLECTOR_CONFIG_V1',mode='OFF',forward_enabled=False,
        allowed_capture_classes=['SYNTHETIC_QA','RETROSPECTIVE_EXPOSED'],destination_scope=str(B/'scratch'),
        network_transport_implemented=False,prediction_recording_implemented=False,scheduler_implemented=False,
        max_fixture_raw_bytes_per_file=2000000,max_fixture_archive_bytes=64000000,max_recovery_intents_per_call=64,
        proposed_future_limits=dict(requests_per_session=100,aggregate_bytes_per_session=32000000,aggregate_program_bytes=2000000000,
            retries_on429=0,purchases_INR=0,policy='Unapproved planning caps, not entitlement; deny or seek separately reviewed permission change before reaching any bound'),
        approvals=dict(data_permission=None,capture=None,predictions=None,scheduling=None)))
    # Current policy documents only. No market-data or historical recovery call.
    receipts=[]
    for name,url in [('nse_terms.html','https://www.nseindia.com/static/nse-terms-of-use'),('nse_disclaimer.html','https://www.nseindia.com/static/nse-disclaimer')]:
        r=dict(url=url,attempted_at_utc=now(),purpose='Current data-access requirements review; no market acquisition')
        try:
            with urlopen(Request(url,headers={'User-Agent':'RAMA-Research-Policy-Review/1.0'}),timeout=20) as response:
                body=response.read(2000001)
                if len(body)>2000000:raise ValueError('POLICY_FILE_CAP')
                path=B/'permissions'/name
                with output(path).open('xb') as f:f.write(body)
                r.update(http_status=response.status,file=str(path.relative_to(ROOT)),sha256=digest(path),bytes=len(body),retrieved_at_utc=now(),final_url=response.url)
        except Exception as ex:r.update(error=type(ex).__name__+':'+str(ex))
        receipts.append(r)
    save(B/'policy_source_receipts.json',receipts)
    print(json.dumps(dict(proposals_prepared=True,registered=False,collector='OFF',policy_documents=[r.get('http_status') for r in receipts],market_requests=0)))


if __name__=='__main__':main()
