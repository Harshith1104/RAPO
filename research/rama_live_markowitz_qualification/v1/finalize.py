"""Produce the scientific decision and seal this additive qualification workspace."""
import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from .preserve import ROOT, OUT, verify as preservation

SOURCES = ['research/rama_live_markowitz_qualification/v1/' + name + '.py' for name in
           ['audit', 'test_qualification', 'test_api', 'serve_validation', 'verify_browser', 'preserve', 'finalize']] + [
    'paper_trading/live_markowitz_api.py', 'paper_trading/frontend/src/live-markowitz-main.tsx',
    'paper_trading/frontend/src/ui/CurrentMarkowitz.tsx', 'paper_trading/frontend/src/ui/current-markowitz.css',
    'paper_trading/frontend/live-markowitz.html', 'paper_trading/frontend/vite.live-markowitz.config.ts',
    'paper_trading/frontend/tests/currentMarkowitz.test.mjs']


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(name):
    return json.loads((OUT / name).read_text())


def save(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def report(name, value):
    with (OUT / name).open('x') as stream:
        stream.write(value.strip() + '\n')


def xml(name):
    element = ET.parse(OUT / name).getroot().find('testsuite')
    return {key: int(element.get(key, '0')) for key in ['tests', 'failures', 'errors', 'skipped']}


def verify():
    state = preservation()
    seal = read('completion_receipt.json')
    changed = [p for p, h in seal['sha256'].items()
               if not (ROOT / p).is_file() or digest(ROOT / p) != h]
    if changed:
        raise ValueError('MARKOWITZ_QUALIFICATION_SEAL_CHANGED:' + repr(changed))
    if (OUT / 'CURRENT_S2_PORTFOLIO.csv').exists():
        raise ValueError('UNQUALIFIED_PORTFOLIO_FILE_PRESENT')
    print(json.dumps(dict(status='PASS', protected_files=state['protected_files'],
                         sealed_files=len(seal['sha256']), ledger_events=state['ledger']['events'],
                         ledger_head=state['ledger']['head'], current_S2_computed=False,
                         current_S3_computed=False, orders=0,
                         completion_sha256=digest(OUT / 'completion_receipt.json')), sort_keys=True))


def main():
    state = preservation()
    p = read('qualification_payload.json')
    from paper_trading.live_markowitz_api import read_qualification
    assert read_qualification()['s2']['status'] == 'BLOCKED'
    assert p['s2']['weights'] is None and p['s3']['weights'] is None
    assert not (OUT / 'CURRENT_S2_PORTFOLIO.csv').exists()
    new, retained = xml('tests_initial.xml'), xml('regressions.xml')
    assert new == dict(tests=36, failures=0, errors=0, skipped=0)
    assert retained == dict(tests=120, failures=0, errors=0, skipped=0)
    browser = read('browser/browser_receipt.json')
    assert browser['passed'] == 20 and browser['failed'] == 0
    node = (OUT / 'frontend_tests_final.log').read_text()
    assert 'tests 100' in node and 'pass 100' in node and 'fail 0' in node
    assert not (OUT / 'typescript_final.log').read_text().strip()
    assert 'built in' in (OUT / 'build_final.log').read_text()
    save('preservation_receipt.json', state)
    save('test_receipt.json', dict(new_python=new, retained_python=retained, python_passed=156,
                                 frontend_passed=100, browser_passed=20, failed=0,
                                 typescript='PASS', production_build='PASS',
                                 repeated_attempts_pooled=False, synthetic_numeric_tests_only=True,
                                 current_optimizer_calls=0, current_covariance_estimation_calls=0,
                                 provider_enabled_during_validation=False, credentials_loaded=False,
                                 original_runtime_accounts_used=False, orders=0,
                                 validation_server_stopped=True))
    save('CHANGED_FILES.json', dict(added_source_files=SOURCES, existing_files_modified=[],
                                  added_source_sha256={s: digest(ROOT / s) for s in SOURCES},
                                  output_namespace=str(OUT.relative_to(ROOT))))
    with (OUT / 'COVARIANCE_COUNTS.csv').open('x', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['symbol', 'valid_qualified_returns', 'required', 'shortfall', 'risk_eligible'])
        for symbol, count in p['covariance']['per_stock_valid_returns'].items():
            writer.writerow([symbol, count, 600, 600-count, False])
    row_hash = hashlib.sha256(json.dumps(p['calibration']['candidate'], sort_keys=True,
                                       separators=(',', ':')).encode()).hexdigest()
    report('RETURN_CALIBRATION_AUDIT.md', f'''# Current expected-return admission: BLOCKED

A real frozen calibration candidate exists. It is mathematically deployable without refitting and without future current-session labels. Being associated with the 2023 outer fold does not itself expire it. This audit does not replace it with score normalization or a guessed mean vector.

The exact archived S2 chain in `research/rama_rank/run.py`, `core.py`, `risk.py` and `research/btp_strategy_demo/v1/core.py` is:

```text
cs = rank(Ridge score, pct=True) - 0.5
raw slope = dot(cs, centered forward20 price return) / (dot(cs, cs) + 100)
frozen slope_20 = raw slope * 0.1
mu = clip(cs * frozen slope_20 / 20, -0.002, 0.002)
```

At inference, percentile ranks are computed on the exact S2 risk-eligible pool. The calibration target subtracts the same-date calibration cross-section mean. Thus mu is a daily decimal **active price return**, using the existing first-order division by20; it is not an absolute return, annualized rate or compounded wealth forecast. Fixed 90% exposure makes the common cross-sectional offset irrelevant to allocation ordering, but an active-return estimate must still be labeled correctly. No expected total portfolio return is claimed.

The selected Ridge2023 row in `outputs/b4_3/v2/calibration.json` has slope20 **0.0005129248351150667**, residual SD20 **0.0678742266585428**, horizon20 and shrinkage0.1. It was calibrated on **4,400 pairs /162 dates**, beginning3January2022, with labels ending30December2022. Model training decisions end19October2020 and training labels end13November2020; validation begins1January2021 and its labels end3November2021. Outer evaluation starts2January2023. These chronological splits precede the current cutoff; outer evaluation labels are not needed at deployment. The archived residual statistic is descriptive, not a current uncertainty certificate.

Artifact SHA256: `{p['calibration']['artifact_sha256']}`. Selected-row SHA256 (sorted compact JSON): `{row_hash}`. Frozen Ridge file SHA256: `{p['rank']['model_file_sha256']}`; canonical feature/model artifact hash: `{p['rank']['model_hash']}`. Input manifests bind the exact code, calibration and splits. Original source publication times remain unknown: the saved artifact is known to be available by this audit, not retrospectively asserted to have been available at its data endpoint.

The same frozen Ridge family and feature contract are confirmed. Current Rank admission supports ranking on the bounded B48 event-screened raw-close input basis. It does **not** establish that held-out2022 cross-sectional return magnitudes transport to the current15-name source/masking basis. Historical calibration membership is determined by available20-session labels, whereas deployment percentiles must use the independently admitted current risk pool. Current risk eligibility yields **zero stocks**, so that pool cannot yet be formed. No current calibration pairs, current mean vector or out-of-sample calibration accuracy are established by the15 saved scores.

The precise outstanding review is therefore the applicability of this selected frozen mean map to the current source/label convention and eventual risk cohort: comparable action/identity masks, price-return target, cross-sectional selection and scale. The existing current Rank review does not cover these mean-magnitude claims, and the present insufficient history cannot support a current risk-cohort assessment. This is a scientific evidence gap, not a request for a new personal approval or a mandatory model refit. A justified read-only compatibility assessment may admit the existing map; a review JSON alone supplies no evidence. If it cannot justify transport, a separately specified research mission would be needed. Current `mu` remains **null**.
''')
    table = '| Stock | Valid admitted returns | Required | Shortfall |\n|---|---:|---:|---:|\n'
    for symbol, count in p['covariance']['per_stock_valid_returns'].items():
        table += f'| {symbol} | {count} | 600 | {600-count} |\n'
    report('COVARIANCE_HISTORY_ADMISSION.md', f'''# Current covariance admission: BLOCKED

The exact wrapper in `research/rama_rank/risk.py` takes the trailing **756 session slots strictly before the decision**, retains stocks with **at least600 valid returns**, requires **at least15 stocks**, and then requires **126 synchronous finite return rows**. The estimator library's126-row minimum does not replace the wrapper's600-return gate.

The plain S2 estimator is the existing daily Ledoit-Wolf covariance, symmetrized and validated. Its numerical floor is `max(trace(C)/n*1e-8,1e-12)`; add `max(0,floor-lambda_min)` to the diagonal. The allocator validates and applies numerical safeguards again. Units are daily decimal return squared, in identical stock ordering to the mean vector. Covariance also determines the regularization reference; this detail matters for S2/S3 comparisons.

Admitted source scope: **16January–30October2026**,195 observed daily closes per stock, drawn from two stable saved observations per name. The same source admission machinery was reused read-only, with current official identity/action/price-unit extension and unchanged event/following-return exclusions. Returns cross no assumed corporate-action or identity boundary, no mask is removed, no missing return is filled and no old2017–2023 panel is concatenated across unqualified2024–2026 gaps. The earlier190-close Ridge window has a different purpose and does not satisfy this risk requirement.

{table}
**0/15 stocks** pass600. There are **168 synchronous rows** across all15, so the126-row alignment condition passes, but the per-stock condition fails independently. Fourteen names need at least409 additional valid admitted returns; BAJAJ-AUTO needs411. Missing/action exclusions may require more than that number of additional raw sessions. This is the smallest exact numerical S2 history blocker.

No current covariance estimator, optimizer, eigenvalue or condition-number calculation was invoked. Current matrix, PSD result, condition number and risk remain **NOT_ESTIMABLE**, not zero or a reused archived matrix. Synthetic tests check matrix dimension/order, finiteness, PSD and conditioning safeguards; they do not qualify a current matrix.

`QUALIFIED_RETURN_AVAILABILITY.csv` records the scoped returns and masks; its canonical frame hash is `{p['covariance']['input_returns_hash']}`. `COVARIANCE_COUNTS.csv` records counts only. Source-level bytes, official content and actual observation/availability receipts are bound through `input_manifest.json` and the verified predecessor completion seal `{digest(ROOT / 'outputs/rama_live_cutoff_extension/v1/completion_receipt.json')}`. All observations precede the intended2November decision; their original historical publication/correction times are not invented. Current prospective source admission is distinct from strict historical publication availability.
''')
    report('FIRST_CURRENT_MARKOWITZ_VERDICT.md', f'''# BLOCKED — no current S2 portfolio computed

Source cutoff **30October2026**; intended decision **2November2026 before09:15 Asia/Kolkata**. Audit timestamp: `{p['audited_at']}`. This is a shadow research assessment, not a trade or approved genuine prospective record.

The admitted15-stock Ridge ranking is reused from its sole recorded real-input inference at `{p['rank']['inference_at']}`. It was neither rerun nor substituted with an archived research prediction. The exact saved score and Top-10 target hashes match; the earlier blocked signal-qualification report remains a preserved historical report superseded for current Rank inputs by the cutoff-extension evidence.

**Return calibration is not currently qualified:** the frozen deployable candidate exists, but current mean-map compatibility and its risk-eligible percentile pool are unestablished. **Covariance is not qualified:**191 valid returns for14 names and189 for BAJAJ-AUTO versus600 each. Joint168 rows do not waive600. Current covariance-estimation calls **0**, optimizer calls **0**, current S2 means/weights **null**. `CURRENT_S2_PORTFOLIO.csv` is deliberately absent.

**S3 is blocked** by S2 inputs plus the missing compatible causal HMM observation basis and filtering continuity. No current state probabilities, HMM covariance or S3 weights were computed. Independent HMM benefit remains NOT_ESTABLISHED.

Saved real Upstox observations **were consumed** for read-only qualification:5,850 saved candle observations representing2,925 distinct stock-sessions. This mission made **0 new provider requests**, collected0LTPC observations and did not read credentials. Genuine ledger remains47events with unchanged head, zero predictions/outcomes; recorderOFF, candidate9inactive. Fits0, virtual orders0, brokerage orders0, unattended collection0. No alpha, realized performance, current risk reduction or execution is claimed.
''')
    winners = ', '.join(s for s, w in p['baseline']['weights'].items() if s != 'CASH' and w > 0)
    report('S2_VS_RANK_BASELINE.md', f'''# Only the saved Rank shadow target is currently admissible

The previously admitted S1 comparator assigns **9% each** to {winners}, **10% cash**, and zero to EICHERMOT, LT, JSWSTEEL, INFY and DIVISLAB. These are shadow target weights, not actual portfolio holdings or executed positions. They retain the original30October cutoff and2November decision scope.

S2 has no admissible allocation. Consequently S2-minus-S1 weights, L1 distance, one-way reallocation, concentration, estimated return, common-matrix estimated risk and illustrative10/25/50bp cost amounts remain **null / NOT_ESTIMABLE**. No BUY/SELL preview is emitted. Missing values must not be interpreted as zero allocation differences or costs. The baseline is not an optimizer fallback.

Archived primary S2 constraints are long-only, fixed90% equity/10%cash,10%stock cap, gamma10, L2 penalty0.02, target-distance penalty0.0001, and maximum target distance0.9 from its independent all-cash research snapshot. The L2 reference is covariance-derived minimum variance. The operational portfolio-preview guard separately remains **0.2** maximum target distance and stock HHI<=0.09. A90% deployment from an all-cash account would breach that operational distance guard. This audit does not replace either constraint or invent staged rebalancing.

The API reports a separate read-only authorized-account snapshot where available; it assumes neither initialization nor source-qualified current valuation. Account holdings, live quotes, account epoch/revision, executable preview prerequisites and explicit supervised execution permission would be needed in a later paper-execution workflow. No such prerequisite was requested or mutated here.
''')
    report('HMM_CURRENT_READINESS.md', f'''# Current S3: BLOCKED

The frozen two-state2023-fold HMM parameters and three-dimensional scaler are in `outputs/b4_3/v2/hmm_diagnostics.json`, SHA256 `{p['s3']['parameters_sha256']}`, with parameter training cutoff **31December2022**. Existing features are cross-sectional mean return, log rolling20 market volatility and cross-sectional dispersion on the original **at-least30-stock** qualified market basis. Current Rank's15-stock cohort does not supply that regime observation basis. Original minimum500 training rows describes the frozen artifact; it is not permission to fit a new HMM.

Causal inference requires the same feature convention, stock/date basis, frozen scaler/transition/emission parameters and a same-model terminal filtered state followed by a complete qualified sequential path through30October2026, or a justified complete causal replay under those parameters. Neither a current terminal binding nor the intervening source-qualified history is present. Archived probabilities from another date, smoothed states and volatility heuristics cannot fill the gap. No current filtered probabilities are emitted.

The conditional covariance constructor requires126 matched finite rows; each state's probability mass and effective support must both reach50, with126-row prior pooling toward the global covariance. The mixture adds within-state covariance and between-state-mean dispersion. Current S2 already lacks its qualified mean vector and plain covariance. Thus S3 cannot qualify merely by finding an old parameter file.

When both strategies qualify, use exactly the same stock order, expected returns and constraints, and evaluate **both portfolios under each common matrix** (plain C2 and HMM C3). Own-model risk figures alone are not comparable. Because the regularization anchor is also covariance-derived, the archived S2/S3 comparison changes that anchor as well; it does not isolate covariance alone.

The preserved33-date study has33 computational pairs and0strict historical-PIT-qualified pairs. Its mean daily S3-minus-S2 estimated volatility is +0.764838bp under common plain covariance and -0.672804bp under common HMM covariance; the verdict remains model-dependent, with no independently established HMM risk or return advantage. No new performance experiment or hypothesis test was run here.
''')
    report('VALIDATION_RESULTS.md', '''# Focused validation passed

Python: **156 passed,0failed**:36 new qualification/API tests plus120 retained cutoff-extension, history-admission and shadow-integration regressions. JUnit receipts are `tests_initial.xml` and `regressions.xml`. Frontend: **100 passed,0failed** (97 retained and3 new). TypeScript and the additive production build passed. Actual Firefox workspace checks: **20 passed,0failed**, with receipts and390px/1500px screenshots under `browser/`.

Coverage includes immutable saved Ridge reuse; frozen calibration existence, chronological endpoints, horizon and unit checks; exact covariance600/756/126 eligibility; stock/date order, nonfuture cutoffs, missing values, PSD/dimension safety; synthetic Markowitz feasibility; blocked-path refusal before mean/estimator/optimizer calls; S2/S3 paired missing-state consistency; input-hash tampering; GET-only qualification; no new genuine records or orders. Positive optimizer fixtures use synthetic means and matrices solely for software verification, with no model or covariance fitting.

Browser verification used the actual composed QuantLab workspace, all five Live Strategies panels,15 saved scores, existing Markets/Portfolio/Orders/Quant/Settings routes, refresh, mobile/desktop layout, no JavaScript errors and no mutating network requests. A first navigation harness attempt timed out during motion; its settled-click fix is isolated to the new harness. A second run caught mobile wrapping in long status badges; new scoped CSS fixed it. Both unsuccessful attempts remain in `browser_initial/` and `browser_second_attempt/` with their logs. Final pass counts are not pooled across attempts.

The validation app explicitly disabled provider settings and used isolated scratch account databases. It did not read private configuration, collect real-time prices, fit, infer a new Rank signal, estimate current covariance, optimize current inputs, initialize a real account or place orders. Its owned server and browser were stopped. Normal frontend build warnings and the existing Starlette/httpx deprecation warning are retained in logs. This was a focused run; no whole-repository pass or repair of the previously known legacy `.gitignore` test is claimed.
''')
    report('PRESERVATION_REPORT.md', f'''# Preservation checks: PASS

All **{state['protected_files']:,} task-entry protected files** match their SHA256 values. All **{state['runtime_files']} protected runtime files** and the full predecessor Rank/source/research seal chain verify. Existing models, AX1/AX2 panels, specifications, source data, credentials, approvals, genuine recorder, runtime accounts, historical reports and seals were not rewritten. Fourteen additive source files and their hashes are listed in `CHANGED_FILES.json`; outputs and the separate web build stay in this mission namespace. There is no Git repository metadata at this project root, so byte manifests are the preservation evidence.

Frozen Ridge file SHA256: `{state['frozen_Ridge_sha256']}`. Candidate protocol hash: `{state['candidate_protocol_hash']}`. Genuine ledger: **47events**, head `{state['ledger']['head']}`, **0predictions/0outcomes**. Recorder is OFF/paused, candidate9inactive, registration and approvals unchanged.

Private `.env` inode,size,mode and modification timestamp match the baseline; this mission did **not read credential values**, refresh tokens or change provider permissions. No credentials were printed. All consumed real observations were already saved. New provider requests0, new Rank inference0, market/model fits0, current covariance estimation0, current optimizer calls0, unattended collectors0, schedulers0, virtual orders0, brokerage orders0.

Software tests use isolated databases and synthetic positive numerical fixtures; these are not current portfolio computations or source observations. The validation server/browser are closed. `preservation_receipt.json` contains the machine-readable check, and `completion_receipt.json` seals the new source/report/build evidence while excluding transient scratch databases/caches. The completion receipt does not mutate any predecessor seal.
''')
    report('NEXT_UNBLOCKING_ACTIONS.md', '''# Exact remaining work

1. Extend permitted, source-qualified daily history for the same15-name investment cohort to at least600 valid returns each within the trailing756 session slots, with126 synchronous rows. Current deficits are409 for14 names and411 for BAJAJ-AUTO. Qualify historical identities, all relevant actions/share units, session completeness, price convention, stable revisions and actual availability throughout the added interval. Additional raw observations alone do not qualify. Do not concatenate archived2017–2023 research panels across unqualified2024–2026 gaps or weaken the600-return wrapper.
2. Complete a substantive compatibility assessment for the existing frozen Ridge2023 mean map against that actual risk pool and the current source/label convention. Bind the exact model and calibration row, compare event masking and cross-sectional selection/return scale, and retain20-session active-price-return meaning, daily/20 conversion, shrinkage and cap. It can be deployable without retraining; no future current labels are needed at inference. Current Rank admission alone is insufficient evidence for mean magnitudes. If transport is not justifiable, report that result and scope any additional calibration research separately; do not refit under this mission.
3. Only once both gates pass, estimate the admitted plain covariance, validate aligned finite PSD/conditioning diagnostics and compute the frozen constrained S2 shadow target. Compare with the preserved Rank baseline under common inputs. A fresh decision would need its own current source cutoff; the2November saved scope must not silently become a later current signal.
4. For S3, qualify the original at-least30-stock regime observation basis and same-model causal filtering path through the cutoff. Verify state support/pooling and common S2/S3 means/order/constraints. Until then keep S3 null and independent HMM benefit unestablished.
5. Supervised virtual paper trading remains separate from shadow research: require an authorized initialized account, source-qualified valuation/quotes for the exact preview, epoch/revision and idempotency protections, operational20% distance/HHI guards and explicit supervised virtual-execution authorization. A90% all-cash deployment would fail that20% guard; do not silently relax it or invent a staged policy. No execution authority, unattended collection, recorder activation or genuine-protocol approval was granted by this mission. Brokerage trading remains outside scope.

The smallest exact numerical blocker is insufficient admitted covariance history. Resolving it alone does not establish current calibration compatibility or grant trading authority.
''')
    report('VIEW_LIVE_STRATEGIES.md', '''# Open the integrated workspace

From the project root, run:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.live_markowitz_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open `http://127.0.0.1:8000/live-strategies`. This serves the additive production build of the actual QuantLab shell, preserving the existing application APIs. GET `/api/v2/live-markowitz` reads sealed qualification and a separate authorized-account snapshot; it does not collect history, rerun Ridge, compute a new portfolio or execute. Refresh reads evidence only. After the recorded2November09:15IST decision deadline, the view explicitly labels the signal as a dated snapshot.

The credential-free isolated validation factory is `research.rama_live_markowitz_qualification.v1.serve_validation:create_app` on the same host/port. It uses disabled provider settings and scratch account databases. All servers started by this mission were stopped; no unattended service was installed. Original frontend distribution files were preserved; the new built assets live under this output directory's `web/`.
''')
    report('FINAL_STATUS.md', '''# SHADOW_ONLY — Rank admitted; current S2 and S3 BLOCKED

- Current S2 actually computed: **NO**. No current means, covariance or optimizer weights; no `CURRENT_S2_PORTFOLIO.csv`.
- Return calibration qualified: **NO for current use**. A frozen replayable candidate exists; source/label and risk-pool compatibility remain unestablished. No inference-time future labels or retraining are required merely to apply it.
- Covariance qualified: **NO**.191 valid returns for14 stocks and189 for BAJAJ-AUTO versus600 each;168 synchronous rows;0risk-eligible stocks.
- Admissible weights: the **existing Rank Top-10 shadow target only**,9%each and10%cash, for the30October cutoff/2November session. They are not current account holdings or approved orders.
- Current S3 qualified/computed: **NO**. Missing S2 inputs plus compatible30-stock regime observations and causal filtering continuity. Independent HMM benefit NOT_ESTABLISHED.
- Real Upstox data consumed: **YES, saved observations reused** (5,850 candle observations /2,925 distinct stock-sessions). New requests0; current quotes0; credentials read0; new Rank inference0.
- Orders: **0virtual,0brokerage**. No fitting, scheduling, automated rebalance or genuine recording.
- Validation: **156Python,100frontend,20browser checks passed**,0failed; TypeScript/build passed.6,824protected files and130runtime files preserved; ledger47events/unchanged head/0predictions/0outcomes, recorderOFF, candidate9inactive.

The actual QuantLab Live Strategies UI/API now exposes these separate gates, all15 saved scores, the admitted Rank target and honest null S2/S3 comparisons. See `VIEW_LIVE_STRATEGIES.md` to launch it. No risk reduction, alpha, realized performance or execution is claimed. `NEXT_UNBLOCKING_ACTIONS.md` specifies the exact history, calibration and supervised virtual-execution prerequisites.
''')
    preservation()
    paths = [ROOT / s for s in SOURCES]
    for path in OUT.rglob('*'):
        relative = path.relative_to(OUT)
        if (not path.is_file() or any(part in {'__pycache__', '.vite-cache', 'scratch', 'validation_account'}
                                     or part.startswith('.vite') for part in relative.parts)
                or path.name in {'completion_receipt.json', 'finalization.log'}):
            continue
        paths.append(path)
    save('completion_receipt.json', dict(schema='CURRENT_MARKOWITZ_QUALIFICATION_COMPLETION_V1',
         sealed_at=datetime.now(timezone.utc).isoformat(), current_S2_computed=False, current_S3_computed=False,
         saved_current_Rank_reused=True, model_fits=0, orders=0,
         sha256={str(path.relative_to(ROOT)): digest(path) for path in sorted(set(paths))}))
    verify()


if __name__ == '__main__':
    verify() if '--verify' in sys.argv else main()
