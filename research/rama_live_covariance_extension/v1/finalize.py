"""Immutable evidence reports and preservation seal; no source or model calls."""
import csv
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from .core import ROOT, OUT, PRIOR, RANK, read, save, now, digest
from .preserve import verify as preserve

SOURCES = ['research/rama_live_covariance_extension/v1/'+name+'.py' for name in
           ['core','acquire','official_sources','audit','test_extension','preserve','finalize']]


def report(name, text):
    with (OUT/name).open('x') as stream:
        stream.write(text.strip()+'\n')


def xml(name):
    root = ET.parse(OUT/name).getroot().find('testsuite')
    return {k:int(root.get(k,'0')) for k in ['tests','failures','errors','skipped']}


def verify():
    state = preserve()
    seal = read(OUT/'completion_receipt.json')
    bad = [p for p,h in seal['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    if bad:
        raise ValueError('COVARIANCE_EXTENSION_SEAL_CHANGED:'+repr(bad))
    if (OUT/'CURRENT_S2_PORTFOLIO.csv').exists():
        raise ValueError('UNQUALIFIED_S2_PORTFOLIO_PRESENT')
    print(json.dumps(dict(status='PASS',protected_files=state['protected_files'],
          sealed_files=len(seal['sha256']),ledger_events=state['ledger']['events'],
          ledger_head=state['ledger']['head'],S2_computed=False,orders=0,
          completion_sha256=digest(OUT/'completion_receipt.json')),sort_keys=True))


def main():
    state = preserve()
    p = read(OUT/'qualification_result.json')
    new, retained = xml('tests_final.xml'), xml('regressions_pass.xml')
    assert new==dict(tests=57,failures=0,errors=0,skipped=0)
    assert retained==dict(tests=156,failures=0,errors=0,skipped=0)
    assert not p['S2_computed'] and p['S2_weights'] is None
    assert p['provider_requests']==p['provider_physical_attempts']==60
    assert p['official_action_count_difference']==1
    assert not (OUT/'CURRENT_S2_PORTFOLIO.csv').exists()
    save('preservation_receipt.json',state)
    save('test_receipt.json',dict(new=new,retained=retained,total_passed=213,total_failed=0,
         repeats_pooled=False,positive_numeric_fixtures='Synthetic only; covariance estimator mocked, no fits',
         no_current_estimation_or_optimization=True,real_Upstox_requests_during_tests=0,
         credentials_loaded_by_tests=False,orders=0,frontend_unchanged=True,
         no_new_UI_or_CPP_build_required=True,whole_repository_pass_claimed=False,
         prior_failed_attempts_retained=True))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],
         added_source_sha256={p:digest(ROOT/p) for p in SOURCES},output_namespace=str(OUT.relative_to(ROOT))))
    save('operator_attempt_receipt.json',dict(recorded_at=now(),initial_workstation=dict(
         result='Operator JSON quoting failure after source-page observation; no export',folder='official_browser_initial'),
         fixed_port_bootstraps=dict(count=2,result='Local9236 bind collision before browser/source navigation',
             folders=['official_browser_port_failure','official_browser']),
         final_workstation=dict(folder='official_browser_final',result='Normal Firefox ephemeral local control port; closed',
             action_exports=1,anchor_archive_downloads=2,source_access_denied=False,
             navigation_mistarget_retained_in_journal=True,settled_pointer_fix=True),
         provider_source_retries=0,no_access_controls_bypassed=True))
    rows = p['source_rows']
    with (OUT/'PER_STOCK_ADMISSION.csv').open('x',newline='') as stream:
        fields=['symbol','isin','observed_closes','backfill_closes','new_distinct_closes','qualified_raw_closes',
                'qualified_adjusted_closes','qualified_returns','earliest_observed','latest_observed',
                'earliest_qualified_close','earliest_qualified_return','latest_qualified_date',
                'observed_action_screened_returns_DIAGNOSTIC_ONLY','basis_status','action_coverage_status','status']
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in rows:writer.writerow({k:row[k] for k in fields})
    table='| Stock | Observed closes | Qualified raw closes | Qualified returns | Diagnostic screened returns, NOT admitted | Shortfall to600 admitted |\n|---|---:|---:|---:|---:|---:|\n'
    for row in rows:
        table+=f"|{row['symbol']}|{row['observed_closes']}|{row['qualified_raw_closes']}|{row['qualified_returns']}|{row['observed_action_screened_returns_DIAGNOSTIC_ONLY']}|{600-row['qualified_returns']}|\n"
    receipts=read(OUT/'provider_receipts.json')
    first=min(r['retrieved_at'] for r in receipts);last=max(r['retrieved_at'] for r in receipts)
    coverage=read(OUT/'official_action_coverage.json')
    rank=read(RANK/'current_ridge_result.json')
    report('LONG_HISTORY_SOURCE_AUDIT.md',f'''# Long-history sources audited; content recovered, qualification blocked

Exact cohort: the existing15 admitted30October Ridge names. No stock was replaced, ranking rerun or model retrained. The previous Markowitz completion seal `{state['predecessor_receipt_sha256']}` and all task-entry bytes were verified before acquisition. Prior research panels and source receipts remain unchanged.

Local inventory was inspected first. Fifteen normalized vendor series provide long history through16October2026, and underlying vendor parquet files include separate adjusted-close/dividend/split fields. These files lack the required independently admitted long-window identity, action, adjustment-unit, version/stability and available-at evidence. They were used for inventory and a bounded date-span estimate only. The frozen exchange-derived screened-return panel stops29December2023. It does not supply the missing2024–2025 interval. None of these local alternatives was joined into admitted current covariance inputs. `local_history_inventory.json` retains exact file hashes and ranges.

Existing qualified195-close histories, their two-observation evidence and dated official2026 identity/action/basis reviews were reused without refetching them. The only repeated2026 close in the new requests is16January, the boundary needed to reconcile the older segment. Existing provider action responses were also reused; they show only limited recent events and do not certify complete2024–2025 coverage.

The [Upstox daily-history V3 documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) supports the necessary history depth. The unchanged local adapter imposes a stricter365-day bound per call. Existing authenticated account access, the explicit user instruction and the documented read-only interface support this bounded private local task; no new source, redistribution, public publishing or commercial data licence is inferred. [Rate limits](https://upstox.com/developer/api-documentation/rate-limiting/) were respected with the existing throttle. Requests were15 exact instruments x2 missing date chunks x2 observations=60 logical/physical GETs; no retries occurred. No order/account endpoint, token refresh, live quote stream or scheduler was used.

The [corporate-actions API](https://upstox.com/developer/api-documentation/get-corporate-actions/) exposes events by ISIN, but the reviewed documentation does not provide a complete historical date-range or adjustment-policy guarantee for these responses. Missing provider events cannot be treated as absent actions. Official evidence therefore used a single normal date-filtered NSE action CSV and two normal dated CM anchor downloads, operated through ordinary controls in temporary Firefox. Public page accessibility was not treated as unrestricted automated collection permission; no bulk daily scraping, cookie/header/proxy or browser-identity workaround occurred.

All15 source histories cover **2May2024–30October2026** with621 observed closes and no missing or unexpected dates against the reviewed calendar. This is content completeness, not admitted identity/action/price-unit completeness. The calendar includes18May2024 and1February2025 special sessions, weekday Muhurat sessions and the2024 election closures. Annual sources: [2024 NSE CM calendar](https://archives.nseindia.com/content/circulars/CMTR59722.pdf), [2025 NSE CM calendar](https://nsearchives.nseindia.com/content/circulars/CMTR65587.pdf), [May election amendment](https://nsearchives.nseindia.com/content/circulars/CMTR61518.pdf), [November election amendment](https://nsearchives.nseindia.com/content/circulars/CMTR64960.pdf), [May special session](https://nsearchives.nseindia.com/content/circulars/MSD61893.pdf), [February special session](https://nsearchives.nseindia.com/content/circulars/CMTR65729.pdf). `calendar_review_v2.json` retains the facts and earlier scope correction: the old2026 schedule began2January, which did not establish a1January closure. Adding the regular1January slot leaves all prior admitted scopes unchanged.

Original publication/correction times for source bars remain unknown. Actual observations were made31October2026, before the intended2November decision; they do not establish historical point-in-time availability in2024/2025. The dated security/price anchor supports a point, not an entire identity chain. No observed ISIN conflict was found, but full earlier interval continuity and share-unit applicability remain unqualified.
''')
    report('HISTORY_ACQUISITION_RECEIPTS.md',f'''# Bounded history acquisition completed; rejected admission evidence retained

**Provider:60/60 successful GETs,0failed requests,0transport retries.** Actual retrieval interval `{first}` through `{last}` on31October2026. Two requested chunks:1May2024–16January2025 and16January2025–16January2026, each observed twice at least2seconds apart. The first requested date is a holiday; first received session is2May2024. The ICICIBANK pilot passed before14-name expansion. Requests never extend past the accepted16January anchor; all later195-close evidence is reused.

Received **12,840 candle observations**,6,405 distinct backfill stock-dates including15 already accepted boundary dates; **6,390 newly observed stock-dates**. Combined with the accepted2,925 stock-dates, the diagnostic panel contains9,315 distinct stock-dates (621x15). Every two-observation OHLCV/key tuple agrees. All15 chunk-boundary overlaps and all15 accepted-history overlaps match exactly, including integer volumes. No provider/provider price revision or silent overwrite occurred. Request URLs, instrument keys, actual retrieval times, attempts, byte counts and SHA256 values are in `provider_receipts.json`, per-request files and30 reconciliation receipts. Original unmodified response bytes are private-mode files under `private/`.

Normal official source selection at [NSE reports](https://www.nseindia.com/all-reports#cr_equity_archives) recovered:

| Download | Bytes | SHA256 | Result |
|---|---:|---|---|
|2May2024 bhavcopy wrapper|104415|`35dbdd86308dcfa5bb58e3cdff8e4414de5f9cd825f8462560c808051c0db96b`|ZIP/inner ZIP CRC passed; legacy dated CSV has all15 unique EQ rows|
|2May2024 security wrapper|854500|`0c8e77d646d27cc23e2529594e3af0d1470ad7194051ebfba3179f9672536923`|ZIP/GZIP CRC passed; unique EQ identity points for15 names|
|1May2024–15January2026 action CSV|534191|`a66f403b0b985a63334746867e48b8d3bf1be78b60cfeb017d1070aff87c1805`|Received; **complete-query admission failed**|

The action page showed **Displaying1–50 of4,277 records**, with the exact custom dates and blank company/purpose filters. Its CSV parses to **4,276 data records** excluding the header. This one-record cardinality discrepancy is unexplained; it may concern counting/export behavior, but neither completeness nor irrelevance to the cohort is established. No missing event was invented, no extra row added and no repeat export campaign run. Known events remain useful positive evidence, including the HDFCBANK bonus, while the export is rejected as a complete-coverage certificate. This is a content/admission failure, not an HTTP/authentication failure.

The official price anchor matches all five OHLCV fields for14 names. **HDFCBANK differs in all five:** official close1532.25 versus provider766.10, volume16737503 versus33475006; price ratio approximately2.000065 and quantity ratio exactly2. Same ISIN does not resolve this price/share-volume unit difference. No factor was applied, and neither source was overwritten.

Normal browser snapshots, selected dates, actual observed/confirmation times, downloads and operator journal are under `official_browser_final/`. A JSON quoting error and local fixed-port bootstrap failures in the first workstation attempts are retained separately; no source export occurred in them. An ordinary pointer-navigation mistake is also retained in the final journal and was corrected before the observed dated selections. These are operator failures, not evidence of blocked source access. The successful workstation used an ephemeral local control port, made exactly1action export/2anchor downloads and was closed. No access-control workaround occurred. Source filenames, PDF dates and file modification times are not represented as original publication timestamps.
''')
    report('COVARIANCE_600_RETURN_ADMISSION.md',f'''# Frozen covariance admission: BLOCKED

The exact archived wrapper in `research/rama_rank/risk.py` selects the last **756 NSE session slots before the decision**, admits each stock only with **>=600 valid daily returns**, requires **>=15 admitted stocks**, then drops incomplete stock-date rows and requires **>=126 common dates**. It does **not** require600 common dates, and600 individual returns do not imply126 common dates. These thresholds were not lowered. One previous close is necessary to form a return; source screening also excludes action/bad-data intervals and their following returns. Six hundred returns need not be consecutive, but missing sessions cannot be bridged or filled. The available621-slot suffix is within the756-slot ceiling; earlier unrequested slots are not claimed complete.

The frozen basis is screened **raw-close price returns**, not dividend-reinvested adjusted total returns. Accordingly each name retains195 qualified raw closes; certified adjusted closes are0 and are not a requirement substituted into this model. The admitted close interval begins16January2026, admitted returns begin20January2026 after initial masks, and latest admitted date is30October2026 for every name. Positive official event dates and the following return remain excluded; no old mask was removed.

{table}
**Qualified:**0stocks pass600; **168 all-cohort common return dates**. The estimator pool is empty, so no admitted common risk matrix exists. Current qualified counts remain191 for14 names and189 for BAJAJ-AUTO.

**Diagnostic only:** screening the recovered content against observed event dates yields605–613 returns/name and537 common dates, numerically enough for the600/126 rules. These are not admitted returns because the official action-export count is unreconciled, earlier interval identity/basis reviews are unsupported, and HDFCBANK has an explicit official/provider OHLCV basis conflict. The nested diagnostic counter's `QUALIFIED` label in JSON describes counts alone; its namespace is explicitly `diagnostic_counts_NOT_QUALIFICATION` and cannot authorize estimation. `CANDIDATE_SCREENED_RETURNS_NOT_ADMITTED.csv` and `candidate_bars_NOT_ADMITTED.json` remain separate from `QUALIFIED_RETURNS.csv`.

`SYNCHRONOUS_COHORT_COVERAGE.csv` records all621 expected dates, observed stock counts, admitted return counts and the joint15-stock mask. There are0missing observed sessions and0unexpected source dates;426earlier closes/name remain unqualified. Actual source completeness and scientific return admission are separate results. Per-stock reasons, source references, effective dates and identity points are in `source_admission_rows.json` and `PER_STOCK_ADMISSION.csv`.

The unchanged estimator is daily Ledoit-Wolf, symmetrized, with floor `max(trace(C)/n*1e-8,1e-12)` and diagonal addition `max(0,floor-lambda_min)`. The allocator validates/safeguards the matrix again; ordering must match the mean vector. Frozen code has finite/symmetry/PSD checks and regularization, without an invented new condition-number cutoff. Current covariance, eigenvalues, condition number and risk are **NOT_ESTIMABLE**, because current covariance estimation and optimization were not invoked. Synthetic tests verify numerical guards separately. No current data was used for Ridge/HMM fitting, and no future bar relative to30October entered the panels.
''')
    report('RETURN_CALIBRATION_COMPATIBILITY.md',f'''# Current frozen calibration: NOT QUALIFIED

The frozen candidate exists and is replayable. This mission checked its exact artifact/model hashes, feature contract, chronological split, return units and percentile rule, and assessed current source/cohort compatibility using the newly recovered evidence. It did not fit or replace the map.

Ridge file SHA256: `{state['frozen_Ridge_sha256']}`. Canonical model/feature hash: `{rank['model_hash']}`. Calibration file SHA256: `{p['calibration']['artifact_sha256']}`. Exact Ridge2023 row: horizon20, shrinkage0.1, slope20 **0.0005129248351150667**, residual SD20 **0.0678742266585428**,162 calibration dates/4400 pairs. Training decisions end19October2020, training labels13November2020; validation starts1January2021 and labels end3November2021; calibration starts3January2022 and labels end30December2022. The2023 outer evaluation is not calibration input. All endpoints precede the current decision.

Deployment ranks the saved Ridge scores on the **actual admitted S2 risk pool**, subtracts0.5, multiplies by the frozen slope20, divides by20 and clips to[-0.002,0.002]. The target was20-session stock price return minus the same-date calibration cross-sectional mean. Output is **daily decimal active price return**, a first-order horizon conversion, not absolute/annual return, compounded wealth or future realized performance. At fixed90% exposure a common active-return offset does not alter allocation ordering, but must remain labeled honestly. Raw Ridge score levels must not enter MVO as guessed expected returns.

**Compatible:** the same frozen Ridge file/feature ordering, saved preprocessing and20-session ranking contract; nonfuture artifact endpoints; daily active-return units and original scale/shrinkage/cap. Applying this existing map does not need a new fit or currently unavailable future labels. No expiry was inferred solely from the2023 fold year.

**Unqualified:** the current source and actual risk cohort. Historical calibration selected available20-session labeled cross-sections; deployment must use the independently source-qualified current risk pool. That pool is still empty under the600-return rule. New evidence identifies an approximately half-price/double-volume HDFCBANK history at an official raw-price anchor, plus a4,277-versus4,276 action-query count discrepancy affecting completeness certification. Thus the current long-window action masking, price/share-unit equivalence and identity continuity are not established. A numerically possible15-stock diagnostic pool cannot replace that admitted pool or validate magnitude transport from held-out2022 to2026.

The exact needed review is source/label and risk-pool applicability of the **existing selected frozen map** after those source conflicts are reconciled: retain the same target/basis, explain action masks and cross-sectional membership, bind model/calibration hashes and actual availability, and justify using its return scale. This is a scientific assessment requiring evidence, not a personal approval form or a compulsory refit. No current calibration error or economic benefit was estimated. Current `mu` remains null; full details are in `return_calibration_review.json` and the preserved earlier audit.
''')
    report('FIRST_CURRENT_S2_VERDICT.md',f'''# BLOCKED — no current S2 computed

Evaluation: `{p['evaluated_at']}`. Cutoff **30October2026**; intended regular decision **2November2026 before09:15 Asia/Kolkata**. The previously admitted15-name Ridge ranking is reused from `{rank['evaluated_at']}`. New Ridge inference0; new training0.

New history content was successfully recovered for the exact cohort, but covariance **did not qualify**. Qualified returns remain191/name except BAJAJ-AUTO189, with168common dates and0risk-eligible names. Diagnostic content reaches605–613/name and537common dates, but the complete-action query has an unexplained one-record discrepancy, earlier identity/basis scope is unqualified, and HDFCBANK official/raw provider price and quantity units disagree. These prevent admitting the older returns. Frozen calibration current applicability remains unqualified for that source/risk pool.

The actual conditional computation path returned BLOCKED before estimating a covariance or calling the optimizer: **current estimator calls0, optimizer calls0, expected returns null, S2 weights null**. `blocked_computation_receipt.json` binds that refusal to the saved Rank and qualification hashes. No `CURRENT_S2_PORTFOLIO.csv` was generated. The unchanged saved S1 Top-10 shadow target remains9%per selected name/10%cash; it is not a new S2 output or an executed position. S2-minus-S1 risk, return, concentration, reallocation and costs remain null, not zero. No quote or executable preview was fabricated.

Real Upstox observations **were consumed**:12,840 newly received historical-candle observations plus reused accepted evidence. Source requests60, successful60, failed0, retries0; LTPC/live observations0. The secure backend loader used existing credentials without exposing or changing them. Virtual orders0, brokerage orders0, scheduling0, recorderOFF, candidate9inactive, genuine ledger47events/unchanged head/zero predictions or outcomes. No alpha, current risk reduction, realized performance or trading authority is claimed.

Next evidence work should **reuse the recovered bytes**. Resolve the official action count/export discrepancy (or provide independently complete exact-cohort coverage), reconcile HDFCBANK historical price/volume adjustment and dated share units, and complete a scoped earlier identity/basis review. Then rerun600/126 admission and the frozen mean-map compatibility assessment before any current estimation/optimization. Reacquiring identical candles alone cannot resolve these blockers.
''')
    report('NEXT_HMM_REQUIREMENTS.md', '''# S3 and RAMA-X readiness only; no implementation

S3 remains BLOCKED. No new HMM filtering, covariance or allocation was run. It first requires admitted S2 means and plain covariance on the identical risk cohort/order and constraints. It additionally needs the archived two-state model/scaler with cutoff31December2022 and its original three-feature observation definition: cross-sectional mean return, log rolling20 market volatility and dispersion, on the qualified at-least30-stock market basis. Fifteen recovered investment histories do not supply that regime basis.

Supply a same-model terminal filtered state and complete qualified sequential path through the cutoff, or justify a complete causal replay under the frozen parameters. Do not use smoothed or archived-other-date probabilities. Preserve conditional covariance requirements:126matched finite rows, state probability mass and effective support>=50,126-row pooling prior and within/between-state mixture. Original500training rows describe the frozen artifact, not permission to refit.

Only after both portfolios qualify may their risk be compared under both common matrices, with the same means, ordering and constraints. A covariance-derived regularization anchor also changes with covariance and must be disclosed. The preserved33-date study established no independent HMM risk/return advantage. No new S3 or RAMA-X implementation, hypothesis test or promotion occurred in this mission.
''')
    report('VALIDATION_AND_PRESERVATION.md',f'''# Focused validation and preservation: PASS

**213Python tests passed,0failed** in the final focused runs:57new extension contracts and156retained Markowitz/Rank/history/shadow regressions. Receipts: `tests_final.xml`, `regressions_pass.xml`, `test_receipt.json`. Repeated runs are not pooled. Tests demonstrate600individual/126common thresholds independently (including600/name with inadequate intersection, and exactly126common dates passing the numeric rule),756-slot truncation, missing/nonfinite/future/misaligned inputs, action-export cardinality failure, scope expiry, future/missing evidence, identity/price-unit conflicts, stable repeat separation and no overwrite, model/horizon/scale incompatibility, saved inference deadline, and synthetic MVO feasibility/reproducibility.

Real inputs are patched to raise if the mean map, covariance estimator or optimizer is reached; current admission returns BLOCKED. Synthetic positive tests use a supplied diagonal covariance via a mocked estimator, patch Ridge/Ledoit-Wolf fits to raise, and verify90%equity/10%cash and10%stock caps. These are software fixtures, not current portfolio computations. Completed-acquisition tests prohibit credential reload/refetch;60GET receipts prove fixed bounds and no transport retries. Retained API tests use disabled providers and scratch accounts, and prohibit execution/genuine writes.

The first retained-suite command referenced a nonexistent test filename; its receipt is retained. The next attempt had54fixture setup errors because the parent of the explicitly chosen temporary directory did not exist;95other tests passed in that unsuccessful attempt. Creating the isolated parent directory and including the intended history-API regressions resolved the harness issue; the final156passed run is the reported result. Initial54new tests and final57new tests are separately retained. The existing Starlette/httpx deprecation warning remains. No whole-repository pass, unrelated legacy-test repair, frontend rebuild or C++ check is claimed; no product UI/API file changed.

All **{state['protected_files']:,} protected task-entry files** match their baseline SHA256 values; **{state['runtime_files']} original runtime files** remain preserved. Full predecessor seals were verified at entry; the unchanged baseline binds those receipts and all sealed bytes. AX1/AX2 panels, specifications, models, protocols, old sources/reports and prior seals were not modified. Seven new research source files and hashes are listed in `CHANGED_FILES.json`; all new evidence/reports stay in this isolated output namespace.

Genuine ledger was independently opened read-only and hash-chain checked: **47events**, head `{state['ledger']['head']}`, zero predictions/outcomes; recorderOFF/paused, candidate9inactive, approvals unchanged. Frozen Ridge SHA256 `{state['frozen_Ridge_sha256']}` and candidate protocol `{state['candidate_protocol_hash']}` match. Private `.env` inode,size,mode and modification timestamp match the baseline. Only the existing secure backend loader read credentials for the authorized source GETs; no values were logged, no token refreshed and no permission changed.

Current covariance estimation0, current optimization0, Ridge inference0, fits0, virtual orders0, brokerage orders0. The bounded source workers and normal official browser are closed. No app server, collector activation, unattended scheduler or automated rebalance was installed. `preservation_receipt.json` and `completion_receipt.json` provide machine-readable evidence; transient scratch databases/caches are excluded from the new seal. Protected existing runtime bytes remain included in the preservation comparison.
''')
    report('FINAL_STATUS.md', '''# SHADOW_ONLY — history recovered; covariance, calibration and S2 remain BLOCKED

- Qualified per-stock returns: **191for14stocks,189forBAJAJ-AUTO**; **168qualified common dates**;0risk-eligible names. Frozen rule remains600/name in756slots, then126common dates across>=15names.
- Recovered content: **621closes/name**,605–613diagnostic screened returns/name,537diagnostic common dates. These are **not admitted**. No observed session gap; earlier interval identity/basis remains uncertified.
- Acquisition: **60successful Upstox GETs,0failed,0retries**,12,840new candle observations,6,390new distinct stock-dates; all repeat/boundary/accepted overlaps agree. Three normal official files received and retained.
- Exact admission failures: **action page4,277 versus CSV4,276data records**, plus **HDFCBANK official/provider price-volume unit conflict** (May2close1532.25 versus766.10; quantities16737503 versus33475006). No source value was repaired or silently overwritten. Observed anchor ISIN mismatches0; full earlier continuity is unqualified.
- Frozen return calibration: real replayable candidate exists; **current applicability NOT QUALIFIED**. Same model/feature contract and nonfuture20-session/daily-active-return mapping confirmed; source/risk-cohort compatibility remains blocked. No invented expiry or inference-time future-label requirement.
- **Current S2 computed: NO.** Current covariance/optimizer calls0, means/weights null, no S2portfolio CSV. Existing admitted Rank Top-10 shadow target remains9%perselectedstock/10%cash; it was not rerun or executed.
- S3 readiness: BLOCKED; additional30-stock regime basis and same-model causal filtering history required. No S3/RAMA-X implementation or independent HMM benefit claim.
- Validation: **57new+156retained=213Python tests passed**,0final failures. **6,894protected files** and130runtime files preserved; ledger47events/unchanged head/0predictions/0outcomes, recorderOFF, candidate9inactive, approvals/credentials unchanged.
- Real Upstox data consumed: **YES, new and saved historical observations**. Virtual orders0, brokerage orders0, training0, new Rank inference0, unattended collection0.

The remaining blocker is source evidence and basis reconciliation, not inability to obtain older candles. Reuse the saved backfill; reconcile complete action coverage and HDFCBANK units, qualify the earlier identity/basis interval, then reassess the frozen mean map and600/126gate. Do not rerun Ridge or refetch identical data to manufacture qualification. Any later decision requires its own valid cutoff; the saved2November scope cannot silently become a later current signal. Supervised virtual execution remains separately unauthorized and requires qualified targets, account/quote prerequisites and unchanged operational guards.
''')
    # Independent refusal replay already bound by immutable saved result; reports
    # never alter source bytes, admission counts or protected predecessor outputs.
    preserve()
    paths=[ROOT/p for p in SOURCES]
    for path in OUT.rglob('*'):
        relative=path.relative_to(OUT)
        if not path.is_file() or any(part in {'scratch','__pycache__'} for part in relative.parts):
            continue
        if path.name in {'completion_receipt.json','finalization.log'}:
            continue
        paths.append(path)
    save('completion_receipt.json',dict(schema='COVARIANCE_EXTENSION_COMPLETION_V1',sealed_at=now(),
         S2_computed=False,source_content_recovered=True,source_qualification_passed=False,
         orders=0,model_fits=0,sha256={str(path.relative_to(ROOT)):digest(path) for path in sorted(set(paths))}))
    verify()


if __name__=='__main__':
    verify() if '--verify' in sys.argv else main()
