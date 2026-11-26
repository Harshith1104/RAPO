"""Seal reports and independently verify the closed shadow result; no inference."""
import csv,hashlib,json,sys
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import xml.etree.ElementTree as ET
from research.rama_live_cutoff_extension.v1.preserve import ROOT,OUT,verify as preserve

SOURCES=['research/rama_live_cutoff_extension/v1/'+n+'.py' for n in ['normal_sources','acquire','audit','test_extension','preserve','finalize']]
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(name):return json.loads((OUT/name).read_text())
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def xml(name):
    e=ET.parse(OUT/name).getroot().find('testsuite');return {k:int(e.get(k,'0')) for k in ['tests','failures','errors','skipped']}
def verify():
    state=preserve();seal=read('completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    if bad:raise ValueError('CUTOFF_EXTENSION_SEAL_CHANGED:'+repr(bad))
    print(json.dumps(dict(status='PASS',passed=15,required=15,real_input_inference_executed=True,
        protected_files=state['protected_files'],runtime_files=state['runtime_files'],ledger_events=state['ledger']['events'],
        ledger_head=state['ledger']['head'],recorder=state['recorder'],orders=0,
        completion_sha256=digest(OUT/'completion_receipt.json')),sort_keys=True))
def main():
    state=preserve();result=read('current_ridge_result.json');admission=read('cohort_admission.json')
    plan=read('cohort_plan.json');cohort=plan['cohort'];review=read('scope_extension_review.json');sources=read('official_source_receipts.json')
    stable={r['symbol']:r for r in read('stable_history_cohort.json')};reviews={r['symbol']:r for r in review['rows']}
    assert result['current_signal_computed'] and result['status']=='SHADOW_READY' and set(result['eligible_symbols'])==set(cohort)
    new,old=xml('tests_initial.xml'),xml('regressions_final.xml')
    assert new==dict(tests=26,failures=0,errors=0,skipped=0) and old==dict(tests=94,failures=0,errors=0,skipped=0)
    save('preservation_receipt.json',state)
    save('test_receipt.json',dict(new_tests=new,retained_history_and_shadow_regressions=old,total_passed=120,total_failed=0,
        official_source_browser='Actual normal Firefox, date selectors and download clicks;3 source files retained',
        replay='Exact feature hash, CSV/JSON feature values and all15 saved Ridge scores verified with no new signal call',
        all15_single_name_failures_block=True,positive_current_inference_calls=1,subsequent_replay_calls_are_not_new_predictions=True,
        real_or_virtual_orders=0,new_fits=0,no_frontend_or_CPP_changes_or_rebuilds=True,
        prior_full_repository_legacy_gitignore_failure_not_retested_or_repaired=True,
        repeated_test_runs_not_pooled=True,development_collection_error_retained=True))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],
        added_source_sha256={p:digest(ROOT/p) for p in SOURCES},output_namespace=str(OUT.relative_to(ROOT)),
        frozen_model_protocol_source_and_prior_reports_unchanged=True))
    admission_by={r['symbol']:r for r in admission['rows']}
    fields=['symbol','isin','cutoff','signal_session','feature_window_start','feature_window_end','observed_closes',
        'valid_masked_returns','feature_window_completeness','historical_identity_continuity','corporate_action_coverage',
        'price_basis_and_share_units','stable_source_observation','cutoff_and_availability','frozen_feature_schema',
        'model_artifact_compatibility','aggregate_stock_verdict','reasons']
    with (OUT/'CURRENT_FEATURE_ADMISSION.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for symbol in cohort:
            r=admission_by[symbol]
            assert r['data_qualified'] and not r['reasons'] and all(reviews[symbol]['facts'].values())
            row=dict(symbol=symbol,isin=r['isin'],cutoff=result['cutoff'],signal_session=result['signal_session'],
                feature_window_start=r['history_window'][0],feature_window_end=r['history_window'][1],
                observed_closes=r['observed_closes'],valid_masked_returns=r['valid_returns'],reasons='')
            row.update({k:'PASS' for k in fields if k not in row});w.writerow(row)
    inference_ist=datetime.fromisoformat(result['evaluated_at']).astimezone(ZoneInfo('Asia/Kolkata')).isoformat()
    receipt_table='| Official source | Bytes | SHA256 | Result |\n|---|---:|---|---|\n'
    for r in sources['receipts']:receipt_table+=f"| {r['filename']} | {r['bytes']} | `{r['sha256']}` | Received through normal official browser selection; content validated |\n"
    report('OFFICIAL_SOURCE_ACQUISITION_RECEIPTS.md',f'''# Official source acquisition completed

The three direct HTTPS probes from `rama_live_signal_qualification/v1` timed out. Their original receipts remain unchanged. This mission used one new temporary Firefox profile and normal official source controls/download links, with no credential, cookie, header, proxy, browser-identity or access-control workaround. No repeat direct endpoint campaign was run.

{receipt_table}
The CM archive page was explicitly set to **30-Oct-2026**, with report type visible before each archive download. The corporate-action page was explicitly set to **24-10-2026 through 30-10-2026**, Equity tab, blank company and purpose filters. Its visible result was **Displaying 1–27 of 27 records** and the CSV contains exactly27 rows. The residual Meeting selector displayed All Forthcoming, but the applied custom historical dates, historical table rows and exact CSV count establish the actual query; the default forthcoming response was not substituted.

Source pages: [NSE reports](https://www.nseindia.com/all-reports#cr_equity_archives), [NSE corporate actions](https://www.nseindia.com/companies-listing/corporate-filings-actions). Original browser snapshots, screenshots, operator journal and three unmodified downloaded files remain under `official_browser/`. The reused workstation utility has a legacy `verified_selection_browser_v3` directory name; these are new31October observations, not reused24October downloads.

Actual retrieval date is **31 October2026**. Each receipt records the actual selection observation time and subsequent completed-file confirmation time. Original source publication/correction timestamps remain **unknown**; no file modification time, report date or today's retrieval is presented as the original publication time. These inputs and the review were available before the recorded current shadow inference. Report content date and final-report label/CRC are validated separately from publication availability.

The ZIP has one safe final CSV member, passes CRC and yields all15 unique EQ/STK cohort rows for30October. The GZIP passes integrity checks and yields a unique EQ security entry for each required name. The action export is an observed complete query, not an omniscient guarantee against source omissions or later revisions. The browser and temporary profile were closed; no source collection process remains.

Distinctions: previous direct paths **timed out**; no access-denied or permission-bypass conclusion is inferred. The normal official source route **succeeded**. The42 new private Upstox requests **succeeded** within existing access. There are **zero observed source conflicts** in the reconciliations; those results do not establish universal historical execution or adjusted-return certification.
''')
    review_table='| Stock | Security/ISIN/series/face/lot | Official cutoff OHLCV | New scoped actions | Composite extension |\n|---|---|---:|---:|---|\n'
    for s in cohort:review_table+=f"|{s}|Unchanged|Exact match|{len(reviews[s]['extension_events'])}|PASS|\n"
    report('IDENTITY_AND_ACTION_EXTENSION.md',f'''# Scoped identity, action and share-unit extension

The authenticated B48 V3 scope through23October is retained. This new composite review extends the required cohort through **30October2026**, using the same bounded prospective evidence standard. The current190-close feature interval is23January–30October; original supported evidence begins16January. No old review, cohort fact, raw source value, mask, result or seal was replaced.

{review_table}
For each name, the30October official security record agrees with the prior independently supported points on `FinInstrmId`, ISIN, EQ series, face-value field and board-lot quantity. Official bhavcopy identity agrees with that key and the fresh provider mapping. Every consumed provider bar uses the same verified instrument key. No current-master-only inference of historical continuity is made: the prior effective-interval review, dated official point, complete observed action query, exact source overlap and unchanged share-unit fields jointly support the extension.

All **15/15** cutoff OHLCV tuples match the official bhavcopy exactly, including integer traded quantities. All **2,850** historical overlaps (190 per stock) match the previously saved provider OHLCV exactly. No price/volume scale, unit transformation, split factor, correction or replacement was guessed. Two complete provider histories agree for every name. Fresh action responses were reconciled with the complete27-row official query and retained prior issuer/NSE supplements. None of the27 new-range records applies to this fixed15-name EQ cohort. This is supported scope evidence from a nonempty complete market query, not an inference from an unsuccessful/empty request.

All prior event dates remain excluded together with the following return, including the issuer-supplemented BAJAJ-AUTO buyback date omitted by its provider. No prior mask was removed when refreshing the provider. Unknown effective dates, structural events, differing histories, identity changes or unexplained quality triggers would keep a name blocked; none was observed in this cohort. Current security and share-price/volume units are supported for the scoped raw-close research calculation. Dividend cash is not added and no total-return or historical executable-price claim is made.

The review is an explicit agent evidence assessment under this mission, not external human approval, genuine-recorder registration or proof of financial benefit. Unsampled official daily prices, undisclosed/misclassified actions, future revisions and original training survivorship/publication limitations remain disclosed. Original publication/correction timestamps are not manufactured. See `scope_extension_review.json`, `source_overlap_reconciliation.json` and `official_source_receipts.json` for facts, comparisons and hashes.
''')
    table='| Stock | Sessions in each source response | Gap seconds | Current window closes | Valid masked returns | Result |\n|---|---:|---:|---:|---:|---|\n'
    for s in cohort:
        row=admission_by[s];table+=f"|{s}|{stable[s]['sessions']}|{stable[s]['gap_seconds']:.6f}|{row['observed_closes']}|{row['valid_returns']}|PASS|\n"
    report('STABLE_HISTORY_COHORT.md',f'''# Complete required15-stock daily histories

The required cohort was fixed before acquisition as the first15 names in the existing B48 fixed16 evidence-only order. No stock was substituted after receiving data or inspecting scores/outcomes. The original ICICIBANK pilot is reused;14 other stocks were acquired through42 explicit bounded authenticated read-only GETs (two daily-history observations and one action request each). The existing secure loader was used; no credential values or arbitrary upstream error bodies were logged.

New received candles: **5,460 observations**. Reused ICICIBANK candles: **390 observations**. Total cohort evidence: **5,850 observations /2,925 distinct stock-sessions**,195 sessions per stock in each response. Actual current input window contains190 closes per name. No LTPC websocket or quote stream was collected. Provider permissions and the old active mapping pointer are unchanged.

{table}
Full normalized OHLCV content, dates and keys agree between each pair. Observations are separated by at least two seconds and occur after30October close plus30minutes. This is the existing conservative stable-observation policy, not an exchange-finality guarantee or independent source diversity. The two observations originate from the same authenticated provider. Separately, independent official cutoff OHLCV agrees for all15.

Chronology is compared against the admitted repaired calendar, including its earlier special-session corrections. Every requested16January–30October session is present, without duplicate/future dates. The190-close model window is23January–30October; returns never bridge missing or action-rejected intervals. At least126 valid returns in189 slots and all15 finite frozen features are required. The current admitted counts are185–187; this is not a loosened consecutive-history rule. Source observation timestamps and the subsequent scope review precede the actual inference timestamp. No old prediction timestamp was reused.
''')
    ranking=read('shadow_ranking.json')['rows'];names=[r['symbol'] for r in ranking[:10]]
    rank_table='| Rank | Stock | Frozen Ridge score | Shadow target weight |\n|---:|---|---:|---:|\n'
    for r in ranking:rank_table+=f"|{r['rank']}|{r['symbol']}|{r['score']:.12f}|{r['target_weight']:.2%}|\n"
    report('FIRST_CURRENT_RIDGE_VERDICT.md',f'''# QUALIFIED — first current real-input Ridge shadow inference executed

**All15/15 required names pass.** The existing frozen Ridge inference executed **once** at **{result['evaluated_at']} UTC / {inference_ist} Asia/Kolkata**, after all source/review availability checks. Completed source cutoff: **30October2026**. Scheduled decision session: **2November2026**, before09:15 IST. There is no backdated26October claim and no Saturday-session prediction.

Model file SHA256: `{result['model_file_sha256']}`. Frozen artifact hash: `{result['model_hash']}`. Admitted feature-input hash: `{result['feature_input_hash']}`. Actual15-feature values, asset ordering, source bindings and timestamps are retained in `ADMITTED_FEATURES.csv`, `ADMITTED_FEATURES.json`, `input_manifest.json` and `current_ridge_result.json`. No archived forecast export was read as a current score, no future label was consumed, and no model/preprocessing fit or retuning occurred.

{rank_table}
Top10: **{', '.join(names)}**. The shadow target uses the existing Ridge Top10 equal-stock policy: **9% each**, **10% cash**, zero weight for the other five. Stock-cap and weight-conservation checks pass. This is a theoretical research target, not an account allocation, proposed executable order, executed turnover, current monetary-return forecast or investment-performance finding. No account/holdings were read to create it.

The actual passed gates for every required name are in `CURRENT_FEATURE_ADMISSION.csv`: full window, scoped identity continuity, actions/basis/units, stable observation, correct cutoff/availability, finite frozen features, artifact/processing compatibility and aggregate admission. All15 must pass; removing or failing any one blocks inference. The existing adapter was reused unchanged. Subsequent tests verify the saved feature hash and dot product at the recorded timestamp; they do not generate another current signal.

**This is current shadow research inference, not proven alpha or authorized genuine prospective-ledger evidence.** Model ranking scores are not calibrated daily expected returns. Earlier inconclusive/negative HMM and research verdicts remain unchanged. Genuine ledger remains47events with zero genuine predictions/outcomes, recorder OFF and candidate9 inactive/unapproved. No virtual or real order, recording activation, scheduler or unattended collector was created.
''')
    report('DOWNSTREAM_STRATEGY_READINESS.md', '''# Rank passes; downstream strategies remain blocked

This dependency audit was performed only after the required Rank cohort passed. No downstream model was fitted, filtered, optimized or promoted.

| Dependency | Current result | Exact remaining requirement |
|---|---|---|
| Frozen Ridge ranking | SHADOW_READY for the recorded30October cutoff/2November session | Dated read-only output only; future cutoffs need new current evidence |
| Ridge daily-return calibration | BLOCKED | Raw20-session percentile-regression scores are not daily monetary-return means. The archived2023 held-out calibration has no qualified current applicability or newly supported matched calibration evidence. No new fit is authorized. |
| Conventional Markowitz | BLOCKED | Frozen risk rule requires600 valid observations per stock within756 sessions,126 synchronous rows, compatible units/current covariance provenance and applicable daily means. This cohort has195 source closes and185–187 valid within-window returns; Rank's126-in189 rule does not qualify that risk pool. |
| HMM-conditioned Markowitz | BLOCKED | Exact compatible scaler/parameter/state order, at least30-stock regime feature basis and causal same-model terminal/history continuity to the current cutoff are missing. Fifteen Rank names do not satisfy the trained cross-sectional HMM basis. Archived probabilities or transition-only propagation over unobserved years cannot be relabeled current filtering. |
| RAMA-X combined | BLOCKED | Separate compatible residual features and complete expert/scaler/reliability/error/uncertainty/HMM deployment bundle are not qualified. Its at-least30-stock feature basis is not supplied by this15-name cohort. A Rank score or Top10 target is not a RAMA-X signal. |
| Supervised virtual execution | DISABLED | Separate explicit approval, current quote/session/identity/account revalidation, consent and order idempotency remain mandatory. No bridge is enabled here. |
| Real brokerage execution | DISABLED / technically absent from this mission | No broker execution client or order route is called. |

`downstream_readiness.json` records the source requirements. No independent risk reduction, improved return, alpha, Sharpe, CAGR or profit follows from the successful current feature admission. Genuine registration, collection and statistical outcomes remain separate protected gates.
''')
    report('VALIDATION_AND_PRESERVATION.md',f'''# Validation and preservation PASS

**120 focused tests pass,0failures:**26 new extension/source/replay tests plus94 retained history-admission and shadow-integration tests. Tests cover all15 individual required-name failures, truncated/filtered/wrong-origin official exports, full stable histories, exact official quantity/identity/price reconciliation, normalized/raw content bindings, frozen feature schema/hash, independent exact score dot product, deterministic ranking/ties/target bounds, request limits and no execution. Positive synthetic fixtures in retained tests remain software tests, separate from the one real current inference.

The26-test receipt is `tests_initial.xml`; the94-test receipt is `regressions_final.xml`. The first combined regression collection encountered duplicate `test_api.py` basenames. Rerunning with pytest's importlib collection mode resolved the harness collision without changing old tests or product code. Both logs are retained; repeats are not pooled. The existing Starlette/httpx deprecation warning remains. No whole-repository, frontend or C++ suite/rebuild was required; old frontend/build/seals remain unchanged. The prior known B0 `.gitignore` mismatch was not repaired or represented as a newly passing full-repository check.

Replay reconstructs the exact source-bound features and verifies the original input hash and all15 saved scores at the recorded inference timestamp without calling the real-input inference function again. Input bindings were finalized after independent normalized/raw equivalence verification; no source value or original inference timestamp was changed. Initial bindings remain separately retained. There was one actual current real-input inference call, not a refit, backtest or multiple-decision trial.

**{state['protected_files']:,} protected files** and all **{state['runtime_files']} original runtime files** match. The prior signal-qualification, integration and research seals still verify. Original Ridge file hash `{state['frozen_Ridge_sha256']}` and candidate protocol `{state['candidate_protocol_hash']}` are unchanged. Genuine ledger:47events, head `{state['ledger']['head']}`, zero predictions/outcomes; recorder OFF/paused, candidate9 inactive, registration/approvals unchanged.

Six source files were added only under `research/rama_live_cutoff_extension/v1`; exact paths/hashes are in `CHANGED_FILES.json`. All generated data/reports stay in this new output namespace. No existing research panel, model, specification, ledger, runtime account, report, seal or active mapping was overwritten. The secure backend loader used existing private credentials without logging/modifying them; `.env` inode,size,mode and modification time match the task baseline. Provider permissions were unchanged.

The actual official-source browser, temporary profile and source worker were closed after their bounded work. No scheduler, unattended collector, websocket feed, new fit, genuine recording, account mutation, virtual order or real order occurred. Successful authenticated reads and public official downloads do not grant broader redistribution/execution rights.

Focused tests were run from repository root with fresh output/scratch names:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_live_cutoff_extension/v1/test_extension.py
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider --import-mode=importlib research/rama_live_signal_qualification/v1/test_admission.py research/rama_live_signal_qualification/v1/test_api.py research/rama_live_paper_integration/v1/test_shadow.py research/rama_live_paper_integration/v1/test_api.py
PYTHONPATH=. .venv/bin/python -B research/rama_live_cutoff_extension/v1/finalize.py --verify
```

Do not rerun the one-shot acquisition/inference writer against sealed outputs or reuse this cutoff after its valid decision window. Future evidence/inference requires a new version/current cutoff. The verifier is read-only and does not generate a signal or request market data.
''')
    report('FINAL_STATUS.md',f'''#15/15 qualified — one current frozen Ridge shadow ranking generated

Required cohort: {', '.join(cohort)}. All15 pass every required admission gate, with no replacements or relaxed thresholds. The official30October bhavcopy and security file plus complete27-row24–30October action export were obtained through normal NSE browser controls. All15 official cutoff OHLCV tuples and2,850 prior-history overlaps match; all security/ISIN/series/face/lot fields agree. Original publication/correction times remain unknown; actual source observation/review availability precedes inference.

Provider work:42 new bounded authenticated GETs for14 names,5,460 new candle observations and15 new action records; ICICIBANK's390-observation pilot and its action source were reused. All15 have195-session stable pairs,190 current-window closes and185–187 valid masked returns. There was no feed, scheduler, permission change or unbounded collection.

**Real-input Ridge inference executed once at {inference_ist} IST**, source cutoff2026-10-30, scheduled decision session2026-11-02. The model and frozen processing are unchanged. Actual features,scores,ranking and a Top10 shadow target are recorded. Top10: {', '.join(names)};9% each plus10% cash. This is current shadow research,not proven alpha or genuine-ledger-admitted evidence.

Markowitz, HMM and RAMA-X remain blocked by their separate calibration/risk-history,causal filtering/basis and residual deployment-bundle requirements. No downstream fit, filter or optimizer was run merely because Rank passed.

Validation:26 new +94 retained focused tests = **120passed,0failed**. All **6,694protected files and130original runtime files** match. Genuine ledger remains47events with original head,zero predictions/outcomes,recorder OFF,candidate9 inactive and approvals unchanged. Six new source files;no existing file edits. Credentials unchanged. Virtual orders0,real orders0,new fits0,unattended collection0. Browser/source processes are stopped.

Read FIRST_CURRENT_RIDGE_VERDICT.md for the actual dated ranking and limitations; CURRENT_FEATURE_ADMISSION.csv for each gate; DOWNSTREAM_STRATEGY_READINESS.md for remaining blockers. All earlier sealed reports and scientific verdicts remain intact.
''')
    excluded={'scratch','__pycache__'}
    paths=[ROOT/p for p in SOURCES]+[p for p in OUT.rglob('*') if p.is_file() and not any(x in p.parts for x in excluded) and p.name not in {'completion_receipt.json','finalization.log'}]
    save('completion_receipt.json',dict(schema='RAMA_CUTOFF_EXTENSION_FIRST_CURRENT_RANK_V1',sealed_at_utc=datetime.now(timezone.utc).isoformat(),
        sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(paths))},excluded_directories=sorted(excluded),excluded_in_flight_logs=['finalization.log'],
        state='REQUIRED15_QUALIFIED_CURRENT_RIDGE_SHADOW_ONLY',required=15,passed=15,real_input_inference_calls=1,
        current_inference_at=result['evaluated_at'],cutoff=result['cutoff'],signal_session=result['signal_session'],
        qualified_shadow_ranking=True,genuine_ledger_admission=False,new_alpha_claim=False,orders_executed=0,new_fits=0))
    verify()
if __name__=='__main__':
    if sys.argv[1:]==['--verify']:verify()
    elif not sys.argv[1:]:main()
    else:raise SystemExit('Use --verify for read-only checks')
