"""Exclusive B491 audit publication; no provider, account or ledger writes."""
import json
import re
from pathlib import Path

from research.nse_data_recovery.controls import digest,json_new,write_new
from research.dividend_b47.checkpoint import compare,metadata
from research.prospective_b45.ledger import Ledger,clock,sha
from research.prospective_b45.operator import DB
from research.protocol_b49.registry import read,SPEC
from .evidence import ROOT,OUT,B49,B48,URL
from .registry import current_protocol,default_paths,validate
from .adapter import MonthlyRecorder
from .evaluation import evaluate
from .calendar import TABLE,ready_after


def publish():
    before=read(OUT/'before.json');p=current_protocol();validate(p,sha(p))
    config,calpath=default_paths();cal=read(calpath)
    adapter=MonthlyRecorder(config);events=Ledger.readonly(DB).events()
    state=adapter.status();evaluation=evaluate(events,p,sha(p),now=clock(),namespace='REAL_OBSERVATION')
    assert state['mode']=='OFF' and state['genuine_predictions']==state['genuine_outcomes']==0
    assert events[-1]['record_hash']==before['ledger_head'] and len(events)==before['ledger_events']
    activity=read(OUT/'concurrent_operator_activity.json')
    preservation=dict(recorded_at=clock().isoformat(),protected=compare(before['files']),
        initial_runtime=compare(before['runtime']),
        post_user_activity_runtime=compare(activity['post_confirmation_observational_runtime']),
        concurrent_activity_receipt='concurrent_operator_activity.json',
        prior_seals=dict(B49=compare(read(B49/'completion_receipt.json')['sha256']),
                        B48_V3=compare(read(B48/'completion_receipt.json')['sha256'])),
        env_metadata_unchanged=metadata()==before['env_metadata'],env_contents_not_read_or_hashed=True,
        genuine_ledger=dict(before_head=before['ledger_head'],after_head=events[-1]['record_hash'],
                            before_events=before['ledger_events'],after_events=len(events),unchanged=True),
        model_file_sha256=digest(p['model']['file']),model_artifact_hash=p['model']['artifact_hash'],
        original_account_not_restored=True,old_seals_not_rebased=True)
    assert not preservation['protected']['mismatches'] and preservation['env_metadata_unchanged']
    assert not any(v['mismatches'] for v in preservation['prior_seals'].values())
    assert preservation['initial_runtime']['mismatches']==['paper_trading/runtime/b0.sqlite3']
    assert not preservation['post_user_activity_runtime']['mismatches']
    json_new(OUT/'preservation_receipt.json',preservation)
    json_new(OUT/'recorder_OFF_receipt.json',dict(recorded_at=clock().isoformat(),status=state,evaluation=evaluation,
        protocol_hash=sha(p),processing_hash=sha(p['processing']),config_file=config,config_sha256=digest(config),
        genuine_ledger=preservation['genuine_ledger'],design_approved=False,activation_approved=False,
        automatic_job_installed=False,no_trading=True))

    def pytest_result(name):
        text=(OUT/name).read_text()
        endings=[x for x in text.splitlines() if re.search(r'\b\d+ passed\b',x) and re.search(r'\bin [\d.]+s',x)]
        if not endings:raise ValueError('TEST_LOG_NOT_COMPLETE:'+name)
        line=endings[-1]
        count=lambda word:int(re.search(r'(\d+) '+word,line).group(1)) if re.search(r'(\d+) '+word,line) else 0
        return dict(log=name,passed=count('passed'),failed=count('failed'),summary=line,
            failures=[x[len('FAILED '):] for x in text.splitlines() if x.startswith('FAILED ')])
    regression=dict(schema_version='B491_REGRESSION_V1',recorded_at=clock().isoformat(),
        python=pytest_result('python_full_final.log'),first_full=pytest_result('python_full.log'),
        targeted_final=pytest_result('python_targeted_verified.log'),
        targeted_attempt=pytest_result('python_targeted_final.log'),
        repaired_adversaries=pytest_result('repaired_adversaries.log'),
        pre_repair_demonstration=dict(log='freshness_adversaries_before.log',failed=3,expected=True),
        frontend=dict(passed=87,failed=0,tests_log='frontend_tests.log',build_log='frontend_build.log',
            typescript='PASSED',production_build='PASSED_WITH_EXISTING_FRAMER_MOTION_WARNINGS'),
        cpp=dict(passed=5,failed=0,log='cpp_release.log'),
        browser=dict(platform_ui_changed=False,new_platform_acceptance_claimed=False,
                     official_source_authentication='ACTUAL_HEADLESS_FIREFOX_EXACT_BYTE_DOWNLOAD'),
        failure_classification=dict(known_pre_B0_gitignore=1,user_confirmed_runtime_hash_assertions=4,
            old_tests_unmodified=True,new_preservation_assertion_not_weakened=True,
            fixture_timestamp_failure='A fixture used November30 review at November8 clock;corrected fixture to actually available October30 review;NOT_MATURE assertion retained'))
    expected={
        'tests/test_paper_trading.py::test_every_pre_b0_file_preserved',
        'tests/test_manual_evidence_b48.py::test_real_intake_no_silent_inference_or_protected_rewrite',
        'tests/test_monthly_b491.py::test_real_source_dry_run_and_global_preservation',
        'tests/test_protocol_b49.py::test_preservation_and_genuine_recorder_off',
        'tests/test_provenance_closure_b48_v3.py::test_no_source_review_or_preview_mutated_prior_seals_or_accounts'}
    # Preserve exact pytest names in the receipt; no filtering/reclassification
    # can turn a failed regression into a passing suite.
    failures=regression['python']['failures']
    functional_failed=[f for f in failures if not any(k.split('::')[-1] in f for k in expected)]
    regression['unexpected_functional_failures']=functional_failed
    assert not functional_failed, functional_failed
    json_new(OUT/'regression_receipt.json',regression)

    initial=read(OUT/'circular_initial_receipt.json');auth=read(OUT/'independent_browser_verification.json')
    assert auth['exact_byte_match'] and digest(ROOT/initial['original_filename'])==auth['sha256']
    circular=initial|dict(schema_version='B491_NSE_CIRCULAR_VERIFIED_V1',verification_time=clock().isoformat(),
        supersedes='circular_initial_receipt.json',independent_byte_authentication=True,
        independent_browser_receipt='independent_browser_verification.json',
        independent_retrieval_at=auth['started_at'],independent_verified_at=auth['verified_at'],
        timing_table=[dict(mechanism=n,start_IST=a,end_IST=b) for n,a,b in TABLE],
        remarks=['Preopen/CAS limit-only phases randomly close in last2minutes;market orders cannot be modified/cancelled in limit-only phase',
                 'IPO/relisted special preopen random closure in last10minutes;illiquid call auction random closure in last1minute',
                 'Trades create settlement obligations;settlement date is not a replacement trading-session date'],
        amendment_review=dict(reviewed_at=auth['verified_at'],bounded_search_found_superseding_notice=False,
            absence_of_search_result_is_not_proof=True,future_recheck_required=True))
    json_new(OUT/'nse_circular_evidence_receipt.json',circular)
    sessions=[r['date'] for r in cal['sessions']];start=sessions.index('2026-11-02');horizon=sessions[start:start+20]
    calendar_rules=dict(calendar_file=calpath,calendar_sha256=digest(calpath),
        first_monthly_session='2026-11-02',anchor_session='2026-10-30',
        outcome_sessions=horizon,outcome_endpoint=horizon[-1],missing_evidence_deadline='2026-12-07',
        minimum_final_source_time_IST='16:45',calendar_review_after_cutoff_required=True,
        endpoint_calendar_review_required=True,catch_up=False,
        unknown_closing_class='Maximum documented mechanisms plus supported final source,never assume non-CAS',
        November8_included=True,November10_excluded=True,settlement_not_session=True,
        future_data_status='PENDING_FUTURE_DECISION_DATE',calendar_after2026='REQUIRES_NEW_REVIEWED_VERSION')
    json_new(OUT/'calendar_and_label_rules.json',calendar_rules)
    json_new(OUT/'special_session_test_cases.json',dict(tests='tests/test_monthly_b491.py',
        classes=['CAS','NON_CAS','SPECIAL_PREOPEN','UNKNOWN'],reject_1530=True,
        reject_missing_source_finality=True,require_stable_post_mechanism_pair=True,
        require_actual_Nov8_bar=True,twentieth_session='2026-11-30',no_official_future_prices_present=True))
    old=read(B49/'registered_protocol_v2.json')
    compatible={k:p[k]==old[k] for k in ['population','robustness_cohort','model','eligibility','schedule','ranking','analysis','top10']}
    assert all(compatible.values())
    json_new(OUT/'frozen_protocol_compatibility.json',dict(parent_revision2_hash=sha(old),
        parent_revision3_hash=sha(read(OUT/'proposed_protocol_revision3.json')),revision=4,protocol_hash=sha(p),
        unchanged_scientific_sections=compatible,processing_version=p['processing']['version'],
        processing_hash=sha(p['processing']),no_refit=True,no_genuine_observations=True,
        amendment_scope='Mechanism-complete calendar and genuine orchestration;fresh review/source-byte/under-lock checks;no hypothesis or Top10 change',
        revision3_hash_bound_code_no_longer_active=True,old_revision3_bytes_preserved=True))
    sources=['research/rama_rank/protocol.json','research/rama_rank/risk.py','B4_3_PAPER_REPLICATION.md',
        'outputs/b4_3/v2/theoretical_weights.csv','outputs/b4_3/v1/source_review/code_baseline.py.txt',
        'outputs/b4_9/v1/registered_protocol_v2.json']
    json_new(OUT/'top10_source_comparison.json',dict(sources={s:digest(ROOT/s) for s in sources},
        author_baseline='Arithmetic mean of top10 forward outcomes;fully invested analytical benchmark',
        frozen_NSE_B43='Ten positive weights0.09,total equity0.90,cash0.10;all stored B_ridge decision groups checked',
        B49='Ten weights0.09,cash0.10',resolution='B49 matches frozen NSEadaptation,not author fully invested benchmark',
        accidental_new_cash_rule=False,weighting_amendment_required=False,
        primary_rank_IC_affected=False,changing_to100percent_equity_would_change_secondary_scale=True))
    for name,component in [('recorder_adapter_manifest.json','MONTHLY_RECORDER'),('evaluation_adapter_manifest.json','FUTURE_OUTCOME_EVALUATOR')]:
        json_new(OUT/name,dict(component=component,processing=p['processing'],protocol_hash=sha(p),
            default_config=config,namespace='REAL_OBSERVATION',default='OFF',genuine_writes_this_phase=0,
            entrypoint='research.monthly_b491.operator',automatic_job=False,
            inputs='Hash-pinned B491_SOURCE_SNAPSHOT_V1,scoped evidence and reviewed calendar;no network fetch',
            code_and_model_checked=True,independent_local_operator_review_required=True))
    json_new(OUT/'synthetic_isolation_receipt.json',dict(namespace='SYNTHETIC_QA',genuine_writes=0,
        source='synthetic_recorder_receipts_v4.json',evaluation='synthetic_evaluation_receipt_v4.json',
        ledger_files=[str(f.relative_to(ROOT)) for f in OUT.glob('synthetic*_v4/operator/*.sqlite3')],
        genuine_destination_refused_in_QA=True,clock_injection_refused_in_genuine_mode=True,
        synthetic_values_not_NSE_evidence=True))
    approval_common=dict(approved=False,namespace='REAL_OBSERVATION',protocol_hash=sha(p),
        model_hash=p['model']['artifact_hash'],processing_hash=sha(p['processing']),
        ledger=p['recorder']['genuine_destination'],approved_at=None,operator_instruction_ref=None)
    json_new(OUT/'UNAPPROVED_design_template.json',approval_common|dict(kind='B491_DESIGN_APPROVAL'))
    json_new(OUT/'UNAPPROVED_activation_template.json',approval_common|dict(kind='B491_PASSIVE_ACTIVATION',
        mode='PASSIVE_ONLY',trading=False,first_signal=None,expires_at=None,
        latest_fresh_source_check='PENDING_FUTURE_DECISION_DATE'))
    engineering='COMPLETE' if not functional_failed and regression['targeted_final']['failed']==1 else 'ENGINEERING_BLOCKED'
    readiness=dict(engineering=engineering,protocol='READY_FOR_DESIGN_APPROVAL',
        operation='RECORDER_OFF_AWAITING_SEPARATE_APPROVAL',future_evidence='PENDING_FUTURE_DECISION_DATE',
        protocol_revision=4,protocol_hash=sha(p),processing_hash=sha(p['processing']),
        engineering_scope='Required functional adapters and safety tests;NOT an all-green regression or deploy/activation approval',
        regression_exceptions=failures,concurrent_user_activity_acknowledged=True,
        genuine_predictions=0,genuine_outcomes=0,ledger_unchanged=True,
        next_operator_decision='Review revision4 research DESIGN only;no passive activation requested',
        remaining=['Separate design approval','Later separate passive-only activation approval',
            'Actual decision-date calendar/notice,identity/action/basis and stable provider review',
            'November2 requires real October26-30 data,not old October23 snapshot',
            'Future calendar/version reviews beyond2026;no self-updating assumptions',
            'Regression not all green:known.gitignore plus4 user-activity runtime assertions'])
    json_new(OUT/'readiness_status.json',readiness)

    def report(name,title,body):write_new(OUT/name,('# '+title+'\n\n'+body.strip()+'\n').encode())
    table='\n'.join('| '+n+' | '+a+' | '+b+' |' for n,a,b in TABLE)
    report('B4_9_1_NSE_CIRCULAR_VERIFICATION.md','B4.9.1 — NSE circular verification',f'''
The root original `{initial['original_filename']}` is authentic against a separately downloaded official copy, not merely its filename/text. Original full path: `{initial['original_path']}`. It was neither renamed nor moved.

- SHA-256: `{auth['sha256']}`; size {initial['size_bytes']} bytes.
- NSE/CMTR/76941, circular149/2026, National Stock Exchange of India Limited, Capital Market Segment; issued19October2026; actual special session8November2026 (Sunday).
- PDF1.7,two pages,unencrypted,no JavaScript; pdfinfo/text parsing passed. Both rendered pages were visually inspected. Embedded creation15:14:09IST19October is NOT download evidence. Filesystem birth/mtime24October18:11:03IST and ctime18:11:05IST are filesystem observations, not independent original-download proof.
- One normal HTTP attempt timed out; one ordinary headless Firefox download succeeded. Independent request began `{auth['started_at']}`, verified `{auth['verified_at']}`; identical SHA-256. No user profile,credential or access-control bypass. Original download time remains unknown. Initial failed-attempt receipt remains preserved; final receipt explicitly supersedes it.

[Official circular]({URL}); [NSE closing-auction specifications](https://www.nseindia.com/static/products-services/closing-auction-session). Bounded official-source review found no superseding notice; that is not proof none exists. Recheck at actual decision and endpoint. Older generic holiday-page “hours later” text is superseded for this documented session; the old B49 blocked report is not edited.

All times below are IST, as extracted from the circular (randomized endpoints are latest scheduled ends).

| Mechanism | Start | End |
| --- | --- | --- |
{table}

In limit-only phases, market orders cannot be modified/cancelled. Preopen and CAS random closure is in the last two minutes; IPO/relisted special preopen in the last ten minutes; illiquid call auction in the last minute. Trades produce settlement obligations; do not relabel trade sessions with settlement dates. CAS uses exchange equilibrium-price formation, not a locally invented15:30last trade. The official CAS explainer describes reference VWAP and equilibrium selection; the circular governs this special-day schedule. No candle was manufactured.

The presently knowable November8 timing blocker is resolved. Real final source prices and current security-specific applicability remain future checks. Receipts: `nse_circular_evidence_receipt.json`, `independent_browser_verification.json`, `local_circular_text.txt`, rendered pages and preserved independent PDF.
''')
    report('B4_9_1_EXCHANGE_CALENDAR_AND_LABEL_AUDIT.md','B4.9.1 — Exchange calendar and label audit',f'''
The first session is the first **calendar exchange session** of the month, not the first subsequently eligible day. November2 is the planned decision; October30close is its reference anchor. A missed/invalid first decision is ABSTAIN, with no catch-up or backfill. Commitment must occur after completed input review and strictly before session open09:15IST. Prior-close anchoring is not a claim that tomorrow's prediction existed at yesterday's close.

The exact20forward slots (anchor excluded; decision session is slot1) are:

`{', '.join(horizon)}`

The endpoint is November30. November8 is included; November10 and24 are holidays, not missing sessions. Five-session post-endpoint evidence deadline is December7. Missing provider November8 remains pending until deadline then censored, never removed to shift the horizon. January15 special closure is excluded; February1 exceptional session is included. Calendar tests independently exercise these cases and off-by-one behavior.

For CAS stocks continuous trading ends15:15, auction confirmation ends15:35 and post-close ends16:00. Non-CAS continuous close15:30 is separate. Special-preopen stocks retain their documented delayed start. UNKNOWN is never silently non-CAS. Operational completion conservatively waits through16:15trade modification for all classes, then30minutes. **16:45 is only an earliest source-observation floor, not proof the source is final.** Both identical normalized source observations must be post-floor, at least2seconds apart, consumed later, and supported by a hash-bound scoped final-daily-close review. CAS membership must be checked at the actual date; no made-up dated40-stock mapping.

Decision calendar review must postdate cutoff completion; endpoint review must postdate endpoint completion, both before consumption. Future notices that alter the sealed session set/mechanisms cause rejection and need a reviewed version, not quiet runtime edits. `end` in this operational calendar means the conservative completion barrier; `normal_close` separately preserves15:30. This policy does not claim trading runs continuously to16:15.

`exchange_calendar_revision4.json` and `calendar_and_label_rules.json` preserve all rules and source references. Only2026 is currently reviewed;2027+ needs a new reviewed calendar/processing revision before use. Settlement dates never substitute for session dates. Late provider retrieval cannot backfill a missed monthly prediction. October26–30 and November outcomes are future on this audit date: **PENDING_FUTURE_DECISION_DATE**, not fabricated now.
''')
    report('B4_9_1_TOP10_PORTFOLIO_RULE_AUDIT.md','B4.9.1 — Frozen Top-10 source audit','''
There are two distinct benchmarks; conflating them caused the apparent discrepancy.

| Source | Actual rule |
| --- | --- |
| Archived author baseline `outputs/b4_3/v1/source_review/code_baseline.py.txt` | Top10 forward outcomes averaged: fully invested analytical Top10 benchmark |
| Frozen NSE adaptation `research/rama_rank/protocol.json` | Explicit exposure0.90,cash0.10,max stock0.10 |
| Actual NSE calculation `research/rama_rank/risk.py` | B_ridge capped proportional allocation with equity budget0.90 and cap0.10; identical top-score inputs imply0.09each |
| Stored `outputs/b4_3/v2/theoretical_weights.csv` | Every B_ridge decision group checked:0.09positive weights,equity0.90,cash0.10 |
| `B4_3_PAPER_REPLICATION.md` | Explicit NSE adaptation:0.09per top stock,0.10cash |
| B49 revision2 | Same0.09each+0.10cash |

Thus the frozen NSE benchmark was **not fully invested**, although the archived author baseline was. The cash convention is explicit research methodology, not an accidental new inheritance from virtual-account accounting. No evidence that either old study had received an external human approval is manufactured: “frozen” does not mean “operator approved.” B49 faithfully retained the actual NSE adaptation. No weighting correction or cash optimization is warranted.

Switching to0.10each would alter secondary analytical-return scale/exposure and must be a distinct prospective variant, not a retroactive rewrite. It does not change the primary matched rank-IC experiment. Keep descending-score selection, alphabetical tie break,0.09each+0.10cash. New protocol revisions concern calendar/integration/safety only, not portfolio economics. No new outcome-based portfolio comparison was run. Hash-pinned evidence: `top10_source_comparison.json`; regression checks the stored weight groups.
''')
    report('B4_9_1_MONTHLY_RECORDER_ADAPTER.md','B4.9.1 — Monthly recorder adapter',f'''
Implemented additive package `research/monthly_b491/`; sealed B43–B49 source,FastAPI,React,C++ and matching behavior are unchanged. The genuine-capable path exists but has executed **zero genuine writes**. Default configuration is `recorder_OFF_revision4.json` (OFF,paused,no approval references).

Path: reviewed exchange calendar → exact monthly window → hash-bound offline source/evidence intake → all40diagnostic rows → dynamically qualified names,minimum15 → unchanged B49 `make_candidate`,original frozen feature/Ridge/momentum arithmetic → deterministic ranks/percentiles → whole-cross-section B491_PREDICTION transaction. No separate fitted/scoring model was introduced.

Protocol revision4 canonical hash: `{sha(p)}`. Processing `{p['processing']['version']}`, hash `{sha(p['processing'])}`. Model artifact `{p['model']['artifact_hash']}`; original file `{preservation['model_file_sha256']}`. Revision2 and initial revision3 proposal/receipts remain immutable. Revision3 was unapproved; its bound initial implementation was superseded after failing adversaries, not silently rebound to patched code. `active_registry.json` points only to an **unapproved proposal**, never activation.

Input contract: `B491_SOURCE_SNAPSHOT_V1` with namespace,cutoff,40series and hash-pinned scoped review. Every series has two receipt references; optional old history-pair plus fresh current-pair. Receipt metadata binds instrument key,HTTP200,actual retrieved_at,allowlisted HTTPS daily endpoint URL,payload path/hash and namespace. Review `B491_SCOPED_REVIEW_V1` binds actual source files and40identity/action/basis/finality diagnostic rows with intervals. Missing or unsupported names stay explicitly excluded; no fabricated bars. REAL never accepts SYNTHETIC_QA namespace. Source URL text alone is not authenticity proof: an operator must substantively review provenance against actual acquisition evidence; local filesystem hashes cannot stop a privileged operator fabricating a receipt. No credentials/network fetching are in this adapter.

Prediction preserves model/processing/protocol hashes,cutoff,source retrieval/review/generation/append-request/event timestamps,anchors,190lookback slots/126minimum valid history,eligible/excluded names,features,scores,ranks,source/raw-bar hashes and20future sessions. Event created_at is obtained after acquiring SQLite BEGIN IMMEDIATE and immediately before INSERT; it is the actual transaction event timestamp, **not a claim of independently timestamped durable fsync completion**. Append-request time is distinct. Under-lock guard rechecks source hashes,config,two approvals and market-open deadline. Atomic unique event key prevents partial or duplicate cross-sections. Crash-before/during rolls back; after-commit-before-ack retries recover the same event. Identical already-committed recovery after open is read-only, not backfill. Different input bundle for the same decision is rejected.

No daemon,cron,broker connection,account coupling,web API or automatic startup task added. Existing provider acquisition must supply newly reviewed files at a later authorized run. `operator.py` is an explicit one-shot interface. Future schema-compatible ingestion and approval preparation are manual/operator responsibilities, not an unadvertised auto-collector.

```sh
.venv/bin/python -m research.monthly_b491.operator status
.venv/bin/python -m research.monthly_b491.operator evaluate
.venv/bin/python -m research.monthly_b491.operator preflight --calendar /absolute/reviewed_calendar.json --bundle /absolute/reviewed_snapshot.json --signal 2026-11-02
```

`record` and `mature-due` exist for a later separately authorized passive configuration; default OFF rejects writes. No command here grants approval. Reproduction tests: `.venv/bin/python -m pytest -q tests/test_monthly_b491.py`. Exclusive registry/QA publishers must not overwrite existing output paths.
''')
    report('B4_9_1_EVALUATION_AND_MATURITY_ADAPTER.md','B4.9.1 — Future-label maturation and evaluation','''
Explicit `mature-due` examines committed B491 predictions, waits for exact20-session endpoint completion and fresh endpoint-calendar/source review, then uses unchanged B49 `mature`. Each observation binds prediction hash,model/processing/protocol,exact endpoint,assessment time,source versions and per-stock return/pending/censored flags. This is not a continuously running scheduler.

All20exchange slots must exist; no replacement of a missing/suspended/special-session bar with the next valid observation. Corporate-action masks/integrity/identity/basis/interval gates apply. Late or unavailable evidence remains pending then censored after the fixed deadline. Revised consumed input invalidates the whole cross-section because market/rank features are shared; later corrected labels retain append-only lineage. A previously censored label cannot be silently rescued into primary performance. New source changes require a new review/assessment; evaluator also rehashes committed input/outcome files and makes metrics null if bytes are missing/changed. It suppresses secondary metrics too rather than retaining an invalid favorable result.

Read-only evaluator joins prediction and outcome identities,requires matched eligible names and both comparator scores,same endpoint,at least15valid names,and finite ICs. It provides per-date Ridge/momentum Spearman IC and difference,per-stock flags,distinct dates,timestamps,versions,secondary fixed16when estimable and secondary non-executable Top10/target-turnover diagnostics. No account or fill/P&L mapping exists.

States are NO_GENUINE_PREDICTIONS,PREDICTIONS_PENDING_MATURITY,INSUFFICIENT_MATURED_OBSERVATIONS,EVALUATION_AVAILABLE. No genuine sample means null IC,not0. Existing genuine ledger currently yields NO_GENUINE_PREDICTIONS.

Primary terminal analysis remains exactly126matched monthly dates,maximum180scheduled month slots. Missing months remain gaps. Fixed two-calendar-month HAC,three-month block bootstrap,1000replications,seed49; no tuning,optional stopping or automatic model promotion. Overlapping20-session labels are not treated independent. Non-overlap sensitivity is separate. A126month pure synthetic event-structure test validates deterministic terminal wiring,not statistical evidence; real operation beyond2026 needs further calendar registration. Primary stopping checks prevent recording beyond the registered terminal sample/cap.

Saved real October23inputs were reconstructed twice to the exact B48preview33scores,feature order,input matrix,momentum,ranks andTop10. New receipt `historical_real_input_dry_run_v4.json` is HISTORICAL_REAL_INPUT_DRY_RUN and excluded from every genuine sample. Synthetic33/31/36commit and14ABSTAIN are isolated; synthetic labels do not imply observed November prices,accuracy or profitability. See machine adapter manifest,synthetic evaluation receipt and real dry-run receipts.
''')
    py=regression['python'];target=regression['targeted_final'];adv=regression['repaired_adversaries']
    failurelist='\n'.join('- `'+f+'`' for f in py['failures'])
    report('B4_9_1_FAILURE_AND_ABSTENTION_TESTS.md','B4.9.1 — Failure, abstention and regression tests',f'''
Executed final targeted suite: **{target['passed']}passed,{target['failed']}failed**. All functional cases pass; the unchanged global-preservation assertion fails on the user-modified account hash. Repaired focused cases: **{adv['passed']}passed,{adv['failed']}failed**. Final complete Python: **{py['passed']}passed,{py['failed']}failed**. **This is not an all-green suite.** Closed raw logs and exact pytest failures are in `regression_receipt.json`.

{failurelist}

One failure is the existing pre-B0`.gitignore`archival mismatch; secret-ignore rules were retained. Four assertions detect the changed runtime account DB. User explicitly confirmed running the app during verification; the synthetic-quote timestamp aligns with that activity. No quote was deleted,no account restored,no old seal/runtime baseline/test changed to make these pass. All1801protected research files and prior B48/B49seals still match. Post-confirmation observational checkpoint matches126/126runtime files; this DOES NOT repair or supersede the initial125/126result.

Earlier results are preserved:42/42and51/51initial targets; first full1006passed/5failed; three newly written adversaries intentionally failed against the initial adapter (stale decision review,stale endpoint review,changed evaluated source). Revision4 repairs those. An intermediate targeted run54passed/2failed included a test-fixture mistake: future November30review at a November8clock rejected with CALENDAR_REVIEW_NOT_AVAILABLE before NOT_MATURE. Fixture review moved to already-available October30; exact premature-outcome rejection assertion retained. Not a weakened freshness gate. Two additional cases verify post-wait market-open/approval revocation. No old tests weakened/deleted.

Mandatory coverage includes circular integrity/table,CAS/non-CAS/unknown completion,holidays/Janclosure/Febspecial/NovSunday,first-month/no-catch-up/anchor/off-by-one,31/33/36/40dynamic and14abstain,ISIN/action/source/current-bar/feature/mixed-cutoff/delayed-revision failures,wrong hashes,different approvals/defaultOFF/genericON rejection,expiry/pause/revocation,partial/corrected/censored outcomes,matched comparator omission,null-not-zero IC,crash-before/during/after SQLite append,duplicate/concurrent/restart recovery,and unchanged genuine ledger. Fixture clocks/invented prices are confined to SYNTHETIC_QA,never provider evidence.

Frontend87passed/0failed;TypeScript and production build passed with existing Framer Motion warnings. C++Release5/5passed. No UI/API changed; no new app-browser acceptance claimed. Actual normal headless Firefox was used only for official PDF byte authentication; that is not browser trading validation. Existing full-suite numerical/HMM fixtures execute as regression tests,not new research fits or experiments. No HMM/MVO refits,backtests,P&L or new live provider requests.

```sh
.venv/bin/python -m pytest -q tests/test_monthly_b491.py
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
(cd paper_trading/frontend && npm test && npm run build -- --config vite.b48.config.ts)
```

Do not interpret synthetic fixture significance or historical replay as genuine prospective evidence.
''')
    report('B4_9_1_OPERATOR_APPROVAL_BOUNDARY.md','B4.9.1 — Two separate operator approvals',f'''
Current mode **OFF**,paused,no approvals,no automatic job. Protocol revision4 is a local proposal,not approved. Design-only review can proceed; no passive activation is requested now.

| Binding | Proposed value |
| --- | --- |
| Experiment | {p['experiment_id']} |
| Protocol revision/hash | 4 / `{sha(p)}` |
| Model artifact hash | `{p['model']['artifact_hash']}` |
| Processing version/hash | {p['processing']['version']} / `{sha(p['processing'])}` |
| Future research-only destination | `{p['recorder']['genuine_destination']}` |
| Earliest planned session | November2,2026,only if separately approved and all fresh gates pass before09:15IST |
| Current fresh check | PENDING_FUTURE_DECISION_DATE;not passed |

1. Review design: fixed40/dynamic all-qualified/minimum15;original16secondary;unchanged Ridge/20-session momentum/event-screened price returns;monthly first-calendar-session/no catch-up;exact20future slots;Top10NSE90/10not author100%;censor/revision rules;126matched-month/180slot terminal and fixed dependence methods. Approval must name exact revision/hash and state it does **not** authorize activation.
2. Only later,a distinct passive-only instruction may bind the same protocol/model/processing,ledger,first allowed future session and expiry. Activation approval must follow design approval;both must postdate revision registration and precede actual append. Both hash-pinned receipts need operator-instruction references,correctnamespace and explicitapprovedtrue. `UNAPPROVED_*_template.json` have approvedfalse/nulltimestamps;they grant nothing. Existing genericMODEON never substitutes for these approvals.
3. At authorized future preflight: recheck official session/closing applicability/superseding notices after cutoff,completed actual daily bars,two real stable provider receipts,all40identity/action/basis diagnostics across consumed window,finite original features,>=15names,model/code/source hashes and ledger health. October26–30 remain required before November2. Old33count is a reference,not guaranteed future eligibility. No impossible future evidence or original-download timestamp is requested.
4. Explicit one-shot command only: no autonomous scheduled job. A missed opening means ABSTAIN and next calendar-month opportunity after a new qualified calendar,not retrospective catch-up. Disable by modeOFF/pausedtrue or revoke/remove activation reference;admission is rechecked inside the transaction after lock wait. Source/model/protocol/calendar conflict,under15,expiry or disconnection aborts. Duplicates/restart/after-ack-loss recover existing commitment without duplicate records. Backups and files must not be edited to backfill.

This adapter has no trading method,UI action,broker call or account link. Approval concerns passive research only,never virtual/broker orders. Local files/hash-chain cannot withstand a privileged administrator;this is auditable local control,not public preregistration or external timestamp certification. No genuine approval was inferred from this implementation request or the user's concurrent app use.
''')
    report('B4_9_1_FINAL_READINESS_VERDICT.md','B4.9.1 — Final readiness verdict',f'''
| Dimension | Actual status |
| --- | --- |
| Engineering | **{engineering}** for required functional adapters/guards;regression exceptions below,not an all-green deployment claim |
| Scientific protocol | **READY_FOR_DESIGN_APPROVAL**,revision4 locally registered,NOT approved |
| Prospective operation | **RECORDER_OFF_AWAITING_SEPARATE_APPROVAL** |
| Future November evidence | **PENDING_FUTURE_DECISION_DATE** |
| Genuine predictions/outcomes | **0 / 0** |
| Genuine ledger | **Unchanged**,47events,head`{events[-1]['record_hash']}` |

Root CMTR76941.pdf verified against an actual independent official Firefox download;November8special session and closing-auction/post-close timing are now documented. Never finalize its bar at15:30by clock. November2monthly decision uses October30anchor and20real exchange slots endingNovember30;November8included,November10holiday,no catch-up.

Frozen40population/all-qualified dynamics/minimum15/original16secondary retained. Initial33is the October23reference only. Ridge artifact/features/preprocessing/momentum unchanged. Top10audit found B49correctly matches actual frozen NSEadaptation9%each+10%cash;author fully invested baseline is distinct. New revisions concern orchestration/calendar/safety,not retrospective economic rule changes. Protocol hash`{sha(p)}`;processing hash`{sha(p['processing'])}`. Revision2,initialrevision3,and all old research evidence remain preserved. Review exact revision4,not stale revision3.

Genuine-capable monthly append,under-lock approval/deadline/source guards,idempotent recovery,future maturation,censoring/revision lineage and matched terminal evaluation implemented. Required functional failure tests pass. Saved33real inputs reproduce twice exactly,clearly HISTORICAL_REAL_INPUT_DRY_RUN;no new genuine inference or November sample. Synthetic future fixtures are not real observations.

Validation: fullPython{py['passed']}passed/{py['failed']}failed;targeted{target['passed']}passed/{target['failed']}failed;focused repaired{adv['passed']}passed/{adv['failed']}failed;frontend87/87,TypeScript/buildpassed(existingwarnings),C++5/5. **Failures remain:** known pre-B0`.gitignore`and four runtime-account hash assertions after user-confirmed concurrent app use. Not an all-green suite. Initial research preservation1801/1801;initialruntime125/126onlyb0.sqlite3changed;user data preserved,not rolled back. Subsequent observationalruntime126/126matches. B49seal66/66,B48V3seal89/89;`.env`metadataunchanged,contents neither read nor hashed. Workspace lacks Git metadata;no invented Git diff. No actual platform UI/browser change or new app-browser acceptance claim;Firefox was official-source authentication only.

Remaining prerequisites are separate design approval,later separate passive authorization,and actual future fresh calendar/provider/identity/action/basis reviews.2027+calendar requires a new reviewed version. Offline input manifests need substantive operator-reviewed evidence,not a source URL or invented support flag. No automatic collector/scheduler,broker integration or portfolio-execution path was added. Local seals are not public preregistration,cryptographic provider attestation or immunity to privileged alteration. No live trading permission or validated alpha/performance claim follows.

**Next operator decision:** you may review revision4 for **research-design approval only**. The known/concurrent-user preservation exceptions are disclosed for review;they have not been hidden by rewriting tests or baselines. No passive-recorder activation is requested. Default mode remainsOFFand no genuine event was written. Stop after B4.9.1;no next phase,trades,backfills,model refits or historical experiments.

Machine records: `readiness_status.json`,`regression_receipt.json`,`preservation_receipt.json`,`recorder_OFF_receipt.json`,adapter/compatibility/calendar/source/isolation receipts. `completion_receipt.json` seals only closed artifacts,new code/tests and this version's reports;it does not seal itself or an open stdout stream.
''')
    print('B491 reports published;engineering',engineering,'recorder OFF;all regression exceptions disclosed')


def seal():
    before=read(OUT/'before.json');assert not compare(before['files'])['mismatches']
    activity=read(OUT/'concurrent_operator_activity.json')
    assert not compare(activity['post_confirmation_observational_runtime'])['mismatches']
    assert metadata()==before['env_metadata']
    p=current_protocol();validate(p,sha(p));e=Ledger.readonly(DB).events()
    assert e[-1]['record_hash']==before['ledger_head'] and len(e)==before['ledger_events']
    files=[f for f in OUT.rglob('*') if f.is_file() and f.name!='completion_receipt.json']
    files+=list(Path(__file__).parent.glob('*.py'))+[ROOT/'tests/test_monthly_b491.py',ROOT/'CMTR76941.pdf']
    hashes={str(f.relative_to(ROOT)):digest(f) for f in sorted(set(files))}
    json_new(OUT/'completion_receipt.json',dict(schema_version='B491_COMPLETION_V1',recorded_at=clock().isoformat(),
        readiness=read(OUT/'readiness_status.json'),genuine_ledger_head=e[-1]['record_hash'],
        sha256=hashes,protected=compare(before['files']),prior_runtime=compare(before['runtime']),
        user_activity_receipt='concurrent_operator_activity.json',
        post_user_activity_runtime=compare(activity['post_confirmation_observational_runtime']),
        env_metadata_unchanged=True,env_contents_not_read_or_hashed=True,no_genuine_write=True,
        no_trading=True,no_model_fit=True,no_backtest=True))
    print('Closed-file seal published:',len(hashes),'members;self/open stdout excluded')


if __name__=='__main__':
    import sys
    seal() if sys.argv[1:]==['seal'] else publish()
