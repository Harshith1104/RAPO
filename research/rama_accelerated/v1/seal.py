"""Final focused receipts, frozen proposed identity and preservation."""
import xml.etree.ElementTree as ET
from common import *
def xml_receipt(p,n):
 s=ET.parse(p).find('testsuite');assert s is not None and int(s.get('tests'))==n and all(s.get(k)=='0' for k in ['errors','failures','skipped'])
 return dict(file=str(p.relative_to(ROOT)),sha256=digest(p),passed=n,failed=0,errors=0,skips=0,xfail=0)
def main():
 tests=dict(new=xml_receipt(B/'tests_complete.xml',43),preserved_guard=xml_receipt(A/'preserved_guard_regressions.xml',4),
  total_passed=47,total_failed=0,preserved_guard_deselected=14,old_independent_acceptance_not_relabelled=True,
  development_runs_not_pooled=[dict(file='tests_first.xml',passed=35),dict(file='tests_final.xml',passed=39)],
  commands=[
   'PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_accelerated/v1/test_accelerated.py --basetemp=outputs/rama_x_accelerated_prospective/v1/scratch/pytest_complete --junitxml=outputs/rama_x_accelerated_prospective/v1/tests_complete.xml',
   "PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_unblock/v1/test_guard.py -k 'correct_synthetic_approvals_do_not_cross or control_and_approval_replacement or candidate9_exact_binding or changed_processing_source_pin' --basetemp=outputs/rama_x_accelerated_prospective/v1/scratch/preserved_guard --junitxml=outputs/rama_rank_inactive_authorization_review/v1/preserved_guard_regressions.xml"],
  evidence_scope='Synthetic fixtures and exact retained binding/guard checks only; no completed prospective experiment or external independent acceptance')
 for outdir in [A,B]:save(outdir/'test_receipt.json',tests)
 report(B/'SYNTHETIC_VALIDATION_RESULTS.md','''# Focused validation: 47 passed, 0 failed

Forty-three new tests and four unchanged preserved guard regressions pass. Earlier development runs passed 35 and 39 tests; repeats are not summed. Exact commands, XML hashes, skips/errors and selected regression scope are in `test_receipt.json`. No unrelated full-system suite ran.

The new tests cover immutable Rank subject/seals, genuine-mode refusal, inherited denial and idempotent QA checkpoint restart; collector mode/path/clock restrictions, immutable raw hashes and SQL protection, concurrent retry, prepared-intent recovery, HTTP quarantine and amendment-branch rejection; exact source scope/cutoff review, future listings/series/status, duplicate identities/bars, stale/partial data, unit transitions and fixed 100-name breadth; no future liquidity or midmonth replacement; feature algebra and deterministic dependency binding; immutable forecast retries; no outcome access before maturity, late source denial, actual endpoint identity, dividend/split entitlements, documented versus unknown zero payoffs, pending/censor and first-terminal preservation; matched IC, negative/zero outcomes, sample gate refusal, gap-preserving block uncertainty and power/runway arithmetic.

`synthetic_integration_receipt.json` binds final model/code, 100 invented QA securities, a matched artificial outcome, immutable receipt hashes and cost-weight arithmetic. Its IC is a software fixture value, not market performance or alpha. The two synthetic receipt events stay synthetic; current ingest clocks and explicit test-clock injection are never represented as real future observations. No genuine class, model fit or market-data backtest is executed.

The collector itself is reused from sealed source bytes with only a new private scratch-root binding. Prior sources and old stores are untouched. Real transport, entitlement, complete-source qualification and genuine prediction recording remain absent. These engineering checks do not establish live clock guarantees, physical crash durability or missing data rights.
''')
 report(B/'COMMANDS.md','''# Safe reproduction commands

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/review_cli.py rank-preview
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/review_cli.py X-plan
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/verify.py
mkdir -p outputs/rama_x_accelerated_prospective/v1/scratch
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_accelerated/v1/test_accelerated.py --basetemp=outputs/rama_x_accelerated_prospective/v1/scratch/operator_review_new
```

Use a fresh scratch/basetemp directory and do not write a new XML over sealed receipts. Previews and verifier are non-executing/read-only. The tests write only new synthetic scratch. Producer scripts use exclusive creation and must not be rerun into occupied versions. There is no registration, approval, activation, genuine capture, scheduler or broker command. Planned human workflow is in the two approval matrices.

Only four design-source downloads occurred: two primary papers and two policy pages. All raw documents and retrieval receipts are retained. No market recovery or new challenger backtest ran. The long and short runway calculators use explicit assumptions; their outputs are not statistical promises or new empirical evidence.
''')
 # Complete proposed design/dependency seal. This is a content freeze only,
 # not approval, registration or authority to use a real-data namespace.
 codefiles=sorted(p for p in CODE.glob('*.py'))
 references=['outputs/rama_x_prospective_program/v1/prospective_momentum_protocol_PROPOSED.json',
  'outputs/rama_x_prospective_program/v1/forward_runway_assumptions.json',
  'outputs/rama_x_next_program/v1/proposed_protocol_config.json',
  'research/rama_readiness_program/v1/collector.py','research/rama_readiness_program/v1/validation.py',
  'research/rama_readiness_program/v1/common.py','research/rama_readiness_program/v1/rank_entrypoint.py']
 paths=codefiles+[B/'protocol_config.json']+[ROOT/r for r in references]
 save(B/'proposal_and_implementation_seal.json',dict(sealed_at_utc=now(),state='PROPOSED_INACTIVE_AWAITING_REVIEW',
  sha256={str(p.relative_to(ROOT)):digest(p) for p in paths},protocol_canonical_hash=sha(read(B/'protocol_config.json')),
  protocol_approved=False,registered=False,collection_enabled=False,scientific_performance_tested=False))
 baseline=read(B/'preservation_baseline.json');bad=[f for f,h in baseline['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
 assert not bad,bad
 state=module('accelerated_final_preservation',ROOT/'research/ax2_official_recovery/integrate.py').preservation()
 assert state['ledger']==baseline['state']['ledger']
 prior=[check_seal(ROOT/'outputs'/name/'v1/completion_receipt.json') for name in [
  'rama_rank_candidate9_acceptance','rama_rank_operational_readiness','rama_rank_guard_unblock','rama_rank_entrypoint_review',
  'rama_x_exploratory_b2_v1','rama_x_next_program','rama_x_universe_evidence_pilot','rama_x_20220103_bridge','rama_x_prospective_program']]
 preservation=dict(recorded_at_utc=now(),protected_files=len(baseline['sha256']),matched=len(baseline['sha256']),mismatches=[],
  baseline_sha256=digest(B/'preservation_baseline.json'),state=state,prior_seals=prior,
  candidate9_changed=False,frozen_science_changed=False,old_datasets_changed=False,registration_submissions=0,approvals=0,
  passive_authorizations=0,activations=0,genuine_source_observations=0,genuine_predictions=0,genuine_outcomes=0,
  model_fits=0,market_backtests=0,scheduled_jobs=0,trading=0,broker_calls=0,account_actions=0,paid_purchases=0,
  market_data_network_requests=0,design_document_requests=4,external_messages=0)
 for p in [A,B]:
  save(p/'preservation_receipt.json',preservation)
  report(p/'PRESERVATION_RECEIPT.md',f'''# Preservation PASS

All {len(baseline['sha256']):,} protected baseline files match exactly. All nine referenced prior completion seals verify. The inherited 5,917-file preservation set and 130 runtime files also match. Old AX2, negative volume V1, long-horizon protocol, inactive collector, candidate 9 and its independent acceptance remain unchanged.

The genuine ledger remains 47 events with head `{state['ledger']['head']}`, zero genuine predictions/outcomes and OFF mode. Frozen Ridge SHA256 remains `{state['model_sha256']}`. Active registry, approvals, operational/account databases and settings are unchanged. Environment metadata matches; secret contents were not read or hashed.

Work is additive in the two new output namespaces and `research/rama_accelerated/v1`, including synthetic scratch stores. No real-target write call, registration, approval, passive authority, activation, forward capture, model fit, market backtest, schedule, broker/trading/account action or paid purchase occurred. Four design documents were downloaded; no market-data request or recovery campaign occurred.

Forty-three new tests plus four preserved regressions pass. Detailed checks, exact source hashes and proposal/completion seals preserve the handoff. Proposed design freeze is not human approval or a completed alpha experiment.
''')
  save(p/'combined_readiness_decision.json',dict(recorded_at_utc=now(),rank='READY_FOR_INACTIVE_REVIEW',
   X='ACCELERATED_PROTOCOL_READY_FOR_HUMAN_REVIEW',protocol_state='PROPOSED_INACTIVE_AWAITING_REVIEW',
   operational_scientific_prospective_readiness=False,source_permissions='MISSING',review_approvals='MISSING',recorder='OFF',
   tests_passed=47,tests_failed=0,protected_matched=len(baseline['sha256']),new_alpha_evidence=False,
   long_runway_years=[7.208,8.292],primary_new_horizon=5,new_quality_days=[30,90],new_preliminary_months=[9,11],new_fixed_final_years=[2.296,2.548],
   small_effect_power_warning='0.005 increment not well-powered in the near term; fixed window may be inconclusive/blocked',
   next_rank_decision='Human review of exact external INACTIVE registration and separate frozen scientific design; no later authority implied',
   next_X_decision='Human review of separate fixed5-session study and permissioned source feasibility before any capture authorization'))
 for p in [A,B]:
  files=sorted(f for folder in [p,CODE] for f in folder.rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.name!='completion_receipt.json')
  save(p/'completion_receipt.json',dict(sealed_at_utc=now(),sha256={str(f.relative_to(ROOT)):digest(f) for f in files},state='PROPOSED_INACTIVE_AWAITING_REVIEW',
   scope='Bounded inactive authorization and accelerated research proposal; no live or scientific execution authority'))
 print(canonical(dict(rank='READY_FOR_INACTIVE_REVIEW',X='ACCELERATED_PROTOCOL_READY_FOR_HUMAN_REVIEW',tests=47,protected=len(baseline['sha256']),
  seals=[check_seal(p/'completion_receipt.json') for p in [A,B]])))
if __name__=='__main__':main()
