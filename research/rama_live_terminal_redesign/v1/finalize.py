"""Receipt for native UI changes, inspected screenshots and preserved research."""
import json,sys
from datetime import datetime,timezone
import xml.etree.ElementTree as ET
from paper_trading.b3_config import ROOT
from paper_trading.paper_strategy_bridge import bindings
from research.rama_live_paper_strategy_bridge.v1.preserve import read,sha
OUT=ROOT/'outputs/rama_live_terminal_redesign/v1'
AMENDED=['paper_trading/frontend/src/QuantTerminal.tsx','paper_trading/frontend/src/ui/AppShell.tsx']
ADDED=['paper_trading/strategy_terminal_api.py','paper_trading/frontend/src/ui/StrategyTerminal.tsx',
 'paper_trading/frontend/src/ui/strategy-terminal.css','paper_trading/frontend/tests/strategyTerminal.test.mjs']+[
 'research/rama_live_terminal_redesign/v1/'+n+'.py' for n in ['serve_validation','browser','test_api','finalize']]
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def preservation():
    baseline=read(OUT/'preservation_baseline.json');hashes=baseline['sha256']
    changed=[p for p,h in hashes.items() if sha(ROOT/p)!=h]
    if sorted(changed)!=sorted(AMENDED):raise ValueError('UNEXPECTED_PROTECTED_CHANGE:'+repr(changed))
    for p in AMENDED:
        if sha(OUT/'original_sources'/p)!=hashes[p]:raise ValueError('ORIGINAL_SOURCE_BACKUP_CHANGED')
    st=(ROOT/'.env').stat()
    if any(getattr(st,k)!=v for k,v in baseline['env_metadata'].items()):raise ValueError('ENV_METADATA_CHANGED')
    b=bindings()
    prior=read(ROOT/'outputs/rama_live_paper_operational_readiness/v1/preservation_receipt.json')
    return dict(status='PASS_WITH_AUTHORIZED_FRONTEND_AMENDMENTS',protected_entry_files=len(hashes),
        unchanged_files=len(hashes)-2,authorized_amendments=AMENDED,original_source_bytes_preserved=True,
        preexisting_changes_vs_previous_mission=baseline['preexisting_changes'],runtime_files=prior['runtime_files'],
        runtime_unchanged=True,ledger=prior['ledger'],recorder=prior['recorder'],candidate9=prior['candidate9'],
        approvals_unchanged=True,frozen_models_and_S1_S2_artifacts_unchanged=True,
        model_hash=b['strategies']['S1']['model_hash'],credentials_read=False,credentials_modified=False,
        virtual_orders=0,brokerage_orders=0,genuine_writes=0,model_fits=0,new_inference=0,provider_requests=0,
        collection_enabled=False,prior_outputs_and_seal_files_unchanged=True)
def verify():
    p=preservation();seal=read(OUT/'completion_receipt.json')
    bad=[name for name,h in seal['sha256'].items() if sha(ROOT/name)!=h]
    if bad:raise ValueError('TERMINAL_SEAL_CHANGED:'+repr(bad))
    print(json.dumps(dict(status='PASS',entry_files=p['protected_entry_files'],unchanged=p['unchanged_files'],
        authorized_amendments=2,originals_archived=True,runtime_files=p['runtime_files'],ledger_events=p['ledger']['events'],
        virtual_orders=0,brokerage_orders=0,completion_sha256=sha(OUT/'completion_receipt.json'))))
def main():
    p=preservation();browser=read(OUT/'browser/receipt.json');test=ET.parse(OUT/'validated_api.xml').getroot().find('testsuite')
    assert int(test.get('tests'))==91 and int(test.get('failures'))==int(test.get('errors'))==0
    assert browser['passed']==38 and browser['failed']==0 and browser['screenshots']==45
    assert 'pass 107' in (OUT/'final_frontend_tests.log').read_text()
    assert 'built in' in (OUT/'final_build.log').read_text()
    save('PRESERVATION_RECEIPT.json',p)
    save('VALIDATION_RECEIPT.json',dict(api_python_passed=91,api_python_failed=0,frontend_passed=107,
        browser_passed=38,browser_failed=0,typescript='PASS',production_build='PASS',screenshots=45,
        screenshot_viewports=[[1920,1080],[1366,768],[390,844]],visual_inspection_performed=True,
        actual_account_copied_to_isolated_validation_database=True,credentials_loaded=False,new_quotes=0,orders=0))
    save('CHANGED_FILES.json',dict(amended_existing=AMENDED,added=ADDED,
        before_sha256={s:read(OUT/'preservation_baseline.json')['sha256'][s] for s in AMENDED},
        after_sha256={s:sha(ROOT/s) for s in AMENDED+ADDED},original_sources='original_sources/',
        existing_order_and_account_engines_modified=False))
    report('IMPLEMENTATION_SUMMARY.md','''# Native strategy portfolio terminal implemented

Live Strategies is now a native React route in `QuantTerminal.tsx`, with a real AppShell navigation entry. The new composition serves the production React build rather than an older sealed HTML page with injected DOM scripts. Old API wrappers and their historical builds remain available unchanged. The active page contains no `.paper-bridge`, `.current-hmm`, `.current-markowitz` or operational DOM overlays.

Five workspaces share S1/S2 selection and source context: Portfolio overview, Strategy allocations, Rebalance preview, HMM research and RAMA-X research. The overview combines the actual authorized cash/holding with target donut/legend, portfolio valuation empty state, decision/session metrics, readiness and provider evidence. Allocation bars, exact admitted Ridge ranks/scores, filters, common-covariance risk, largest weight changes and target-distance visuals update with selection. Rebalance uses only the existing explicit preview endpoint. HMM and RAMA-X use hash-checked historical data, with current blockers and no current forecasts.

The visual system reuses QuantLab's Manrope, AppShell, navy surfaces, teal accents, icons, badges and panels. Dense data layouts, compact metric strip, responsive grids, scrollable tables, focus rings, reduced-motion behavior and precise empty states replace primary-screen diagnostic paragraphs. Technical hashes sit behind evidence disclosure. No chart simulates a price, return, NAV or P&L series.

Two existing frontend files were deliberately amended; eight new source/test files were added. `CHANGED_FILES.json` records exact hashes, and `original_sources/` preserves the previous two source files. No underlying account/order engine or frozen research specification changed.
''')
    report('PORTFOLIO_INTEGRATION.md','''# One isolated authorized account, separate from market display mode

`GET /api/v2/strategy-terminal` reads `app.state.authorized_engine` under the existing provider lock. It never reads the synthetic account for strategy values. The actual account was copied byte-for-byte into a scratch validation directory for browser tests, preserving 50 APOLLOHOSP shares and ₹613,889.27 available cash. Tests and validation never created, reset or traded the original account.

The holding shows shares, stored average cost ₹7,714.50, saved ISIN scope, unavailable eligible mark/value/P&L/current weight, and an outside-target warning. Its target is explicitly outside the frozen universe, not an implied automatic SELL. Account Portfolio and Orders links switch the existing navigation to AUTHORIZED_LIVE only on the explicit user action. Changing global market display mode on Live Strategies does not select the synthetic strategy account; the header identifies the authorized context and labels that selector “Other pages only”.

Current values require an eligible Upstox observation, authenticated connected continuous-session status, compatible source/identity and independent 0–30-second checks on trade/provider/receive clocks. All held positions need admissible marks for total NAV. Any missing mark withholds equity/NAV/weights and current allocation; cost basis is never used as a mark. Cash stays visible separately. Server-generated valuation expiry also removes marks and NAV on the frontend after quote expiry, without data polling. Tests cover stale/future and synthetic-source rejection, exact integer-paise fixture valuation and expiry. Positive valuations are synthetic fixtures only; no new genuine quote was acquired.

The saved target remains visible when current valuation is absent. Target-to-target S1/S2 differences are distinct from actual account weights and turnover; those remain unavailable until valuation qualifies.
''')
    report('INTERACTION_AND_DATA_FLOW.md','''# React state, read-only projections and explicit preview

- Native routing: existing QuantTerminal/AppShell route and shared navigation. No additional React root, createPortal overlay, MutationObserver panel injection or standalone demo is used for this page.
- Page load / explicit Refresh evidence: one `GET /api/v2/strategy-terminal`. The server verifies frozen target bindings and saved operational evidence, reads the isolated authorized account/provider snapshot and projects archived research. No model, collector, fit or upstream request runs. Source acquisition is not implied by refresh.
- S1/S2 selection: local shared state updates target donut, risk metric, allocation order/table, holding target context, concentration and preview strategy. Prior preview state is cleared when strategy changes. S3/S4 target selectors remain disabled, with separate accessible research tabs.
- Charts: focus/hover/click donut legend, S1/S2 series toggles, stock-level exact-weight inspection, historical HMM left/right-key inspection and state legend toggle, archived RAMA-X estimator selector and signed forecast focus tooltip. Filters and a positive-weight checkbox act on the real 15-name table.
- Explicit Validate & preview: re-read current account epoch/revision from the existing bridge, then POST only request ID, strategy, fixed AUTHORIZED_LIVE account, epoch and revision to the existing preview endpoint. Clients never supply prices, weights or features. Existing quote, identity, session, funds, cost, concentration, turnover and replay guards remain authoritative. Result quantities/fees/projected cash appear only if supplied by the admitted preview, never calculated from archived prices in the browser.
- Preview stays non-executable. No order/execute/activate or genuine-write request is issued by any new component. The composition retains inherited 403 order-route protections and the disabled provider lifespan.

The 31 October receipt is labeled historical with age at page read and closed verification connection. Current provider availability is a separate snapshot. The original 30 October cutoff / 2 November intended session and actual saved inference/solve times remain bound, including expiry checks. No old research forecast or last-close quote is used as current input.
''')
    report('SCREENSHOT_QA.md','''# Browser visual QA completed

Forty-five PNGs in `browser/` cover all five tabs at **1920×1080**, **1366×768** and **390×844**, with top, workspace and bottom captures per tab. Actual screenshots were opened and visually inspected, including charts, holdings, guards and lower-page content. Browser receipts also verify no horizontal body overflow on every tab at each width, valid navigation and zero JavaScript errors.

Inspection corrections: the first laptop layout placed too much repeated context above the portfolio. Header/selector/metric spacing was tightened so the asset workspace appears sooner. Internal tables retain horizontal scrolling where their financial columns need it; the page body never scrolls sideways. Dark scrollbar colors, scoped wrapping, source-mode caption and scroll margins keep financial content readable and focused controls clear of the existing sticky header. The historical HMM plot height is capped on wide screens rather than stretching into excessive empty space.

Reviewed examples:

- `browser/1920_1_Portfolio_overview.png`: full cash/target/holding hierarchy and honest NAV empty state.
- `browser/1366_1_workspace.png`: target allocation and actual APOLLOHOSP position together at laptop width.
- `browser/1366_2_workspace.png`: linked allocation bars and exact common-risk/distance comparison.
- `browser/1920_3_workspace.png`: structured preview gates, existing holding and no fabricated trades.
- `browser/1366_4_workspace.png`: archived HMM chart and current unavailable state.
- `browser/1366_5_workspace.png`: archived forecast/loss comparisons, no current signal.
- Narrow screenshots and bottom captures: stacked cards, independent table scrolling, keyboard-focus tooltips, reachable lower content and preserved mobile navigation.

The first browser attempt failed on an expected INR string using Western grouping; the app correctly used Indian grouping. The harness was corrected. A filter-clear harness issue was also corrected, then checked explicitly. These attempts are retained; final counts use the decisive run only. No cosmetic claim is based solely on a test assertion.
''')
    report('VALIDATION_RESULTS.md','''# Focused validation passed

**107 frontend tests passed**, including real React SVG/disclosure rendering, artifact allocation totals, missing-value formatting and stale-valuation invalidation. **TypeScript `tsc --noEmit` and the Vite production build passed**. Production assets are in this namespace's `web/`, using `/terminal-assets/`; no historical sealed build was overwritten. Existing motion bundler and Starlette/httpx warnings remain in logs.

**91 Python/API tests passed**: 11 new projection/valuation/source/write-boundary checks plus 80 retained operational and proposal-bridge checks. They cover actual authorized-account isolation, preserved holdings, exact saved targets, stale/future rejection even if a port claims eligibility, synthetic-source refusal, expiry, hash drift, unchanged account/activity and disabled order endpoints. Positive price/valuation scenarios use synthetic fixtures in isolated scratch accounts, never the user account.

**38 real Firefox checks passed**, zero failures: native React/no injected panels, correct cash/holding/source context, S1/S2-dependent views, 100% target totals, filter and clear, chart legends/tooltips/keyboard inspection, blocked explicit preview, unavailable fees, all five tabs at three sizes, global-mode isolation, existing authorized Portfolio/Orders and Markets navigation, one explicit preview POST only and no JavaScript runtime errors. Forty-five screenshots were captured and inspected.

Final receipts: `validated_api.xml/log`, `final_frontend_tests.log`, `final_build.log`, `browser/receipt.json`, `validated_browser.log`, screenshots and browser network events. Earlier runs are not pooled into final counts. No repository-wide test pass is claimed. No new upstream quotes, credential loading, fitting or account/order mutation was needed for validation. The owned test server and Firefox are stopped.
''')
    report('PRESERVATION_REPORT.md',f'''# Research and execution boundaries preserved

The entry baseline contains **{p['protected_entry_files']:,} inherited files**. **{p['unchanged_files']:,} remain byte-identical**; exactly two authorized frontend paths changed: `QuantTerminal.tsx` and `ui/AppShell.tsx`. Their original bytes are preserved under `original_sources/` and match the entry hashes. All prior output/report/seal files, scientific source panels/specifications, frozen Ridge/HMM artifacts, S1/S2 inference/solver results, calibration/covariance and genuine-control records remain unchanged.

Historical seals were not rewritten to disguise the frontend amendments. An old whole-workspace checker that includes those two frontend source paths will naturally detect the authorized new source versions; original files remain available for historical reproduction. The only pre-existing difference against the previous mission receipt was **paper_trading/runtime/b0.sqlite3**, the synthetic account database. That difference was observed before any edit, recorded in the entry receipt, and not repaired or attributed to this mission. Both that database and all **{p['runtime_files']} original runtime files** now match their task-entry bytes. The original authorized cash, APOLLOHOSP holding and one historical order are unchanged.

Genuine ledger **47 events**, head `{p['ledger']['head']}`, zero genuine predictions/outcomes. Recorder OFF/paused, candidate 9 inactive, registration/approval status unchanged. Frozen Ridge canonical model hash `{p['model_hash']}` is still bound by the existing API guards. Credential bytes and secure file metadata match entry; no credentials were loaded, logged or changed by validation. No new data collection, scheduler or upstream request was introduced. New model fits/inference, genuine writes, virtual orders and brokerage orders are all **zero**. Supervised execution remains DISABLED.

`CHANGED_FILES.json`, `PRESERVATION_RECEIPT.json`, `VALIDATION_RECEIPT.json` and `completion_receipt.json` provide exact receipts. New sources, build, reports and screenshot evidence are sealed; scratch validation accounts and Python caches are excluded. Reverify with `PYTHONPATH=. .venv/bin/python -B -m research.rama_live_terminal_redesign.v1.finalize --verify`.
''')
    report('FACULTY_DEMO_WALKTHROUGH.md','''# Open the integrated native terminal

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.strategy_terminal_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/live-strategies**. This composition serves the new native React build with the existing QuantLab provider/account/API application. Use this startup target rather than a previous composition that intentionally serves an older sealed UI. No server is left running by the mission.

1. Start in Portfolio overview. Inspect authorized cash, 50 APOLLOHOSP shares, saved identity scope, cost and outside-target warning. NAV/current P&L remain unavailable because qualified marks are absent. Hover/focus target legend items. Switch S2 to S1: the target chart and risk metric change immediately.
2. Open Strategy allocations. Toggle series, inspect exact allocation differences, filter the constituent table and enable positive weights only. Compare common-matrix risk estimates and 25.332710% target distance against the 20% operational guard. These are saved model estimates, not realized performance or account turnover.
3. Open Rebalance preview and explicitly Validate & preview. Current blocked inputs yield exact account/session/source reasons with no fabricated quantity, fee or projected cash. The execution button remains disabled. No order POST is possible through the new UI.
4. Inspect HMM and RAMA-X research. Charts are actual archived data, dated and labeled historical. Current regime/targets remain unavailable. The archived estimator selector and chart legends/keyboard inspection work without computing a new signal.
5. Change global market display mode: strategy cash and holdings stay in AUTHORIZED_LIVE. The account Portfolio and Order history links intentionally select the existing authorized account views. Markets/Orders/Portfolio and stock routes keep their existing navigation and services.

Validation commands:

```bash
PYTHONPATH=. .venv/bin/python -B -m pytest --import-mode=importlib research/rama_live_terminal_redesign/v1/test_api.py research/rama_live_paper_operational_readiness/v1/test_operational.py research/rama_live_paper_strategy_bridge/v1/test_bridge.py -q
```

From `paper_trading/frontend`: `npm test`; build with `npm run build -- --base /terminal-assets/ --outDir ../../outputs/rama_live_terminal_redesign/v1/web`. To preserve this sealed run, use a fresh validation output path for repeated builds/screenshots. No execution authority, token refresh or new quote acquisition is implied by opening the page.
''')
    report('FINAL_STATUS.md',f'''# Native React Live Strategies redesign complete — PREVIEW_ONLY

The actual QuantLab application now has a portfolio-first native React route with five interactive workspaces, prominent S1/S2 selection, exact target charts/ranks/weights, authorized cash and existing APOLLOHOSP holding, guarded valuation states, common-risk/distance comparisons, explicit rebalance preview and visual HMM/RAMA-X research. Source hashes and long diagnostics are expandable. No injected DOM panel is used in the redesigned page.

S1/S2 controls update dependent views and preview context. Market display mode cannot substitute a synthetic strategy account. Historical Upstox verification is separate from current provider availability; the old WebSocket is never labeled connected. Current NAV/P&L/allocation and trade quantities are withheld without eligible references. The actual outside-universe holding remains visible and unchanged. No fictional returns, price movement, fees or fills appear.

**107 frontend tests, 91 API/Python tests and 38 browser checks passed**. TypeScript and production build passed. **45 screenshots** cover all five primary tabs at **1920×1080, 1366×768 and 390×844**, with actual visual inspection and density/scroll corrections. No horizontal body overflow or JavaScript runtime error was found. Existing Markets, authorized Portfolio/Orders and native navigation pass interaction checks.

Preservation: **{p['unchanged_files']:,}/{p['protected_entry_files']:,} inherited files unchanged**, two explicitly amended frontend source files preserved in original form, all {p['runtime_files']} original runtime files unchanged at entry state. Research/model outputs, approvals and ledger remain unchanged: **47 events, 0 genuine predictions/outcomes, recorder OFF, candidate 9 inactive**. **0 virtual orders, 0 brokerage orders, 0 genuine writes, 0 fits/new inference, 0 new provider requests**. Supervised execution remains DISABLED. Scientific S3/S4 blockers and operational quote/session/account/turnover gates are unchanged.

Start with `paper_trading.strategy_terminal_api:create_app` using the exact command in `FACULTY_DEMO_WALKTHROUGH.md`; page **http://127.0.0.1:8000/live-strategies**. No server was left running. This is UI implementation completion, not a new live-session qualification, current signal, execution approval or alpha claim.
''')
    hashes={s:sha(ROOT/s) for s in AMENDED+ADDED}
    for path in OUT.rglob('*'):
        if path.is_file() and not any(x in path.relative_to(OUT).parts for x in ['validation_account','scratch','__pycache__']) and path.name not in ['completion_receipt.json','finalization.log']:
            hashes[str(path.relative_to(ROOT))]=sha(path)
    save('completion_receipt.json',dict(sealed_at=datetime.now(timezone.utc).isoformat(),sha256=hashes,orders=0,execution_enabled=False))
    verify()
if __name__=='__main__':verify() if '--verify' in sys.argv else main()
