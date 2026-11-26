"""Bounded preservation, receipts and seals; --verify performs no writes."""
from common import *
import xml.etree.ElementTree as ET

PRIOR=['rama_rank_candidate9_acceptance','rama_rank_operational_readiness','rama_rank_guard_unblock','rama_rank_entrypoint_review',
 'rama_rank_inactive_authorization_review','rama_rank_human_decision_review','rama_x_scientific_permission_review',
 'rama_x_exploratory_b2_v1','rama_x_next_program','rama_x_universe_evidence_pilot','rama_x_20220103_bridge','rama_x_prospective_program','rama_x_accelerated_prospective']
REQUIRED=['SCIENTIFIC_POWER_DIAGNOSIS.md','REVISED_RESEARCH_OBJECTIVE.md','REVISED_PROSPECTIVE_PROTOCOL.md','protocol_config.json',
 'PROTOCOL_CHANGELOG.md','DYNAMIC_ADMISSIONS_AND_EXITS.md','ACTION_ENTITLEMENTS_AND_UNITS.md','SNAPSHOT_RETENTION_POLICY.md',
 'ECONOMIC_COST_AND_TURNOVER_MODEL.md','STATISTICAL_RUNWAY_AND_PRECISION.md','OFFICIAL_SOURCE_PERMISSION_MATRIX.md',
 'NSE_DATA_ACCESS_ENQUIRY.md','NSE_TECHNICAL_REQUIREMENTS.md','INACTIVE_COLLECTOR_VALIDATION.md','APPROVAL_DEPENDENCY_MATRIX.md',
 'FINAL_REVISED_RESEARCH_DECISION.md','PRESERVATION_RECEIPT.md']
def sealcheck(p,root=ROOT):
 d=read(p);bad=[name for name,h in d['sha256'].items() if not (root/name).is_file() or digest(root/name)!=h]
 if bad:raise ValueError('SEAL_MISMATCH:'+repr(bad))
 return dict(file=str(p.relative_to(root)),root=str(root),sha256=digest(p),checked=len(d['sha256']))
def preservation():
 base=read(OUT/'preservation_baseline.json');assert base==read(RANK/'preservation_baseline.json')
 bad=[name for name,h in base['sha256'].items() if not (ROOT/name).is_file() or digest(ROOT/name)!=h]
 assert not bad,bad
 state=load('_revision_readonly_preservation',ROOT/'research/ax2_official_recovery/integrate.py').preservation()
 assert {k:v for k,v in state.items() if k!='recorded_at'}=={k:v for k,v in base['state'].items() if k!='recorded_at'}
 allowed=[OUT,RANK,CODE.parent];unexpected=[]
 for name in ['outputs','research','research_data','paper_trading','tests']:
  for p in (ROOT/name).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts and not any(p.is_relative_to(folder) for folder in allowed) and str(p.relative_to(ROOT)) not in base['sha256']:unexpected.append(str(p.relative_to(ROOT)))
 assert not unexpected,unexpected
 seals=[sealcheck(ROOT/'outputs'/name/'v1/completion_receipt.json') for name in PRIOR]
 # Copied recovery report retains a seal rooted in its original isolated workspace.
 recovery=Path('/home/hxax/Downloads/rama-free-probe');rel='outputs/rama_x_ax2_official_recovery/v2/completion_receipt.json'
 assert digest(ROOT/rel)==digest(recovery/rel);seals.append(sealcheck(recovery/rel,root=recovery))
 assert not (ROOT/'outputs/rama_rank_external_inactive_registration/v1/registration_record.json').exists()
 from research.safety_control_capture import binding
 from research.prospective_b45.ledger import sha as ranksha
 p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,ranksha(p))
 cfg=read(OUT/'protocol_config.json');assert cfg['state']=='PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW' and all(v is False for v in cfg['authority'].values())
 return base,state,seals
def test_receipt(path,expected):
 s=ET.parse(path).getroot().find('testsuite');assert s is not None
 counts={k:int(s.get(k,'0')) for k in ['tests','failures','errors','skipped']}
 assert counts==dict(tests=expected,failures=0,errors=0,skipped=0),counts
 return dict(file=str(path.relative_to(ROOT)),sha256=digest(path),**counts)
def verify():
 base,state,seals=preservation()
 own=[sealcheck(folder/'completion_receipt.json') for folder in [RANK,OUT]]
 assert all((OUT/name).is_file() for name in REQUIRED)
 for folder in [RANK,OUT]:
  d=read(folder/'evidence_and_reuse_manifest.json')
  assert all(digest(ROOT/name)==h for group in ['sha256','new_source_document_extracts'] for name,h in d[group].items())
  assert d['new_proposed_protocol_hash']==sha(read(OUT/'protocol_config.json'))
 compile((RANK/'REGISTER_INACTIVE_PROPOSED.py.txt').read_text(),'PROPOSED_NOT_EXECUTED','exec')
 print(canonical(dict(status='PASS',protected=len(base['sha256']),runtime=state['runtime'],ledger=state['ledger'],prior_seals=len(seals),new_seals=own,
  rank='AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION',X='PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW',collection=False,scheduling=False,trading=False)))
def finish():
 base,state,seals=preservation()
 tests=dict(new=test_receipt(OUT/'tests_sealed.xml',28),preserved_guard=test_receipt(OUT/'preserved_guard.xml',4),
  total_unique_passed=32,total_failed=0,old_candidate_acceptance_not_relabelled=True,proposed_Rank_invocation='COMPILED_ONLY_NEVER_INVOKED',
  commands=[
   'PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_accelerated_revision/v1/test_revision.py --basetemp=outputs/rama_x_accelerated_revision/v1/scratch/tests_sealed --junitxml=outputs/rama_x_accelerated_revision/v1/tests_sealed.xml',
   "PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_unblock/v1/test_guard.py -k 'correct_synthetic_approvals_do_not_cross or control_and_approval_replacement or candidate9_exact_binding or changed_processing_source_pin' --basetemp=outputs/rama_x_accelerated_revision/v1/scratch/preserved_guard --junitxml=outputs/rama_x_accelerated_revision/v1/preserved_guard.xml"],
  earlier_development_XMLs_retained_not_pooled=['tests.xml','tests_second.xml','tests_final.xml','tests_complete.xml'],
  scientific_performance_trials=0,market_backtests=0,genuine_records=0)
 for folder in [RANK,OUT]:save(folder/'test_receipt.json',tests)
 report(OUT,'INACTIVE_COLLECTOR_VALIDATION.md','''# Focused validation:32 passed,0 failed

Twenty-eight new synthetic tests and four unchanged preserved Rank guard/binding regressions pass.Unique counts are not summed across repeated development runs.Earlier failed/development XMLs remain retained;the decisive suite and hashes are `tests_sealed.xml`, `preserved_guard.xml` and `test_receipt.json`.Old candidate9 independent15-case/82-regression acceptance remains unchanged and is not relabeled new acceptance.

Coverage includes effective future listings,late identity correction immutability,daily liquidity and suspension removals without replacements,post-cutoff correction refusal,amendment branches,explicit pre/post-split dividend basis,economic split/bonus ordering,entry ex-open evidence,ambiguous units,documented terminal zero versus unknown/bare offer,complex-action censoring,exact snapshot/source/review replay and forged-projection refusal,ingestion idempotency,pending-intent restart,missing QA permission,real capture/network/scheduler refusal,matured-only matched samples,pending then censored and first-terminal preservation,precision/interval-direction rules,missing scheduled-date denominators,effective-date/degenerate-variance gates,and exact retained historical/Rank bindings.

An end-to-end invented100-name example ingests preforecast source shards,retains full snapshots/reviews,commits a synthetic forecast,adds explicit endpoint versions,assesses mature outcomes and replays both snapshots/first terminal result after restart.All source and receipt events remain unqualified SYNTHETIC_QA.No fixture IC is exported as market performance.Some unit tests use a clearly labeled in-memory endpoint projection to isolate maturity arithmetic;the separate end-to-end case exercises actual retained-source plumbing without that projection.

The revision reuses the existing collector,raw/intent/event/commit manifest,amendment resolver,feature/scoring functions,matched IC and block bootstrap under a new private scratch-root binding.Focused wrappers add exact snapshot/review retention,source-prefix replay,explicit unit entitlements and staged precision decisions.No protected implementation is edited.No real UDiFF transport/normalizer,complete provider payoff dataset,production clock/source qualification,net PnL or genuine recording capability is claimed.Physical crash guarantees and hostile-administrator protection are outside these tests.

The Rank publishing proposal was statically parsed without executing its body.It remains a proposed later administrative invocation,not candidate9 processing acceptance or present authority.
''')
 receipt=dict(finished_at_utc=now(),protected_files=len(base['sha256']),matched=len(base['sha256']),mismatches=[],unexpected_protected_additions=[],
  state=state,prior_seals=seals,baseline_sha256=digest(OUT/'preservation_baseline.json'),tests_passed=32,tests_failed=0,
  new_registration=0,approval_grants=0,genuine_ledger_writes=0,genuine_predictions=0,genuine_outcomes=0,genuine_forward_collection=0,
  recorder='OFF_PAUSED',collector='SYNTHETIC_QA_ONLY_FORWARD_DISABLED',scheduled_jobs_created=0,model_fits=0,market_backtests=0,
  paid_purchases=0,external_messages=0,external_submissions=0,trading_or_broker_actions=0,market_payload_requests=0,
  new_policy_document_extracts=2,source_document_hashes_not_origin_authentication=True,
  changed_protected_implementations=0,accepted_candidate_constructors=0,new_code_scope='Isolated proposed revision,scratch tests,report/planning tools only',
  rank_invocation_executed=False,external_registration_target='ABSENT')
 for folder in [RANK,OUT]:
  save(folder/'preservation_receipt.json',receipt)
  report(folder,'PRESERVATION_RECEIPT.md',f'''# Preservation PASS

All {len(base['sha256']):,} protected baseline files match exactly.No unexpected files were added to protected trees outside this mission's two output namespaces and `research/rama_accelerated_revision/v1`.All14 prior completion seals verify,including both prior human reviews and the original isolated AX2 recovery seal.Inherited5,917-file preservation and130 runtime files remain exact.

Frozen Ridge SHA256 `{state['model_sha256']}`.Candidate9 source/data/library/parent/science bindings and scoped independent acceptance remain exact.Active registry,approvals,operational/account databases,old AX2 specification and datasets,V1 negative experiment,long-horizon and old accelerated protocols/reports are unchanged.Environment metadata also matches;secret contents were not read or hashed.

Genuine ledger remains47 events,head `{state['ledger']['head']}`,zero genuine predictions/outcomes,MODE OFF.Candidate9 stays OFF/paused with null design/passive/start/review approvals.The external registration destination remains absent.The new proposed design retains every authority flag false;source collection and scheduling are disabled.

32 unique focused tests pass:28 new synthetic cases and4 preserved guard/binding regressions.Proposed Rank publishing code was compiled only and never invoked.Earlier development receipts are retained rather than counted as additional tests.No registration,approval,source polling,genuine recording,model fit,market backtest,purchase,external enquiry/form,job,broker/account or trading action occurred.New web work was bounded official documentation/contact verification only,with2 retained tool-extract receipts;those hashes do not authenticate original response bytes or historical publication times.

Additive code implements only synthetic revision support and report/planning tools.The proposed design seal records reviewable content,not scientific approval,provider entitlement or alpha evidence.
''')
  report(folder,'VERIFICATION_COMMANDS.md','''# Read-only verification and retained tests

Run from `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated_revision/v1/finish.py --verify
```

This verifies the original preservation baseline,prior and new seals,exact source/config/evidence hashes,OFF/unapproved state and absent external registration target.It creates no files or collection jobs.

Exact executed focused test commands and XML hashes are in `test_receipt.json`;32 unique tests pass.Do not overwrite sealed receipts or rerun producer scripts into occupied versions.A future separately authorized scratch rerun must use a fresh directory and new XML filename beneath the new revision's scratch root.The proposed Rank publishing invocation is not a verification command and must not be executed without its separate explicit human authorization.
''')
  save(folder/'final_decision.json',dict(recorded_at_utc=now(),rank='AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION',
   X='PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW',revised_objective='C_STAGED_QUALITY_THEN_PRECISION_ESTIMATION',
   protocol_hash=sha(read(OUT/'protocol_config.json')),precision_halfwidth_target=.03,effective_date_proxy_min=40,
   source_access='BLOCKED_PENDING_PROVIDER_ENTITLEMENT_AND_COMPLETE_SCOPE',real_current_format_decoder='NOT_IMPLEMENTED',
   economic_break_even_IC=None,stage3_confirmation='UNSPECIFIED_REQUIRES_SEPARATE_DECISION',
   new_collection_authorized=False,registration_authorized=False,scientific_approved=False,new_alpha_evidence=False,tests_passed=32))
 assert all((OUT/name).is_file() for name in REQUIRED)
 cfg=read(OUT/'protocol_config.json')
 frozen_files=sorted(p for p in CODE.glob('*.py'))+[OUT/'protocol_config.json']
 for folder in [RANK,OUT]:
  save(folder/'proposed_design_bindings.json',dict(sealed_at_utc=now(),state='PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW',
   sha256={str(p.relative_to(ROOT)):digest(p) for p in frozen_files},protocol_canonical_hash=sha(cfg),
   scientific_approved=False,collection_authorized=False,review_content_seal_only=True))
  files=sorted(p for root in [folder,CODE] for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json')
  save(folder/'completion_receipt.json',dict(sealed_at_utc=now(),state='PROPOSED_INACTIVE_AWAITING_HUMAN_REVIEW',
   sha256={str(p.relative_to(ROOT)):digest(p) for p in files},scope='Bounded offline decision/design/synthetic work;systems inactive'))
 verify()
if __name__=='__main__':
 if sys.argv[1:]==['--verify']:verify()
 elif not sys.argv[1:]:finish()
 else:raise SystemExit('Use --verify (read-only) or no arguments (exclusive final authoring)')
