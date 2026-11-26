"""Create the review package once; --verify checks it without changing files."""
import hashlib,json,re,sys
import xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
from research.rama_live_paper_integration.v1.preservation import ROOT,OUT,verify as preserve

SOURCE_FILES=[
 'paper_trading/live_strategies.py','paper_trading/live_strategy_api.py',
 'paper_trading/frontend/live-strategies.html','paper_trading/frontend/vite.live-strategies.config.ts',
 'paper_trading/frontend/src/live-strategies-main.tsx','paper_trading/frontend/src/ui/LiveStrategies.tsx',
 'paper_trading/frontend/src/ui/live-strategies.css','paper_trading/frontend/tests/liveStrategies.test.mjs',
 *['research/rama_live_paper_integration/v1/'+n+'.py' for n in ['preservation','test_shadow','test_api','serve_validation','verify_browser','finalize']]]
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(name):return json.loads((OUT/name).read_text())
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def counts(name):
    suite=ET.parse(OUT/name).getroot().find('testsuite')
    return {k:int(suite.get(k,'0')) for k in ['tests','failures','errors','skipped']}
def verify():
    state=preserve();seal=read('completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    if bad:raise ValueError('COMPLETION_SEAL_CHANGED:'+repr(bad))
    from paper_trading.live_strategies import catalog
    catalog()
    print(json.dumps(dict(status='PASS',protected=state['protected_files'],runtime=state['runtime_files'],
        ledger_events=state['ledger']['events'],ledger_head=state['ledger']['head'],recorder=state['recorder'],
        completion_sha256=digest(OUT/'completion_receipt.json')),sort_keys=True))
def main():
    state=preserve();new=counts('python_decisive.xml');old=counts('regressions.xml')
    assert new==dict(tests=58,failures=0,errors=0,skipped=0)
    assert old==dict(tests=153,failures=1,errors=0,skipped=0)
    assert 'test_every_pre_b0_file_preserved' in (OUT/'regressions.log').read_text()
    node=(OUT/'frontend_tests_final.log').read_text();assert re.search(r'pass\s+97',node) and re.search(r'fail\s+0',node)
    assert (OUT/'typescript_final.log').read_text()=='' and 'built in' in (OUT/'frontend_build_final.log').read_text()
    browser=read('browser/browser_receipt.json');assert browser['passed']==21 and browser['failed']==0
    monitor=read('validation_shadow_snapshot.json');assert monitor['evaluations']==1 and monitor['actual_provider_observations_read']==0
    assert all(s['target_weights'] is None and not s['proposed_orders'] for s in monitor['decisions'][0]['strategies'])
    save('test_receipt.json',dict(new_python=new,existing_app_regressions=old,new_python_passed=58,regression_passed=152,
        total_python_passed=210,total_python_failed=1,known_legacy_failure=read('legacy_regression_drift.json'),
        frontend_passed=97,frontend_failed=0,browser_passed=21,browser_failed=0,typescript='PASS',production_build='PASS',
        deterministic_replay='PASS: identical injected clock/input/request; exact frozen Ridge arithmetic; cached request identity',
        initial_development_logs_retained=True,repeated_runs_not_pooled=True,new_model_fits=0,
        actual_Upstox_observations_consumed=0,nonfixture_shadow_decisions_across_two_browser_runs=2,
        blocked_strategy_results_across_two_runs=8,virtual_orders_executed=0,broker_orders_executed=0,
        important_scope='Current market-model inference was not run: no admitted PIT history. Synthetic numeric fixtures are software tests only.'))
    save('preservation_receipt.json',state)
    save('CHANGED_FILES.json',dict(added_source_files=SOURCE_FILES,existing_files_modified=[],
        source_sha256={p:digest(ROOT/p) for p in SOURCE_FILES},generated_output_directory=str(OUT.relative_to(ROOT)),
        production_entrypoint='paper_trading.live_strategy_api:create_app',
        actual_existing_factory='paper_trading.qualification_api:create_app -> dividend -> coverage -> prospective -> Rank -> RAMA-X -> api',
        actual_existing_frontend='b46-main + main + QuantTerminal + b47/b48 additions; shared AppShell navigation',
        disposable_task_state=['scratch/','validation_account/','vite-cache/'],original_source_and_builds_unchanged=True))
    report('COMPONENT_AND_ELIGIBILITY_AUDIT.md', '''# Actual-system audit

The integration composes the actual `paper_trading.qualification_api:create_app` chain. That chain retains the original FastAPI engine, B2 market routes, B3 provider, current identity resolver, authorized virtual account, Rank/RAMA-X research endpoints and read-only prospective/qualification endpoints. The frontend imports the actual `b46-main` terminal plus the B4.7/B4.8 additions, extends the shared navigation array and mounts the new page into its existing main region. It does not use the offline strategy-demo application. No existing source, HTML, Vite configuration or distribution was changed.

| Component | Existing implementation | Reusable capability and present boundary |
|---|---|---|
| Provider | `b3_provider.PilotProvider`, `b2_provider.UpstoxV3` | V3 Protobuf LTPC ingestion, bounded subscription/reconnection, auth/socket/session state, generation and quote timestamps. Code exists; this mission did not test a real authenticated connection. |
| Identity | `b3_universe.resolve/active`, provider mapping/expiry | Current official symbol/ISIN/key resolution, ambiguity and expiry refusal. A current ticker match does not certify older share-unit continuity. No mapping refresh or permission change occurred. |
| Authorized paper ledger | `b3_account.ProviderAccount`, `b2_api`, `engine.Engine` | Separate provider account, quote evidence, cash/holdings, consent, quote revalidation and idempotent manual virtual settlement. No strategy calls its submit method. |
| Rank | `rama_rank.core.inputs`, frozen `ridge_2023.json`, B4.5/B4.8 guards | Fifteen causal features and exact saved inference arithmetic. Current qualified daily history and basis/universe evidence remain absent. Archived forecasts never enter current decisions. |
| Markowitz | `nse_mvo_stability.optimizer.allocate` | Constrained numerical solver reused in a pure adapter. Raw percentile scores are not daily expected returns. Applicable calibration and covariance history remain unqualified. |
| HMM | `nse_alpha_repair.filtering.forward_filter`, saved diagnostics | Genuine causal forward recursion is reusable, with no fitting/smoothing. Current compatible observations and same-model posterior continuity are not admitted. |
| RAMA-X | `rama_x/model.py`, frozen X4 calibration and HMM diagnostics | Residual momentum/reversal and calibrated error/reliability logic are historical research. A complete current compatible deployment bundle is not available; the live interface refuses rather than substituting a heuristic. |

LTPC provides trade/previous-close fields, not a complete historical daily feature panel. Primary format reference checked during this mission: [Upstox V3 market feed](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/). No price history was inferred from recent ticks or last-traded quantity.

Reviewed governing reports: the 33-date HMM verdict and pairing audit, strategy-demo final status and architecture, `outputs/b4_3/v2/forward_status.json`, Rank protocol, RAMA-X protocol and `outputs/rama_x_ax2_official_recovery/v2/scientific_decision.json`. The later HMM audit corrects the earlier shorthand that only covariance changes: the covariance-derived regularization reference changes too. Across 33 archived computational pairs (zero fully qualified historical PIT pairs), mean L1 was 0.212790; hypothetical one-way reallocation 10.640%; S3 minus S2 daily risk was +0.764838 bp under common conventional covariance and −0.672804 bp under common HMM covariance. Independent risk/return benefit was not established. Earlier corrected statistical tests remain nonsignificant. AX2's recovered source rows do not remove its historical availability/correction/identity/unit blockers and are not a current X4 signal source.

Operational conclusion: provider/account code can support source inspection and manual paper workflows under its existing guards. None of the four strategies has admissible current model inputs. This is a functioning blocked shadow interface, not a qualified live model deployment.
''')
    report('LIVE_SIGNAL_REQUIREMENTS.md', '''# Exact live-signal requirements

Current production admission is closed. There is no admitted history adapter, feature upload endpoint, model override, compatibility override or automatic fitting path. Connecting LTPC alone cannot change this state. `model_catalog.json` contains exact source paths, SHA256 values and per-strategy requirements; code pins that catalog and the protected prospective controls.

**RAMA-Rank:** the existing builder needs at least 126 valid returns (at least 127 closes), counted within its 189-row eligibility window, current finite returns and finite required features. Individual features use up to 60 rows with their original minimum-period rules. At least 15 simultaneous eligible names are required. The original prospective service requires a calendar prefix of at least 128 sessions and a bounded history of up to 190 closes, a stable completed prior-session cutoff, source availability before decision and a pre-open decision window. The new numerical helper does not certify any of those source conditions. Reuse must retain the frozen 15-feature order, exact preprocessing/model hashes and supported universe. No universe expansion or imputation refit is allowed.

**RAMA-Rank + Markowitz:** additionally requires an applicable held-out rank-to-return calibration, with the documented 20-session-to-daily conversion and daily decimal-return units. The archived Rank risk pool requires at least 600 observations per stock in 756 past sessions and at least 126 synchronous rows. A 126-row Rank feature window alone does not qualify this risk pool. Covariance, means, stock order, current positions and units must align. The 2023 calibration has no demonstrated current applicability.

**HMM-conditioned Markowitz:** additionally requires the same fitted-model/scaler/state ordering and actual parameter availability, compatible market-return/log20-volatility/dispersion observations from at least 30 stocks, a qualified session clock and current same-model terminal posterior or a complete causal refilter from the training boundary. Original training required at least 500 complete rows; that is a training requirement, not permission to train now. Original conditional covariance requires state mass/effective support of 50 and a 126-row pooling prior. Archived 2023 probabilities cannot be propagated over missing years as if current emissions had been observed. Only existing causal forward filtering is available; no smoothing or new fit is called.

**RAMA-X combined:** keep its own residual-label family. Beta uses a 126-row window with minimum 50 observations and a one-row lag; residual scale uses 63 rows/minimum 50; momentum skips five residual sessions then uses a 58-row window/minimum 50 (strict sensitivity 58); reversal uses three rows. Cross-sectional controls/HMM require at least 30 stocks. Its protocol minimum history is 126, but warm-up, qualified residual coverage, at least 126 completed calibration rows and original 500-row HMM training requirements are separate. A row-count minimum cannot replace finite qualified residual features. The saved coefficients, scalers, reliability projections/error model, posterior continuity and uncertainty inputs must form one compatible bundle. Saved evaluation-selected forecasts are display-only. No simplified momentum rule is relabeled RAMA-X.

Every historical bar needs current-to-historical identity mapping, compatible units, action/basis coverage, revisions and completion evidence, an admitted regular/special-session calendar, provider attribution, content hash and actual observed/available timestamps. An original publication time must remain unknown when unsupported. Inputs available after evaluation, missing sessions, stale history, unsupported actions or changed units must be excluded or block the whole required cross-section. This mission imports no bars into the genuine ledger.

The smallest current blockers are an admitted qualified completed-bar panel and its reviewed feature-history adapter. Applicable model/calibration/HMM compatibility evidence is also required; a token, current quote or synthetic software test is insufficient. Those future admission changes require explicit code/evidence review. They do not require or grant prospective-recorder activation.
''')
    report('STRATEGY_ENGINE_ARCHITECTURE.md', '''# Integrated shadow architecture

Existing authorized provider + authorized virtual account → locked read-only snapshot → pinned model/control checks → per-stock source/identity/time/session validation → explicit per-strategy admission result → bounded in-memory diagnostic history → existing QuantLab workspace.

`paper_trading.live_strategy_api:create_app` composes the current full API chain. `GET /api/v2/live-strategies` inspects source eligibility and returns existing memory diagnostics; it never evaluates a strategy. `POST /api/v2/live-strategies/evaluate` requires the original local-origin/write guard and a bounded request containing only an idempotency identifier. There are no accepted feature/model/target/price/mode/execution fields. Maximum request body is 2 KiB. The production history source is explicitly unavailable and every strategy currently blocks before forecast/filter/solver/order adapters run.

The pure adapters reuse existing Rank features, serialized Ridge arithmetic, causal forward HMM filtering and the constrained optimizer. They are tested with clearly synthetic software data only. They are not an alternative admission route and are not remotely callable. No current covariance, mean vector, probability or portfolio is invented to make a demonstration pass. RAMA-X has a typed blocked interface; a complete deployment adapter is not claimed.

Snapshots use the existing provider lock while reading source state, mapped quotes and the authorized account. A separate evaluator lock serializes explicit evaluations, duplicates and history reads. Each snapshot carries quote IDs, current keys/ISINs and trade/provider/receive timestamps. Authentication/socket/session/generation/freshness checks are inherited and rechecked. Non-eligible instruments remain explicit rows. Source diagnostics can exist while features remain missing.

The decision ID binds the request, evaluation time and snapshot hash. Duplicate request IDs return the exact original immutable decision, without re-evaluation or an execution right. The UI labels saved timestamps and does not represent cached results as freshly revalidated. Retention is 50 decisions per process; evicted requests can be evaluated again. There is no durable cross-process idempotency claim because no order is sent. Restart clears history. No source polling, strategy timer, scheduler or market-open evaluator was added. The existing app's provider connection and market display are unchanged.

The new built HTML imports the real terminal and B4.7/B4.8 additions, extends shared navigation and portals the Live Strategies page into its existing main region. Its five panels use only the new API. Original synthetic, authorized quote and historical market modes remain distinct; Live Strategies always inspects the authorized adapter regardless of the display mode. Earlier research demo entrypoints and seals are untouched.
''')
    schema=__import__('paper_trading.live_strategies',fromlist=['ShadowDecision']).ShadowDecision.model_json_schema()
    save('shadow_decision_schema.json',schema)
    report('SHADOW_DECISION_SCHEMA.md', '''# Shadow decision contract

The exact typed JSON schema is in `shadow_decision_schema.json`, generated from the frozen-extra-fields Pydantic models in `live_strategies.py`. The request accepts only `request_id` (8–64 alphanumeric/underscore/hyphen characters). No browser-supplied evidence, model, order, mode or execution flag is admitted.

A decision includes schema/strategy version, request/decision IDs, evaluated-at timestamp, source-snapshot SHA256, source connection/auth/session state, per-instrument current identity, genuine provider attribution and three observation timestamps, authorized virtual portfolio epoch/revision/cash/holdings, per-strategy status/reasons/feature requirements and pinned model path/version/hash. `market_session` is null without an eligible current source session; `candidate_local_date` is only an Asia/Kolkata date. `data_availability_cutoff` is null when no history is admitted.

Forecast/ranking, HMM probability, covariance and target fields remain null unless genuinely computable; all are null in current production. Proposed orders are empty. Missing values are not zero forecasts or all-cash model targets. Execution count is constrained to literal zero, mode to SHADOW_ONLY, genuine-evidence flag to false and brokerage-execution flag to false. Current statuses distinguish source, freshness, closed session and missing-history refusal; the complete reasons also retain model incompatibility and unit/action/publication requirements.

The archived snapshot in `validation_shadow_snapshot.json` is a real diagnostic from a disabled-provider local app. It contains no market forecast and is not prospective research evidence. Synthetic test fixtures are not included in the production decision store.
''')
    report('MODEL_READINESS_MATRIX.md', '''# Per-strategy readiness

| Strategy | Implemented code | Available frozen model | Complete PIT features | Qualified live eligibility | Shadow evaluation | Supervised virtual execution | Real brokerage execution |
|---|---|---|---|---|---|---|---|
| RAMA-Rank | Typed admission/status + tested exact Ridge numerical adapter | Yes, pinned 2023 Ridge and feature protocol; current compatibility unqualified | No | BLOCKED | Yes, explicit blocked diagnostics | Disabled | Technically absent |
| RAMA-Rank + Markowitz | Typed admission + existing constrained solver adapter | Ridge and archived calibration exist; current calibration/risk applicability unqualified | No | BLOCKED | Yes, explicit blocked diagnostics | Disabled | Technically absent |
| HMM-conditioned Markowitz | Typed admission + existing forward-filter and solver adapters | Archived parameters/scalers exist; current terminal/basis compatibility absent | No | BLOCKED / probabilities NOT_ESTIMABLE | Yes, explicit blocked diagnostics | Disabled | Technically absent |
| RAMA-X combined | Typed blocked interface; no replacement heuristic or claimed current X4 deployment adapter | Historical components exist; complete qualified current deployment bundle absent | No | BLOCKED_MODEL_INCOMPATIBILITY plus missing inputs | Yes, explicit blocked diagnostics | Disabled | Technically absent |

Production presently computes source/identity/freshness/session eligibility, snapshot hashes, frozen-source bindings and refusal diagnostics. It computes no current model forecast, ranking, HMM probability, covariance, target or order. Numeric adapters were exercised only on synthetic fixtures. SHADOW_READY is not claimed for any strategy. Genuine prospective evidence, statistical promotion and paper execution are separate gates; no change to one is inferred from implementing this page.
''')
    report('PAPER_ORDER_SAFETY.md', '''# Shadow and paper-order safeguards

There is no strategy execution route, permission flag, submit call, broker client, transaction mutation or automatic consent flow. The only new POST evaluates admission. Attempts to execute, approve, activate, collect or submit orders under the strategy namespace are refused. Extra request fields are rejected. Source/model/control hash drift refuses the result. The existing manually operated paper-order route remains available under its original separate controls; the new page never calls it.

Every source reference is checked against the actual provider mapping/expiry, auth/socket state, current instrument key/ISIN/EQ series, Upstox/source/quality tags, three nonfuture timestamps within 30 seconds, current connection generation and the provider's session/CAS/pre-open eligibility. An unknown, disconnected or closed session does not become eligible from a wall-clock weekday guess. An incomplete universe stays explicit.

The pure proposed-order adapter requires an initialized authorized portfolio snapshot, no pending reservations, valid integer long-only holdings, complete aligned qualified quotes, finite nonnegative targets, maximum 10% stock weight and at least 10% cash. It floors share quantities, computes target/current weights and indicative notional, and charges a conservative illustrative fee (default 50 bps per traded side). Sell proposals sort before buys. It never alters cash or holdings. The adapter checks cash including fees, post-cost exposure/concentration, stock HHI ≤ 0.09, a 0.1% NAV rebalance threshold, at most 100,000 shares or ₹100,000 per order, at most 10% NAV per order, and at most 20% half-L1 distance including cash. Any failure suppresses the entire proposal, with no partial or equal-weight fallback. These are conservative local preview limits, not new financial claims.

The solver preserves 90% equity/10% cash, 10% caps and 20% target-distance limit. An all-cash account cannot immediately deploy 90% while satisfying a 20% turnover cap. That case explicitly fails; no automatic bootstrap exemption or silent constraint relaxation was added.

All current target/order outputs are absent because inputs are unqualified. Numeric preview tests are synthetic and do not establish executable-price quality. LTPC has no guaranteed executable bid/ask/spread/impact model. Future supervised virtual execution requires a separate explicit approval and a reviewed bridge into the original ProviderAccount order workflow, with fresh source/session/identity/account-revision validation, consent, fees and durable order idempotency. A cached shadow request grants none of those rights. Real brokerage execution remains outside this integration entirely.
''')
    report('VALIDATION_RESULTS.md', '''# Validation results

| Check | Passed | Failed | Scope |
|---|---:|---:|---|
| New Python/API | 58 | 0 | Source/identity/freshness/session, missing history/universe, availability cutoffs, exact frozen arithmetic, HMM causal prefix, solver feasibility, order-preflight refusals, bounded/idempotent requests, hash/control drift, no execution, preservation |
| Existing app regression suite | 152 | 1 | B0/B2/B3/B3.1; the sole failure is the older B0 `.gitignore` preservation snapshot |
| Frontend Node | 97 | 0 | 93 retained tests plus 4 new source/interface contracts |
| Real Firefox | 21 | 0 | Actual terminal, five shadow panels, explicit evaluation, blocked results, old routes, retained history, source labels, desktop/mobile layout, no execution POST or JS runtime errors |

TypeScript and the additive production build pass. Deterministic replay and duplicate requests return identical results for identical injected clock/input/request; frozen Ridge arithmetic is independently recalculated and causal HMM prefixes are invariant to later fixture changes. No synthetic fixture is market evidence. There was no authorized live-input model end-to-end success; all current strategies remain blocked.

The regression failure is `test_every_pre_b0_file_preserved`: B0 expected `.gitignore` SHA256 `3f67a50b515f2faaafd57ea96f30c2370a41c65a4656d4c35b6ec4b079128411`; existing bytes hash to `60a7d47387e4bb3418cd9d1882aa2705d70e2cabf560993a6bf054ea63ebb355`. Its modification time is 23 October 2026, before this mission's 30 October baseline. It was not edited or restored. `legacy_regression_drift.json` records the evidence. This is a retained regression failure, not a new integration failure or a blanket all-tests-pass claim. The mission-specific 6,555-file baseline and the prior HMM completion seal pass.

Initial development receipts remain: a missing parent scratch directory caused fixture setup errors and an exactly-on-threshold test fixture was corrected to a genuinely sub-threshold integer-share case. Later decisive receipts are `python_decisive.xml`, `frontend_tests_final.log`, `typescript_final.log`, `frontend_build_final.log` and `browser/browser_receipt.json`; repeated runs are not pooled as additional tests. Existing Starlette/httpx deprecation and dependency bundler warnings are retained; no dependencies changed.

Validation used the actual integrated app with explicit disabled provider Settings and isolated task account databases. Credentials were not loaded, provider sockets were not opened and no real observations were consumed. Two real-browser runs each deliberately clicked one evaluation: two memory-only decisions / eight blocked strategy results in total, zero targets or virtual/broker orders. Only the latest process snapshot remains in `validation_shadow_snapshot.json`; the earlier run is separately retained. The task server and Firefox were stopped after validation.

Commands from repository root (use fresh scratch/receipt filenames on future reruns):

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_live_paper_integration/v1/test_shadow.py research/rama_live_paper_integration/v1/test_api.py
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider paper_trading/tests/test_b0.py paper_trading/tests/test_b2.py paper_trading/tests/test_b3.py paper_trading/tests/test_b3_1.py
PYTHONPATH=. .venv/bin/python -B research/rama_live_paper_integration/v1/verify_browser.py
PYTHONPATH=. .venv/bin/python -B research/rama_live_paper_integration/v1/finalize.py --verify
```

Browser verification needs the disabled-provider validation server in the demo guide. From `paper_trading/frontend`, the executed frontend commands were `npm test`, `./node_modules/.bin/tsc --noEmit`, and `./node_modules/.bin/vite build --config vite.live-strategies.config.ts`. The original distribution was not rebuilt. Rebuilding the sealed new output later requires a new version or subsequent integrity verification.
''')
    report('PRESERVATION_REPORT.md', f'''# Preservation receipt

All **{state['protected_files']:,}** files in this mission's protected baseline match; all **{state['runtime_files']}** pre-existing runtime files and their file set remain unchanged. Earlier research/source/distribution files and the prior HMM contribution completion seal pass. This mission adds 14 source files and one output namespace, with no existing file edits. Exact paths and hashes are in `CHANGED_FILES.json`.

Genuine ledger: **47 events**, head `{state['ledger']['head']}`; genuine predictions **0**, outcomes **0**; recorder **OFF / paused**. Candidate 9 remains inactive, unregistered and unapproved; no collection, capture, registration, activation or scheduler was installed. Frozen Ridge SHA256 `{state['frozen_Ridge_sha256']}` and candidate protocol `{state['candidate_protocol_hash']}` are unchanged. The new interface refuses if its pinned controls, active registry or genuine-ledger bytes drift.

Credential contents were not read, hashed or altered. `.env` inode, size, modification timestamp and mode match the initial metadata. No provider permission or mapping was changed. Diagnostic account files live only in this task's `validation_account/` and `scratch/`; they are not genuine research evidence. No diagnostic history is written to a prospective ledger. The browser's original synthetic market display remains explicitly synthetic and never supplies the shadow evaluator.

The prior B0 `.gitignore` snapshot mismatch is recorded separately, with a pre-mission modification timestamp. It was not repaired or relabeled a passing legacy test. Other previously documented research provenance/cache/packaging limitations remain; a content seal does not authenticate original source publication or authorize trading.

Both task browser contexts and the validation server were stopped. No virtual or real orders, current market-model forecasts, new HMM/Ridge fits, external submissions or purchases occurred.
''')
    report('FACULTY_LIVE_DEMO_GUIDE.md', '''# Faculty demo and startup

The new entrypoint runs the **existing QuantLab application**, including its original account/provider/research API chain and React terminal. The built frontend is served by the same backend, so no second frontend process is needed. The original startup entrypoints and builds remain unchanged.

Normal private-provider startup from the repository root:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.live_strategy_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/live-strategies**. This factory uses the existing application's private settings and authorized-provider connection path. It does not change credentials or entitlements. A connected quote feed still leaves model decisions blocked until history and compatibility requirements are met. No strategy evaluation runs at startup. Existing manually operated paper controls retain their separate contracts.

For the same credential-free, disconnected demonstration used in validation:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn research.rama_live_paper_integration.v1.serve_validation:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Use one server at a time. This second command deliberately disables provider settings and uses isolated account databases; NOT_CONFIGURED there is not a diagnosis of the private `.env`. Open the same URL. Backend and frontend both use the existing permitted localhost port 8000. The prebuilt frontend files are under this output's `web/`; original frontend assets remain intact. Stop with Ctrl-C. Neither command starts a strategy scheduler or enables strategy execution.

Suggested review: open Live Strategies; identify SHADOW_ONLY and the authorized-source status separately from the market-mode banner. Click **Evaluate shadow now** once. Inspect four blocked decisions and exact history/model reasons. Visit HMM Regime (no current probabilities), Portfolio Targets (no invented allocation), Paper Trade Preview (no instructions), and Strategy Monitoring (memory-only diagnostic). Show source timestamps/current identities and the pinned model hashes. Navigate to Markets/Portfolio/Orders/Quant Lab to demonstrate the original workspace remains present. Initializing a virtual account is unnecessary for this blocked demonstration.

Explain that the 33-date historical experiment established allocation changes, with opposite estimated-risk conclusions under the two common covariance models. It established no independent risk reduction or improved returns. Neither a current quote nor a high archived HMM probability upgrades that result.

Before supervised virtual trading: provide a reviewed read-only history-admission adapter; qualified completed bars/calendar/availability/revisions/action/unit/identity evidence; supported frozen universe/feature basis; applicable return calibration and risk inputs; a continuous same-model HMM path or an explicitly separately reviewed model plan; and a complete RAMA-X deployment bundle where used. Resolve the 90%-deployment/20%-turnover feasibility issue without an automatic exemption. Then separately approve a supervised virtual-execution bridge preserving the existing consent/revalidation/idempotency controls. Recorder activation, model fitting and real brokerage execution are not prerequisites implicitly authorized by this package.
''')
    report('FINAL_STATUS.md', '''# Integrated SHADOW_ONLY interface complete; current models blocked

Live Strategies is integrated into the actual Upstox-capable QuantLab FastAPI/React workspace. It exposes four typed strategy admission results, source freshness/identity/timestamps, pinned model requirements, explicit-trigger idempotent shadow evaluation, five frontend panels and memory-only history limited to 50 decisions. All original source files, builds and research results remain unchanged.

**What actually runs on current admissible inputs:** no current market-model computation. The integration computes source eligibility, source/control hashes, snapshots and blocked diagnostics. Frozen Ridge/causal HMM/Markowitz/proposed-order numeric adapters pass synthetic software checks; they are not invoked on unqualified current inputs. RAMA-X exposes a blocked contract, with no substituted heuristic or claimed complete deployable current X4 adapter.

**Current blockers:** no admitted PIT daily-history adapter or complete current feature cross-section; unresolved publication/revision/action/unit/identity/basis and calendar evidence; no qualified current Rank-return calibration/risk pool, HMM terminal/history compatibility or complete X4 deployment bundle. Archived 2023 predictions remain historical. Tokens and LTPC observations cannot replace these prerequisites.

**Observed mission activity:** disabled-provider validation consumed zero actual Upstox observations. Two real-browser evaluations across two runs generated two memory-only shadow decisions, containing eight blocked strategy results. No targets or proposed market orders were generated. Synthetic fixture evaluations are separately labeled software tests. Virtual orders executed: **0**. Brokerage orders executed: **0**. New fits: **0**. No prospective registration, approval, collection, capture, scheduling or activation occurred.

**Validation:** 58 new Python tests pass; existing app regressions pass 152 and fail one pre-existing B0 `.gitignore` snapshot check. Python total 210 passed / 1 known legacy failure. Frontend 97 passed / 0 failed; Firefox 21 passed / 0 failed; TypeScript, production build, deterministic fixture replay and mission preservation pass. The legacy failure is retained and documented, not silently excluded. The task server and browser are stopped.

**Preservation:** 6,555 protected files and all 130 original runtime files match. Genuine ledger remains 47 events with original head, zero predictions/outcomes, recorder OFF and candidate 9 inactive. Credential contents were not read or changed. There are 14 added source files and no existing source edits; see CHANGED_FILES.json. Readiness matrix, exact startup commands, model requirements and future supervised-paper prerequisites are in the accompanying reports.

**Scientific decision:** a truthful, operational shadow interface is available. None of the four strategies is qualified for current forecasting, target construction or paper execution. HMM allocation changes remain demonstrated historical computational effects; independent risk reduction and improved returns remain unestablished.
''')
    excluded={'scratch','validation_account','vite-cache','__pycache__'}
    paths=[ROOT/p for p in SOURCE_FILES]+[p for p in OUT.rglob('*') if p.is_file() and not any(x in p.parts for x in excluded) and p.name not in ('completion_receipt.json','finalization.log')]
    save('completion_receipt.json',dict(schema='RAMA_LIVE_SHADOW_INTEGRATION_V1',sealed_at_utc=datetime.now(timezone.utc).isoformat(),
        sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(paths))},excluded_ephemeral_directories=sorted(excluded),
        excluded_in_flight_log_files=['finalization.log'],
        state='INTEGRATED_SHADOW_ONLY_CURRENT_MODELS_BLOCKED',all_tests_pass=False,known_legacy_failures=1,
        new_alpha_claim=False,execution_authorized=False,credentials_read=False))
    verify()

if __name__=='__main__':
    if sys.argv[1:]==['--verify']:verify()
    elif not sys.argv[1:]:main()
    else:raise SystemExit('Use --verify for read-only checks')
