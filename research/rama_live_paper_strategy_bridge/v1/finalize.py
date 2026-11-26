"""Write finite operational verdicts and seal this additive bridge."""
import csv,json,sys
from datetime import datetime,timezone
import xml.etree.ElementTree as ET
from .preserve import ROOT,OUT,read,sha,verify as preserved
from paper_trading.paper_strategy_bridge import bindings,strategy_window

SOURCE=['research/rama_live_paper_strategy_bridge/v1/'+n+'.py' for n in ['preserve','bind','test_bridge','serve_validation','browser','finalize']]+[
 'paper_trading/paper_strategy_bridge.py','paper_trading/paper_strategy_bridge_api.py',
 'paper_trading/frontend/src/paper-strategy-bridge.js','paper_trading/frontend/tests/paper-strategy-bridge.test.mjs']
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def tests(name):
    r=ET.parse(OUT/name).getroot().find('testsuite')
    return {k:int(r.get(k,'0')) for k in ['tests','failures','errors','skipped']}
def verify():
    state=preserved();seal=read(OUT/'completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items() if sha(ROOT/p)!=h]
    if bad:raise ValueError('BRIDGE_SEAL_CHANGED:'+repr(bad))
    print(json.dumps(dict(status='PASS',protected_files=state['protected_files'],runtime_files=state['runtime_files'],
        sealed_files=len(seal['sha256']),ledger=state['ledger'],virtual_orders_this_mission=0,
        execution_enabled=False,completion_sha256=sha(OUT/'completion_receipt.json'))))
def main():
    state=preserved();b=bindings();now=datetime.now(timezone.utc)
    new=tests('python_tests_decisive.xml');old=tests('regressions_final.xml');browser=read(OUT/'browser/browser_receipt.json')
    assert new==dict(tests=50,failures=0,errors=0,skipped=0)
    assert old==dict(tests=64,failures=0,errors=0,skipped=0)
    assert browser['passed']==16 and browser['failed']==0
    assert 'pass 103' in (OUT/'frontend_tests_final.log').read_text()
    assert 'built in' in (OUT/'frontend_build.log').read_text()
    account=read(OUT/'existing_account_read_receipt.json')
    assert sha(ROOT/account['path'])==account['sha256']
    status=dict(evaluated_at=now.isoformat(),source_cutoff='2026-10-30',intended_session='2026-11-02',
        session_reasons=strategy_window(b['strategies']['S1'],now),mode='PREVIEW_ONLY',execution_enabled=False,
        actual_Upstox_quotes_consumed=0,new_provider_requests=0,positive_quote_fixtures='SYNTHETIC_TEST_ONLY',
        actual_authorized_account_read_only=account['initialized'],existing_orders=account['existing_order_count'],
        new_virtual_orders=0,new_real_orders=0,new_genuine_writes=0,new_inference=0,model_fits=0,
        automatic_collection=False,provider_loop_started=False,credential_read=False)
    save('mission_receipt.json',status);save('preservation_receipt.json',state)
    save('validation_receipt.json',dict(new_python=new,retained_python=old,python_passed=114,
        frontend_passed=103,addon_recheck_passed=3,addon_recheck_not_pooled=True,typescript='PASS',vite_build='PASS',
        browser_passed=16,browser_failed=0,js_syntax='PASS',validation_server_closed=True,
        synthetic_positive_fixtures=True,actual_provider_quotes_consumed=0,new_virtual_orders=0))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCE,existing_files_modified=[],
        sha256={s:sha(ROOT/s) for s in SOURCE},prior_dashboard_bundles_unchanged=True))
    inventory=read(ROOT/'outputs/rama_live_hmm_qualification/v1/stock_scope_inventory.json')
    original=[r['symbol'] for r in inventory];current=[r['symbol'] for r in inventory if r['current_cutoff_valid']]
    outside=[s for s in original if s not in current]
    import pandas as pd
    risk=pd.read_csv(ROOT/'outputs/rama_live_s2_final_qualification/v1/FINAL_QUALIFIED_RETURNS.csv',index_col=0).dropna().index
    coverage=pd.read_csv(ROOT/'outputs/rama_live_hmm_qualification/v1/THIRTY_STOCK_DATE_COVERAGE.csv')
    missing=coverage[coverage.session.isin(risk)&(coverage.qualified_stock_returns<30)]
    assert len(missing)==374
    missing.to_csv(OUT/'HMM_MISSING_RISK_DATES.csv',index=False)
    save('HMM_FINITE_EVIDENCE_PLAN.json',dict(original36=original,current15=current,scope_extension21=outside,
        reuse_source_scope=['2026-01-16','2026-10-23'],source_missing_risk_dates=374,
        continuation_start_after='2023-12-29',required_through='2026-10-30',
        uncovered_calendar_prefix=['2024-01-01','2024-05-01'],minimum_current_additional_names=15,
        minimum_return_basis=30,parameters_unchanged=True,acquisition_executed=False))
    report('STRATEGY_TARGET_BINDINGS.md',f'''# Qualified S1 and S2 targets bound to immutable evidence

S1 uses the saved frozen Ridge inference at **2026-10-31T06:20:01.902492+00:00**. Its deterministic score/symbol Top 10 receive 9% each and cash 10%; zero-weight members remain in the exact 15-stock identity universe. No scores or features were invented and no model was called again. S2 uses the saved **2026-10-31T08:02:19.013760+00:00** solve, its exact full-precision weights, 10% cash, frozen calibration/mean vector and 537-row covariance provenance. Long-only, 90% equity and 10% per-stock bounds are verified.

Both retain cutoff **30 October 2026** and intended session **2 November 2026**. The Ridge canonical hash is `{b['strategies']['S1']['model_hash']}`. The exact processing versions, 15 ISIN/instrument keys, timestamps, weights, common-matrix comparison and source hashes are in `target_bindings.json`. Its pinned SHA256 is `{sha(OUT/'target_bindings.json')}`. The runtime validates that file, all bound artifact hashes and the existing frozen-model/prospective control pins before serving a target or preview. Predecessor seals were verified at entry and remain byte-identical.

Actual QuantLab integration is `paper_trading.paper_strategy_bridge_api:create_app`, composed over the existing account/provider/React application. It adds a view and preview endpoint without changing the existing sealed bundles or APIs on disk. The bridge can select only the existing **AUTHORIZED_LIVE** isolated account; it cannot consume the separate synthetic account. S3 and S4 have null targets and explicit blockers.
''')
    report('VIRTUAL_ORDER_PREVIEW_SCHEMA.md','''# Preview contract and arithmetic

`GET /api/v2/paper-strategy-bridge` returns sealed targets/provenance, account initialization/epoch/revision, provider state, common-matrix S1/S2 estimates and the disabled supervised-execution contract. `POST /api/v2/paper-strategy-bridge/preview` accepts only `request_id`, `strategy` (S1–S4), `account_id=AUTHORIZED_LIVE`, `epoch` and `revision`. It requires the existing `X-B0-Local: 1` header, localhost/origin guard and a maximum 2,048-byte body. Clients cannot upload prices, scores, identities, targets, features, approvals or execution flags.

The server snapshots the existing provider and account under their lock. Its existing quote port verifies mapping expiry, authentication, connection, provider generation, regular session/pre-open/CAS status, Upstox private LTPC provenance, EQ identity and all three quote timestamps. The bridge additionally compares ISIN/key with the frozen admitted target, requires a quote ID and positive integer-paise price, and independently rejects stale/future timestamps beyond 30 seconds. Unqualified holdings or prices block valuation; no synthetic fallback or historical price is used.

NAV = cash + marked holdings. Whole-share target = floor(target weight × NAV / price). Difference from current quantity yields hypothetical SELLs first, then BUYs. Existing `engine.fee` rounds the account's configured 0–100 bps fee upward to paise. Cumulative available funds, reservations, final NAV/cash, 10% cash reserve, post-cost 10% position cap and stock HHI ≤ 0.09 are checked. Original operational limits remain: quantity ≤ 100,000, notional ≤ ₹100,000, per-order NAV fraction ≤ 10%, minimum rebalance 0.1%, maximum target distance/one-way reallocation 20%. No fee-driven target rescaling, staged deployment or limit relaxation is invented. The existing frozen preview preflight is cross-checked; its refusal is preserved as a reason.

Response includes proposal/source-snapshot hash, calculation time, target/provenance, before/after hypothetical account, whole-share quantities, quote references/ages, fees, drift, residual cash, concentration, turnover and per-order/portfolio reason codes. Both S1 and S2 effects use the same account/quotes. Missing required inputs produce null effects and no trades. Guard-failing arithmetic remains visibly non-executable. Execution authority is always DISABLED, all order flags false and executed orders zero.

Idempotency binds the exact request, account epoch/revision/cash/holdings and quote/session evidence. Identical still-valid replay returns the original result; changes or aged quotes require a new review/request. Retention is bounded to 50 memory-only previews. No proposal is a settlement request or future approval token.
''')
    report('S1_S2_PAPER_PREVIEW_VERDICT.md',f'''# Integrated; current real-quote proposal unavailable

S1 and S2 targets are integrated into the actual Live Strategies interface. The integer proposal engine passes synthetic positive-path API and arithmetic checks, including same-snapshot paired previews, rounding, fees, cash conservation and guard failures. This is software validation, not a real-quote execution qualification.

Actual assessment: **{now.isoformat()}**. The saved intended session is **2 November 2026**. Current temporal reasons: `{status['session_reasons']}`. Today is outside that session; refreshing does not turn the saved signal into a later-session signal. Within 2 November's regular session, eligibility also requires actual provider-verified continuous-market status and fresh compatible quotes. At/after 15:30 IST it expires for this workflow; no same-day or later replay can silently claim fresh inference.

**No new Upstox quotes or requests were consumed.** Browser validation used provider-disabled settings and isolated scratch accounts, with no synthetic quotes admitted to the strategy bridge. Its account-uninitialized result describes that validation account. Separately, the default existing AUTHORIZED_LIVE account was inspected via immutable read-only SQLite: initialized **{account['initialized']}**, existing orders **{account['existing_order_count']}**, quote rows read **0**. Its balances/holdings were not changed. That historical order is not an order executed by this mission; every mission order count is zero.

Real-input quote qualification remains unavailable. The bridge reads an existing authenticated provider snapshot and deliberately does not start the inherited background provider loop. A running host with an authorized connected snapshot can supply the existing port; this standalone composition alone does not acquire fresh quotes. A separately scoped, user-triggered bounded quote-observation path is remaining operational work if no such host is connected. Existing cached/stale prices cannot be substituted.

The 90% initial deployment from cash fails the unchanged 20% distance guard; the saved S1-to-S2 target difference is about 25.33%, also above 20%. An initialized account does not remove these gates. All displayed trades remain hypothetical/non-executable even if arithmetic and provider inputs pass.
''')
    report('EXECUTION_READINESS_AND_AUTHORIZATION.md','''# PREVIEW_ONLY; supervised virtual execution disabled

The current implementation permits explicit calculations only. Every new execute/activate path and the inherited `/api/v1/orders` and `/api/v2/orders` POSTs is denied with 403 in this composition. No live brokerage endpoint is present in the bridge. There is no activation flag, scheduler, market-open trigger, recurring rebalance or order loop. The inherited automatic provider lifespan is disabled; normal startup may load the existing secure backend settings but starts no upstream collector. Validation did not load credentials.

Separate explicit user authorization is required before operational supervised virtual execution. After that authorization, a reviewed implementation must connect only the existing isolated `/api/v2/orders?mode=AUTHORIZED_LIVE` service and retain its `AuthorizedOrder` acknowledgement, accepted price, epoch and idempotency contract. Every batch and every order needs explicit confirmation; quote identity/age/current price/provider generation, continuous market status, account revision/epoch, reservations/funds and all unchanged portfolio guards must be revalidated immediately before submission. A stale quote/revision must force another review. Partial fills or failures need an explicit stop/reconcile contract rather than a blind batch retry.

The current JSON contract exposes these requirements, but there is intentionally no enabled settlement adapter. Remaining work is valid-session source-qualified quotes (or an explicit bounded observation integration), an eligible isolated account valuation and guard-compatible rebalance, then separately authorized settlement integration and validation. A 90% cash deployment cannot be approved through a 20% guard by clicking confirmation. Changing any strategy/session/guard policy is outside this mission. Genuine recorder, candidate 9 and registration approvals remain untouched.
''')
    report('HMM_30_STOCK_UNBLOCKING_PLAN.md',f'''# Finite HMM evidence and admission plan; S3 remains BLOCKED

Frozen original observation universe (36): **{', '.join(original)}**.

Current qualified S2 histories (15): **{', '.join(current)}**.

Remaining original names needing source-scope extension (21): **{', '.join(outside)}**. Existing saved B48 evidence supports all 36 source scopes only within 16 January–23 October 2026, subject to its action masks; 33 was its old Rank-feature-eligible count. Reuse these exact histories/masks, not a blanket new download. Current S2 supplies the longer 15-name suffix. No newly sufficient saved evidence was discovered beyond that already audited support.

The retained 621-date suffix has 188 dates with at least 30 qualified returns and 169 complete three-component features, last supported 23 October. Of 537 S2 covariance dates, 374 lack the 30-stock return basis; all exact known dates/counts are exported to `HMM_MISSING_RISK_DATES.csv`. The other 163 do not independently establish their causal states. The five regular sessions 26–30 October have only 15 names. The uncovered full-clock prefix 1 January–1 May 2024 is outside the retained suffix, not an invented empty observation interval.

Finite work sequence:

1. Bind the frozen 2023 two-state model/scaler and its 29 December 2023 terminal candidate to the already preserved hashes; obtain an independently justified full trading-session clock and source-qualified continuation after that date through 30 October 2026. Do not invent a new start/stationary prior or relabel unqualified history as missing emissions.
2. Prepare a source/date matrix for the 21 scope-extension names, reusing all supported cells and independently documenting genuine unavailable emissions/action masks. At least 15 additional current names must qualify, and at least 30 original-universe returns must support each relevant market feature. The exact feature is all qualified available names in the original 36, not a convenient selected 30.
3. Use a permitted private source route: user-supplied official/authorized exports or bounded approved provider retrieval, with source URLs/receipts, retrieval and availability times, hashes, stable revisions, complete calendar coverage, scoped ISINs/actions/share units and compatible raw-price conventions. Source rights and historical identities must be independently evidenced; a matching present key is insufficient. Existing missing cells determine finite per-name/date acquisitions; acquire no broad market archive or unattended feed. An independently captured exact frozen feature sequence is admissible only with equivalent population/scaler/source provenance.
4. Recompute the exact equal-weight market return, sample cross-sectional dispersion and log of 20 consecutive sample market-return SDs, in frozen order and training-only normalization. Verify availability before the intended decision, no future smoothing, and the same-model chronological continuation. Known missing emissions follow the original marginal/transition-only filter, without reset; unsupported data cannot use that exception.
5. Admit causal state weights on the exact 537 risk dates; require at least 126 matched rows and per-state mass/effective support at least 50. Only then test conditioned covariance PSD/alignment and the unchanged one-step-ahead mixture and allocator once. Disclose covariance-derived regularization-reference changes. If evidence arrives after this intended session, qualify a new actual current cutoff rather than backdate a current result.

No acquisition, filter, fit, covariance construction or S3 solve occurred here. `HMM_FINITE_EVIDENCE_PLAN.json` provides machine-readable scopes and names. S3 probabilities and weights stay null.
''')
    report('RAMA_X_REMAINING_REQUIREMENTS.md','''# RAMA-X S4 remains a separate blocked research strategy

No S4 target, score, return forecast, regime proxy or substitute covariance is constructed. Existing RAMA-X evidence and research specifications remain preserved. Official source-content recovery does not itself establish historical publication availability, revision/correction completeness, identity continuity, compatible volume/share units, permission to collect, or alpha.

Resolve the existing authorized source/delivery route and frozen publication/correction/identity/volume-unit qualification gates, then the scoped scientific design and precision requirements. Any matched experiment must follow its frozen chronological validation and eligibility requirements. This operational S1/S2 preview neither approves RAMA-X forward capture nor promotes its scientific status. No broad acquisition, architectural rewrite, training, signal, genuine outcome or trading was performed for S4.
''')
    report('FACULTY_LIVE_STRATEGY_DEMO.md','''# Demonstrate the real strategy bridge without executing

Start the existing QuantLab composition with the command below, then open Live Strategies. Select S1 or S2 and review the exact saved inference time, 30 October cutoff, 2 November intended session, identity-bound target weights and 10% cash. The account selector exposes the separate authorized virtual account; the website's synthetic workspace is not a quote source for these strategies.

Click **Validate quotes and preview virtual trades**. This is an explicit calculation, not an order. If the intended session, account or authenticated provider observations are unavailable, show the exact reasons and absent trade effects. With independently admitted fresh quotes, the engine calculates whole shares, hypothetical SELL/BUY differences, fees, funds, residual cash and concentration/turnover warnings. Positive examples were tested with explicitly synthetic software fixtures only; no real-input proposal was fabricated for today's closed/non-intended session.

Compare S1/S2 under the same saved covariance and means. Daily estimated volatility is approximately 0.803210% versus 0.708320%; expected daily active price-return estimates are 0.046163 versus 0.022748 bp. These are model estimates, not realized alpha; S2 is not unconditionally superior. The 25.33% target-to-target reallocation is not an account trade or fee claim. Inspect each target against the same account/quote snapshot in the paired preview.

Select S3/S4 to show their distinct scientific prerequisites and null targets. Execution authority stays DISABLED; do not click old account/order actions to try to bypass it. This composition rejects order POSTs. There is no provider/background strategy startup, fit, recorder activation or recurring rebalance.

From the repository root:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.paper_strategy_bridge_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Page: **http://127.0.0.1:8000/live-strategies**. The production TypeScript/Vite build was validated into this mission's isolated `frontend_build/`; the application reuses the existing sealed website and serves the small new module directly. It is the existing QuantLab account/provider application, not a second demo. No server is left running by this mission.
''')
    report('VALIDATION_RESULTS.md','''# Focused validation passed

- **114 Python tests passed:** 50 new bridge/API checks and 64 retained HMM/S2 saved-result regressions, zero final failures.
- **103 frontend tests passed**, including three new add-on checks. A final three-check add-on rerun after display changes passed; it is not added to the 103 count.
- **TypeScript `tsc --noEmit` passed** and the Vite production build passed in the isolated output directory. Existing sealed frontend bundles were not overwritten. JavaScript syntax passed. Existing motion-module bundler warnings and the Starlette/httpx deprecation warning are retained in logs.
- **16 actual Firefox checks passed**, including S1/S2 explicit previews, saved timestamps, identity-bound weights, S3/S4 blockers, disabled execution, mobile/desktop widths, preserved navigation, four explicit preview POSTs, no order POSTs and no JavaScript errors. Screenshots and network events are retained.

Coverage includes exact artifact binding/drift rejection, stale/current session boundaries, current ISIN/key/source/quality/series checks, quote timestamps, account initialization/epoch/revision, virtual capital, floor rounding, fees/funds/cash conservation, post-cost cap/HHI, threshold/size/turnover guards, deterministic replay/conflicts/aging, memory retention, and no mutation or enabled settlement. Positive quote/portfolio paths are synthetic software fixtures only; the browser admitted no synthetic quotes to the strategy bridge. Tests intercept order/provider-loop operations; no new strategy inference, fit or real quote acquisition was required.

Initial Python validation had seven failures: missing existing local-write header in the client/UI and an incorrectly constructed fee-reserve fixture. The header integration and fixture were corrected; the decisive run adds further port/identity checks and passes 50 tests. An initial regression invocation used the wrong import mode and failed collection; the final `--import-mode=importlib` run passes 64. An initial mobile browser overflow was fixed with scoped wrapping and responsive sizing; the final 16 checks pass. Earlier logs are retained, not counted as passing runs. No repository-wide test claim is made.
''')
    report('PRESERVATION_REPORT.md',f'''# Preservation verified

**{state['protected_files']:,} inherited protected files** and **{state['runtime_files']} runtime files** match their task-entry hashes. The HMM completion seal and all earlier S1/S2 models, inference results, source panels, covariance/calibration files, scientific reports and preserved UI bundles are unchanged. Ten additive source files and their hashes are listed in `CHANGED_FILES.json`. New outputs are isolated here; validation databases/builds have their own namespace.

Genuine ledger remains **47 events**, head `{state['ledger']['head']}`, **zero genuine predictions and outcomes**. Recorder OFF/paused; candidate 9 inactive; registration and approvals unchanged. The secure `.env` metadata and all preserved credential bytes remain unchanged; no credential values were loaded by validation or logged. Normal later application startup retains its existing backend-only configuration loader.

Default authorized account inspection was immutable/read-only, with its prior one order preserved. No account creation/reset, cash/holding adjustment or order was performed on it. Scratch accounts were used for software/browser checks only. New virtual orders **0**, brokerage orders **0**, genuine writes **0**, model fits **0**, new S1/S2/S3 inference/solves **0**, new provider requests **0**. No unattended collection, scheduler, execution activation or source-permission change occurred. The owned validation server and browser are stopped.

`preservation_receipt.json` and `completion_receipt.json` bind exact evidence. Browser/test scratch databases and Python caches are excluded from this new mission seal; original runtime files remain covered by the preservation baseline. Reverify with `PYTHONPATH=. .venv/bin/python -B -m research.rama_live_paper_strategy_bridge.v1.finalize --verify`.
''')
    report('FINAL_STATUS.md',f'''# PREVIEW_ONLY — S1/S2 integrated; execution DISABLED

Assessment **{now.isoformat()}**. Qualified saved S1 and S2 targets are bound and visible in the actual QuantLab Live Strategies view. The new explicit portfolio preview calculates integer shares, fees, residual cash, hypothetical before/after effects and unchanged operational guards. Positive computations are validated on synthetic test fixtures; **no real Upstox quotes were consumed** and no real-input trade preview is claimed.

Cutoff **30 October 2026**, intended session **2 November 2026**. Current session reasons: `{status['session_reasons']}`. The targets are not fresh signals for unrelated sessions. The default authorized account is initialized and was inspected read-only; browser validation used a separate uninitialized scratch account. Fresh provider-verified compatible quotes are absent. This composition reads existing provider snapshots and starts no automatic upstream collector. Without an already connected host, an explicit bounded quote-observation integration remains needed before real-quote previews.

Actual and automatic virtual execution remain **DISABLED**. Every proposal is hypothetical. Existing order POSTs are blocked in this composition; no live brokerage route is introduced. Remaining supervised work: separately authorize execution, qualify account/session/quotes and a guard-compatible rebalance, then review the confirmation/revalidation/idempotent settlement adapter to the existing isolated virtual service. The unchanged 20% distance guard blocks a 90% all-cash deployment and the saved 25.33% S1-to-S2 difference.

S3 remains BLOCKED: 15 versus 30 required stock returns, 374/537 risk dates without that basis, and missing same-model causal continuation after December 2023. S4 remains BLOCKED on its independent source-permission, publication/correction, identity/volume-unit and scientific gates. No substitute outputs were created.

Validation: **114 Python, 103 frontend and 16 browser checks passed**; TypeScript, Vite build and JavaScript syntax passed. **{state['protected_files']:,} protected files and {state['runtime_files']} runtime files preserved**; ledger 47 events, unchanged head, zero genuine predictions/outcomes; recorder OFF, candidate 9 inactive, approvals unchanged. New orders **0 virtual / 0 brokerage**, genuine writes **0**, fits **0**, new inference **0**, unattended collection **0**. See `FACULTY_LIVE_STRATEGY_DEMO.md` for the exact startup command and page URL.
''')
    hashes={p:sha(ROOT/p) for p in SOURCE}
    for p in OUT.rglob('*'):
        if p.is_file() and not any(x in p.relative_to(OUT).parts for x in ['validation_account','scratch','__pycache__']) and p.name not in ['completion_receipt.json','finalization.log']:
            hashes[str(p.relative_to(ROOT))]=sha(p)
    save('completion_receipt.json',dict(sealed_at=datetime.now(timezone.utc).isoformat(),sha256=hashes,
        execution_enabled=False,virtual_orders=0,brokerage_orders=0,genuine_writes=0))
    verify()
if __name__=='__main__':verify() if '--verify' in sys.argv else main()
