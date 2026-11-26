"""Seal actual bounded evidence, fail-closed operational verdict and app changes."""
import json,sys
from datetime import datetime,timezone
import xml.etree.ElementTree as ET
from .probe import ROOT,OUT
from research.rama_live_paper_strategy_bridge.v1.preserve import read,sha
SOURCES=['research/rama_live_paper_operational_readiness/v1/'+n+'.py' for n in
 ['probe','audit','test_operational','serve_validation','browser','finalize']]+[
 'paper_trading/operational_review_guard.py','paper_trading/operational_readiness_api.py',
 'paper_trading/frontend/src/operational-readiness.js']
def save(name,data):
    with (OUT/name).open('x') as f:json.dump(data,f,indent=2);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def preservation():
    from research.rama_live_paper_strategy_bridge.v1.preserve import verify
    state=verify();baseline=read(OUT/'preservation_baseline.json')
    bad=[p for p,h in baseline['sha256'].items() if sha(ROOT/p)!=h]
    if bad:raise ValueError('PROTECTED_BYTES_CHANGED:'+repr(bad))
    state.update(protected_files=len(baseline['sha256']),bridge_mission_preserved=True,
        credentials_read=True,credential_use='Existing secure backend loader for one explicitly authorized read-only provider check',
        credentials_modified=False,credential_values_logged=False,new_provider_requests=3,
        bounded_provider_connections=1,provider_observations_received=15,eligible_quotes=0,
        review_usable_quotes=0,virtual_orders=0,brokerage_orders=0,genuine_ledger_writes=0)
    return state
def verify():
    state=preservation();seal=read(OUT/'completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items() if sha(ROOT/p)!=h]
    if bad:raise ValueError('OPERATIONAL_SEAL_CHANGED:'+repr(bad))
    print(json.dumps(dict(status='PASS',protected_files=state['protected_files'],runtime_files=state['runtime_files'],
        ledger_events=state['ledger']['events'],ledger_head=state['ledger']['head'],
        observations_received=15,eligible_quotes=0,virtual_orders=0,brokerage_orders=0,
        completion_sha256=sha(OUT/'completion_receipt.json'))))
def main():
    state=preservation();v=read(OUT/'actual_provider_verification.json');a=read(OUT/'actual_account_snapshot.json')
    browser=read(OUT/'browser/browser_receipt.json');r=ET.parse(OUT/'tests_final.xml').getroot().find('testsuite')
    assert int(r.get('tests'))==80 and int(r.get('failures'))==int(r.get('errors'))==0
    assert browser['passed']==18 and browser['failed']==0
    assert 'pass 103' in (OUT/'frontend_tests.log').read_text() and 'built in' in (OUT/'frontend_build.log').read_text()
    assert v['observations_received']==15 and v['individual_quotes_eligible_at_observation']==0
    assert sha(ROOT/a['account_file'])==a['sha256']
    save('preservation_receipt.json',state)
    save('validation_receipt.json',dict(python_passed=80,python_failed=0,new_operational_tests=30,retained_bridge_tests=50,
        frontend_passed=103,browser_passed=18,browser_failed=0,typescript='PASS',vite_build='PASS',javascript_syntax='PASS',
        positive_quotes='SYNTHETIC_WIRE_FIXTURES_ONLY',real_provider_observations=15,real_quote_eligible=0,
        real_orders=0,virtual_orders=0,validation_credentials_loaded=False,actual_probe_secure_credentials_used=True,
        actual_account_mutation=False,validation_server_closed=True))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],sha256={p:sha(ROOT/p) for p in SOURCES}))
    ages=[q['age_at_observation_seconds'] for q in v['quotes']]
    report('REAL_UPSTOX_QUOTE_VERIFICATION.md',f'''# Genuine provider observations received; eligible review quotes: zero

One explicitly initiated private check ran **{v['started_at']}–{v['finished_at']}** on this host. No existing local application listener was found on the inspected UI/API ports; this check used the existing authorized Upstox integration directly. The secure backend loader read the configured token; no credential, header, signed URL or raw authentication response was displayed, exported or modified. External actions were exactly one public master GET, one authenticated NSE-status GET, one authenticated V3 feed-authorization GET and one bounded WebSocket connection. No retries, broad universe subscription, status polling or background provider loop ran.

Authentication **SUCCESS**, feed authorization **SUCCESS**, WebSocket **CONNECTED during check / CLOSED afterward**. Exactly **15 strategy keys** were requested once in LTPC mode; an unsubscribe and clean disconnect followed. No independent subscription-success acknowledgment was inferred. **{v['frames_received']} frames** supplied **15 genuine normalized LTPC observations for 15 distinct instruments**. No account ingestion callback was attached. Actual prices, previous closes where supplied, current identities and last-trade/provider/receive timestamps are recorded in `actual_provider_verification.json`, not injected into the account or replaced by fixture prices.

Current public NSE master: `{v['master_url']}`, retrieved **{v['master_retrieved_at']}**, SHA256 `{v['master_sha256']}`. All **15/15** current ISIN/key mappings match the frozen S1/S2 identities. The content-addressed master is preserved only in this new namespace; existing master pointers and historical identity evidence were not overwritten. Current mapping agreement is not a new historical share-unit certificate.

The authenticated status endpoint returned **{v['exchange_status']}**. The received feed reported **MARKET_CLOSED**. Last-trade ages at observation ranged **{min(ages):.3f}–{max(ages):.3f} seconds**; fresh feed/receive timestamps did not make the prior-session trades fresh. Existing provider eligibility rejected every quote. **Individually eligible at observation: 0. Usable for virtual order review: 0.** After disconnect, the verification is a dated receipt, not an active quote reference. The UI explicitly labels it that way.

Authentication, receipt, individual eligibility and order-review usability are separate facts. Positive open-session quotes used in tests were synthetic wire fixtures, not the above actual market observations. No current real-input order proposal, fill or performance claim is made.
''')
    report('VIRTUAL_ACCOUNT_READINESS.md',f'''# Account exists; portfolio valuation and strategy deployment BLOCKED

The default isolated **AUTHORIZED_LIVE** account was read through SQLite `mode=ro&immutable=1`, with a nonempty-WAL check and before/after SHA256 verification. It was not initialized, reset or modified. Account initialized: **true**; epoch **{a['epoch']}**; revision **{a['revision']}**. Cash and available buying power are both **₹{a['cash_paise']/100:,.2f}**; reserved cash **₹{a['reserved_paise']/100:.2f}**; account fee convention **{a['fee_bps']} bps**, rounded upward to integer paise by the existing fee function.

Existing holdings are **50 APOLLOHOSP shares**, recorded cost **₹385,725.00**. The existing filled-order quote's ISIN metadata is **INE437A01024**, matching the newly received current public master; no historical quote price was used as a current mark. There is **one pre-existing account order**, unchanged. Mission-created orders: **zero**. Account isolation from the separate synthetic database and genuine prospective ledger is preserved.

APOLLOHOSP is outside the frozen 15-name S1/S2 target universe. The unchanged preview engine rejects `HOLDINGS_IDENTITY_OR_LONG_ONLY`; it does not silently sell the position, treat it as cash or expand the strategy universe. No eligible current APOLLOHOSP mark or independent current share-unit/holding-action valuation was established. Equity value, total NAV, current weights and deployment feasibility remain **null/unqualified**. Cash alone is not total investable capital.

Operational readiness is therefore **BLOCKED**, despite valid initialization and available cash. Required work is an explicitly reviewed account/portfolio policy consistent with the frozen targets, independent identity/action/valuation evidence for any held position, a valid intended session and fresh authorized quotes, then a rebalance that passes unchanged funds, cash reserve, position, HHI and 20% distance guards. No reset, liquidation or account change is authorized by this audit. Browser/API validation used separately isolated scratch accounts; its uninitialized-account scenario is not a description of the actual account.
''')
    report('S1_S2_LIVE_PREVIEW_VERDICT.md','''# BLOCKED — no admissible real-quote S1/S2 trade preview

Frozen S1/S2 targets, versions, model hashes, identity ordering, 30 October cutoff, original inference/solve timestamps and 2 November intended session were reverified using the existing pinned binding. S1 remains Top 10 at 9% each plus 10% cash; S2 retains its exact 15-name weights, 90% equity/10% cash, 10% stock cap, frozen calibration and 537-row risk provenance. No Ridge inference, S2 covariance estimate, optimizer or retraining was repeated.

Actual Upstox authentication/receipt succeeded, but all 15 observations failed individual quote eligibility. The current session precedes the intended session, the market is closed, the verification connection is closed, and the actual account contains APOLLOHOSP outside the target universe. Both S1 and S2 were evaluated through the existing pure preview admission against the actual account snapshot and explicitly ineligible verification references. Both returned **no proposed orders, null hypothetical after-state and executable=false**. No quantity, fee or NAV calculation used stale last-trade values. Exact responses are in `actual_preview_verdicts.json`.

Software calculations of whole shares, fees, cash conservation, concentration, target drift, turnover and same-snapshot paired effects pass synthetic-only checks retained from the bridge. These are not real-quote portfolio results. S1-to-S2 target distance remains about 25.33%; deployment from all cash remains 90%. Both exceed the unchanged operational 20% guard. The actual APOLLOHOSP portfolio cannot be assumed to equal either comparator.

No balances, holdings, journal or order records changed. No real-account order POST was invoked, and no synthetic fallback, last-close substitution or archived model replay produced a current recommendation.
''')
    report('SESSION_AND_TARGET_EXPIRY_AUDIT.md','''# Intended session not yet eligible; no stale-signal promotion

The qualified targets use completed inputs through **30 October 2026**, actual S1 inference **31 October 06:20:01.902492 UTC** and S2 calculation **31 October 08:02:19.013760 UTC**. Intended decision session is **2 November 2026**. The actual check took place on **31 October**, before that session; it is not an expired-session failure today. `BEFORE_INTENDED_SESSION` and provider-confirmed closed market block current review.

The bridge distinguishes target availability from execution timing. Before the actual computation/source availability it rejects future information; before 09:15 IST on the intended day it rejects continuous-session review. The target can only be considered within that intended day’s regular window, subject to provider-verified continuous market, no pre-open/CAS, fresh quotes and all account/portfolio guards. At/after **15:30 IST** or on another later day, executable review is rejected as `DATED_STRATEGY_SESSION_EXPIRED`. A saved pre-open decision is not a new intraday inference.

Tests cover before availability, current session, pre-open, expired intended session, later dates, future/stale quote clocks, missing timestamps and provider disconnection. There is no weekday-only execution assumption. Refreshing saved verification evidence does not refresh its time or activate the provider. If the intended day is missed, a newly qualified actual strategy decision is needed; no backdated solve or stale-signal rebranding is allowed.
''')
    report('SUPERVISED_EXECUTION_SAFETY_AUDIT.md','''# Disabled execution boundary and dry review safeguards tested

The composed application retains PREVIEW_ONLY. Every actual virtual-order POST route and new activate/execute path remains denied with 403. No new live brokerage route, operational enable flag, unattended loop or scheduler exists. The original virtual ledger implementation still provides integer-paise fees, quote revalidation/accepted-price check, epoch and exact-payload idempotency, holdings/funds checks and transactional settlement/audit. Those existing files remain unchanged; no real user-account order route was invoked.

The new pure `operational_review_guard.review_safety` checks exact batch-hash confirmation, exact per-order confirmations/accepted prices/identities, quote IDs and freshness, provider generation at review and current state, account epoch/revision, continuous session, source eligibility, funds, holdings, order units/size, independently recomputed configured fees and trusted portfolio-preflight outcome. Duplicate/missing idempotency keys are rejected. An uncertain prior settlement response forces reconciliation. It has **no settlement dependency or submission callback** and always returns `EXECUTION_AUTHORITY_DISABLED`, even for fully confirmed synthetic inputs.

Synthetic tests pass for confirmation, reconnect, stale/future/malformed quote, wrong identity/reference, price drift, account reset/revision, closed market, missing holdings/funds, fees, invalid quantities, idempotency and uncertain-response refusal. API tests prove the disabled routes and zero account/activity mutation. This establishes tested disabled/dry-review safeguards, **not an enabled end-to-end settlement certification**.

Before supervised execution, obtain separate explicit human enablement and review the bounded connected-quote lifecycle plus settlement adapter. Every batch and order must be confirmed against server-derived immutable review evidence, revalidate at commit, keep original epoch/idempotency/transactional audit, stop on partial/uncertain results and never blindly retry. Genuine-source eligibility, account compatibility and unchanged portfolio guards must pass first. No confirmation or dry-review result from this mission grants execution authority.
''')
    report('REMAINING_BLOCKERS.md','''# Exact outstanding requirements

1. **Session and live quotes:** the intended 2 November session has not begun; the provider-confirmed market was closed. All 15 genuine last trades were stale. The bounded verification socket is closed and supplies no commit-ready reference. Recheck source-qualified observations during the valid intended session with an explicitly supervised bounded connection lifecycle; do not start continuous unattended collection. Later sessions need a newly qualified decision.
2. **Actual portfolio compatibility:** 50 APOLLOHOSP shares lie outside the 15-name target universe. Obtain a reviewed account/portfolio handling decision and compatible current holding identity/action/valuation evidence. No reset, liquidation or expanded target is inferred. Total NAV remains unavailable without eligible marks.
3. **Unchanged operational guards:** demonstrate a feasible account rebalance with fees, at least 10% cash, per-stock cap, HHI ≤ 0.09 and maximum 20% distance. Neither 90% deployment from cash nor 25.33% S1-to-S2 target change passes that distance bound. No staged policy or guard relaxation was introduced.
4. **Execution authority and adapter:** separate explicit human enablement, batch and per-order confirmation, fresh exact-price/generation/epoch/revision revalidation and a reviewed virtual-only commit/idempotency/reconciliation integration are still required. The current dry guard and all operational paths remain disabled.
5. **Research strategies:** S3 still lacks the 30-stock original-universe basis and causal continuation (374/537 risk dates deficient). S4 remains separately blocked on source permission, historical publication/corrections, identity/volume units and scientific qualification. No replacement forecasts or alpha claims are made.
''')
    report('FACULTY_END_TO_END_DEMO.md','''# Demonstrate actual observations and honest blocked operations

From the repository root:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.operational_readiness_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/live-strategies**. This is the existing QuantLab FastAPI/React application, with the existing five strategy panels and the prior preview component reused. Startup starts no upstream provider loop. Reading the saved verification does not reconnect or acquire data. Its real observation timestamps and CLOSED connection label remain visible.

In **Signal Monitor**, distinguish SUCCESS authentication from 15 received LTPC references and zero eligible quotes. Inspect LTP/previous close, ISIN, last-trade and provider timestamps; the prior-session trades remain unavailable for order review. In **Strategy Monitoring**, show the read-only initialized actual account audit, cash, APOLLOHOSP holding, missing valuation and disabled execution. This saved audit is separate from any scratch account used in validation.

In **Portfolio Targets**, select S1/S2, inspect preserved dates/weights, select the isolated authorized account and explicitly request a preview. Missing inputs or the outside-universe holding must yield exact reasons and no orders. This action changes no balances/holdings. **Paired Comparison** uses the same saved covariance/mean vector and makes no realized-return claim. **HMM Regime** shows S3 and S4 research blockers and null targets. No fictional fills or returns appear.

Focused software verification (provider connections disabled; positive wire/quote cases synthetic only):

```bash
PYTHONPATH=. .venv/bin/python -B -m pytest --import-mode=importlib research/rama_live_paper_operational_readiness/v1/test_operational.py research/rama_live_paper_strategy_bridge/v1/test_bridge.py -q
```

Frontend checks from `paper_trading/frontend`: `npm test`. The isolated build command used was `npm run build -- --outDir ../../outputs/rama_live_paper_operational_readiness/v1/frontend_build`; TypeScript/Vite passed. JavaScript syntax: `node --check paper_trading/frontend/src/operational-readiness.js` from root.

To reproduce the browser checks against an isolated provider-disabled account, start `PYTHONPATH=. .venv/bin/python -B -m uvicorn research.rama_live_paper_operational_readiness.v1.serve_validation:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers`, then run `PYTHONPATH=. .venv/bin/python -B -m research.rama_live_paper_operational_readiness.v1.browser`. These checks write their validation artifacts; sealed mission artifacts should be copied to a new validation namespace before repeating. No server or browser was left running by this mission.
''')
    report('VALIDATION_AND_PRESERVATION.md',f'''# Validation PASS; operational readiness remains BLOCKED

**80 Python tests passed**: 30 new operational/probe/API/dry-review checks and 50 retained bridge checks; zero failures. A deterministic synthetic Protobuf/provider fixture tests a single 15-key subscription, received eligible observations, clean disconnect, no account callback, no secret export and zero post-disconnect review usability. Those positive observations are distinct from the **15 actual, ineligible** observations in the genuine receipt. A final rerun after manifest pinning also passed all 80; runs are not pooled.

**103 frontend tests**, **18 actual Firefox checks**, JavaScript syntax, TypeScript and Vite production build passed. Browser checks cover the existing five panels, 15 actual saved quote rows, explicit dated/disconnected evidence, actual-account audit, isolated-account preview rejection, no order POSTs, disabled execution, navigation, 390/1500-pixel layouts and no JavaScript runtime errors. The build is isolated in this namespace; old bundles are untouched. Existing Starlette/httpx and motion-module bundler warnings are retained in logs. Browser validation used disabled credentials/provider settings and a scratch account; only the explicitly requested real probe loaded the secure private configuration.

**{state['protected_files']:,} protected inherited files** and **{state['runtime_files']} runtime files** match task-entry hashes. Earlier S1/S2 inference, parameters, covariance/calibration, AX research panels/specifications, HMM and bridge reports/seals and old frontend bundles remain unchanged. Nine additive source files are listed in `CHANGED_FILES.json`. The real account database hash remains `{a['sha256']}`; its one historical order, cash and holdings are preserved. No account initialization/reset or quote ingestion callback ran against it. A read-only join inspected historical fill identity metadata only; no historical quote price was used as a current mark.

Genuine ledger remains **47 events**, unchanged head `{state['ledger']['head']}`, **zero genuine predictions/outcomes**. Recorder OFF/paused, candidate 9 inactive, registration/approvals unchanged. Credential bytes and secure metadata are unchanged; no credentials or one-use WebSocket URLs were exported/logged. Actual probe: 3 GETs/1 socket/15 keys/0 retries, clean disconnect; no provider task remains. Ridge/HMM fits, new Ridge inference, S2 recomputation, S3 solve, virtual orders, brokerage orders and genuine writes are all **zero**. No unattended collection or activation occurred. The owned validation server/browser are stopped.

`operational_evidence_manifest.json` pins the actual provider/account/preview/session receipts at runtime. The completion seal binds new sources, reports and verification/test/browser/build evidence. Scratch validation databases and Python caches are excluded; original runtime bytes remain covered by preservation. Reverify with `PYTHONPATH=. .venv/bin/python -B -m research.rama_live_paper_operational_readiness.v1.finalize --verify`.
''')
    report('FINAL_STATUS.md',f'''# BLOCKED for real-quote portfolio review; execution DISABLED

Actual bounded check **{v['started_at']}–{v['finished_at']}**: Upstox authentication SUCCESS, feed authorization SUCCESS, WebSocket connected, **15 genuine LTPC observations for 15 requested strategy keys**. All 15 current ISIN mappings match. Provider market status **{v['exchange_status']}**, feed MARKET_CLOSED; prior-session last trades stale. **Eligible quotes 0; order-review usable quotes 0.** Unsubscribed and cleanly disconnected; the website labels saved evidence, not an active feed.

S1/S2 frozen targets are verified and integrated in the existing five-panel Live Strategies view. Both real-input previews are **BLOCKED**: intended session **2 November 2026** has not begun, quotes/connection do not qualify, and the actual account holds **50 APOLLOHOSP shares outside the frozen universe**. No share quantities, orders or fee effects were derived from stale prices. Account initialized, epoch {a['epoch']}, revision {a['revision']}, available cash **₹{a['available_paise']/100:,.2f}**; current equity value/total NAV unavailable. Account balances, holdings and one historical order unchanged.

Supervised contract/dry-review and disabled-route safety tests pass; this is **not enabled end-to-end settlement readiness**. Separate explicit human enablement, compatible account handling/valuation, valid-session fresh quotes, guard-compatible rebalance and reviewed batch/order confirmation/revalidation/idempotent virtual settlement remain required. The unchanged 20% distance guard is not bypassed. S3/S4 research blockers remain unchanged.

Validation: **80 Python, 103 frontend and 18 browser checks passed**, JavaScript syntax/TypeScript/build passed. **{state['protected_files']:,} protected files / {state['runtime_files']} runtime files preserved**; genuine ledger 47 events/unchanged head/0 predictions/outcomes, recorder OFF, candidate 9 inactive, approvals unchanged. **Mission orders: 0 virtual / 0 brokerage. Genuine writes 0. New inference/fits 0. Unattended collection 0.** Secure credentials were used only for the authorized probe and never modified or exported. See `FACULTY_END_TO_END_DEMO.md` for exact startup/test commands and page URL.
''')
    hashes={p:sha(ROOT/p) for p in SOURCES}
    for p in OUT.rglob('*'):
        if p.is_file() and not any(s in p.relative_to(OUT).parts for s in ['validation_account','scratch','__pycache__']) and p.name not in ['completion_receipt.json','finalization.log']:
            hashes[str(p.relative_to(ROOT))]=sha(p)
    save('completion_receipt.json',dict(sealed_at=datetime.now(timezone.utc).isoformat(),sha256=hashes,virtual_orders=0,brokerage_orders=0,execution_enabled=False))
    verify()
if __name__=='__main__':verify() if '--verify' in sys.argv else main()
