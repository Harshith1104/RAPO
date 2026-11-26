"""Preserve and seal the review. --verify is entirely read-only."""
from review_checks import *
from reports import report

PRIOR=['rama_rank_candidate9_acceptance','rama_rank_operational_readiness','rama_rank_guard_unblock',
 'rama_rank_entrypoint_review','rama_rank_inactive_authorization_review','rama_x_exploratory_b2_v1',
 'rama_x_next_program','rama_x_universe_evidence_pilot','rama_x_20220103_bridge','rama_x_prospective_program',
 'rama_x_accelerated_prospective']

def state_check():
 base=read(A/'preservation_baseline.json')
 assert base==read(B/'preservation_baseline.json')
 bad=[f for f,h in base['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
 assert not bad,bad
 current=load('_human_review_readonly_preservation',ROOT/'research/ax2_official_recovery/integrate.py').preservation()
 # All semantic fields except the measurement timestamp must match.
 assert {k:v for k,v in current.items() if k!='recorded_at'}=={k:v for k,v in base['state'].items() if k!='recorded_at'}
 assert current['ledger']['events']==47 and current['ledger']['predictions']==current['ledger']['outcomes']==0
 assert current['ledger']['mode']['mode']=='OFF'
 cfg=read(ROOT/'outputs/rama_x_accelerated_prospective/v1/protocol_config.json')
 assert cfg['state']=='PROPOSED_INACTIVE_AWAITING_REVIEW' and all(v is False for v in cfg['authority'].values())
 # Detect additions as well as mutations in the protected directory inventory.
 allowed=[A,B,CODE.parent]
 unexpected=[]
 for name in ['outputs','paper_trading','research','research_data','tests']:
  for p in (ROOT/name).rglob('*'):
   if not p.is_file() or '__pycache__' in p.parts:continue
   if any(p.is_relative_to(d) for d in allowed):continue
   if str(p.relative_to(ROOT)) not in base['sha256']:unexpected.append(str(p.relative_to(ROOT)))
 assert not unexpected,unexpected
 seals=[sealcheck(ROOT/'outputs'/name/'v1/completion_receipt.json') for name in PRIOR]
 # Recovery originated in a separate workspace. Its relative data paths must
 # resolve there, not against the copied reports in this repository.
 isolated=Path('/home/hxax/Downloads/rama-free-probe')
 rel='outputs/rama_x_ax2_official_recovery/v2/completion_receipt.json'
 assert digest(ROOT/rel)==digest(isolated/rel)
 seals.append(sealcheck(isolated/rel,root=isolated))
 assert not (ROOT/'outputs/rama_rank_external_inactive_registration/v1/registration_record.json').exists()
 return base,current,seals

def verify():
 base,current,prior=state_check()
 own=[sealcheck(p/'completion_receipt.json') for p in [A,B]]
 for folder in [A,B]:
  manifest=read(folder/'evidence_manifest.json')
  for group in ['primary_evidence_sha256','new_web_extracts_sha256']:
   assert all(digest(ROOT/p)==h for p,h in manifest[group].items())
 print(json.dumps(dict(status='PASS',protected_files=len(base['sha256']),runtime=current['runtime'],ledger=current['ledger'],
  inherited_protected=current['protected'],prior_seals=len(prior),new_seals=own,collector='OFF',scheduling='NOT_AUTHORIZED',
  external_registration_target_absent=True)))

def finish():
 base,current,prior=state_check()
 results=read(A/'focused_review_checks.json');assert results['passed']==21 and results['failed']==0
 # Reconcile retained negative evidence explicitly without new evaluation.
 earlier=read(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/results.json')['primary']
 save(B/'prior_evidence_reconciliation.json',dict(source='outputs/rama_x_exploratory_b2_v1/v1/results.json',source_sha256=digest(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/results.json'),
  B2_IC=earlier['B2_IC'],V1_IC=earlier['V1_IC'],paired_delta_IC=earlier['paired_delta_IC'],uncertainty=earlier['uncertainty'],
  source_result_reused_not_recomputed=True,strict_AX2_still_blocked=True,historical_universe_pilot_qualified_dates=0,historical_universe_pilot_dates=14))
 report(B,'PRIOR_EVIDENCE_RECONCILIATION.md',f'''# Prior evidence retained, no new performance test

The sealed exploratory V1 result is B2 mean IC {earlier['B2_IC']:.12f}, V1 {earlier['V1_IC']:.12f}, paired increment {earlier['paired_delta_IC']:.12f};95% CI [{earlier['uncertainty']['CI95'][0]:.12f},{earlier['uncertainty']['CI95'][1]:.12f}], p={earlier['uncertainty']['p_two_sided']:.9f},723 scored dates. It supports no incremental V1 claim under the survivor-panel, assumed-lag/current-version and partial-action limitations. It is neither strict AX2 qualification nor evidence against all volume ideas. No model or sensitivity was rerun in this review.

The exact recovery decision remains SOURCE_CONTENT_RECOVERED_HISTORICAL_EXPERIMENT_BLOCKED:128 original-source gap positions recovered,18 prior provider positions,0 historically qualified rows, no adequate contemporaneous availability/version bound and unresolved identity/unit/action/completion gates. The14-date historical-universe pilot qualified0 dates; the2022-01-03 bridge also failed complete master/status/change/exit scope despite positive content. These outcomes are retained, not repaired or replaced by prospective plans.

The new reversal concept differs in feature/horizon/model and does not rehabilitate V1 or manufacture new historical observations. References and exact hashes are in `evidence_manifest.json`; `prior_evidence_reconciliation.json` copies the identified prior metrics without re-evaluation.
''')
 preserve=dict(review_finished_at_utc=now(),protected_files=len(base['sha256']),matched=len(base['sha256']),mismatches=[],
  unexpected_protected_additions=[],baseline_file_sha256=digest(A/'preservation_baseline.json'),state=current,prior_seals=prior,
  frozen_Ridge_changed=False,candidate9_changed=False,scientific_definitions_changed=False,registry_or_approval_changed=False,
  accepted_recorder_constructors=0,genuine_ledger_writes=0,genuine_forward_collection=0,genuine_predictions=0,genuine_outcomes=0,
  recorder='OFF_PAUSED',AX_collector='FORWARD_DISABLED',AX_scheduling='NOT_AUTHORIZED',
  model_fits=0,market_backtests=0,market_payload_requests=0,external_submissions=0,external_messages=0,paid_purchases=0,
  inactive_registrations=0,scientific_approvals=0,data_permissions_granted=0,scheduled_jobs_created=0,trading_or_broker_actions=0,
  source_document_local_attempts=len(read(B/'source_document_receipts.json')['documents']),
  retained_web_document_extract_files=len(list((B/'sources').glob('web_verification_*.json'))),
  web_extract_hashes_are_not_origin_byte_authentication=True,focused_review_assertions_passed=21,
  new_authoring_scope=['research/rama_human_review/v1','outputs/rama_rank_human_decision_review/v1','outputs/rama_x_scientific_permission_review/v1'])
 for folder in [A,B]:
  save(folder/'preservation_receipt.json',preserve)
  report(folder,'PRESERVATION_RECEIPT.md',f'''# Preservation PASS

All7,840 protected baseline files match byte-for-byte, with no unexpected files added to protected directories outside the new review namespaces. Inherited5,917-file preservation and130 runtime files match; all12 referenced prior completion seals verify. Candidate9 code, parent/scientific definitions, independent acceptance, current registry, approvals, datasets, prior specifications/reports and frozen Ridge remain exact.

Genuine ledger:47 events, head `{current['ledger']['head']}`, zero genuine predictions and outcomes, MODE OFF. Candidate9 remains OFF/paused with null design/passive/start/review approvals. Frozen Ridge SHA256: `{current['model_sha256']}`. RAMA-X proposal remains PROPOSED_INACTIVE_AWAITING_REVIEW with every authority flag false; collector forward mode remains disabled, scheduling unapproved. The proposed external registration destination is absent.

Twenty-one focused review assertions pass, including five fictional guard probes and two pure-function contract witnesses; no recorder/store constructor, genuine write, market performance backtest or model fit ran. Old acceptance/regression tests remain retained evidence, not additional new test counts. Synthetic guard proof files exist only under the new Rank review's scratch directory, and no scratch ledger was created.

New source work is bounded policy/catalogue/specification review.17 local documentation retrieval attempts failed without bypass/retry;4 retained web-verification extract files preserve primary documentation tool responses and actual capture dates. Their SHA256s identify retained extracts, not original source-response bytes or historical publication times. No market file/API payload, genuine forward observation, external enquiry/form, purchase, registration, approval, activation, scheduling, account/broker/trading action or implementation repair occurred.

Exact baseline, source/configuration/evidence hashes, focused-check receipts, decisions and completion seals accompany this report. Prior environment metadata and account databases also match; secret contents were not read or hashed. This is a review completion seal, not scientific approval or evidence of alpha.
''')
  report(folder,'VERIFICATION_COMMANDS.md','''# Focused review verification

Working directory: `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`.

Executed review calculation/guard/probe command:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_human_review/v1/review_checks.py
```

Result:21 assertions PASS,0 failures; exact checks and scope in `focused_review_checks.json`. This producer creates new receipts exclusively and must not be rerun into occupied versions. The report/source-document producers are also exclusive-create authoring tools, not operational commands or current collection jobs. No old full-system or performance suite was rerun.

Safe final read-only verification:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_human_review/v1/finish.py --verify
```

This checks the7,840-file original baseline, inherited state,12 old completion seals, both new completion seals, evidence/source hashes, absent external-registration target and unapproved/off authorities. It creates no files, registrations, approvals, collectors or schedules. Evidence scopes and numerical power assumptions remain visible; passing review verification does not close the scientific or source-permission gates.
''')
 for folder in [A,B]:
  files=sorted(p for root in [folder,CODE] for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json')
  save(folder/'completion_receipt.json',dict(sealed_at_utc=now(),state='HUMAN_DECISION_REVIEW_COMPLETE_SYSTEMS_INACTIVE',
   scope='Review-only decision preparation; no registration,approval,collection,implementation repair or experiment',
   sha256={str(p.relative_to(ROOT)):digest(p) for p in files}))
 verify()
if __name__=='__main__':
 if sys.argv[1:]==['--verify']:verify()
 elif not sys.argv[1:]:finish()
 else:raise SystemExit('Only no arguments (exclusive authoring) or --verify (read-only) supported')
