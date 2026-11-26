"""Additive implementation/evidence receipt; never rewrites an inherited seal."""
import json,hashlib,sys
from datetime import datetime,timezone
from pathlib import Path
import xml.etree.ElementTree as ET
from paper_trading.b3_config import ROOT
from paper_trading.paper_strategy_bridge import bindings
OUT=ROOT/'outputs/rama_live_completion/v1'
AMENDED=['paper_trading/strategy_terminal_api.py','paper_trading/frontend/src/ui/StrategyTerminal.tsx',
 'paper_trading/frontend/src/ui/strategy-terminal.css','paper_trading/frontend/src/ui/AppShell.tsx']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):return json.loads((OUT/name).read_text())
def save(name,value):(OUT/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def report(name,value):(OUT/name).write_text(value.strip()+'\n')

def preservation():
    b=read('entry_preservation.json');changed=[s for s,h in b['sha256'].items() if sha(ROOT/s)!=h]
    if sorted(changed)!=sorted(AMENDED):raise ValueError('UNEXPECTED_INHERITED_CHANGE:'+repr(changed))
    for s in AMENDED:
        if sha(OUT/'original_sources'/s)!=b['sha256'][s]:raise ValueError('ORIGINAL_SOURCE_BACKUP_CHANGED')
    st=(ROOT/'.env').stat()
    if any(getattr(st,k)!=v for k,v in b['env_metadata'].items()):raise ValueError('CREDENTIAL_METADATA_CHANGED')
    bound=bindings();prior=json.loads((ROOT/'outputs/rama_live_paper_operational_readiness/v1/preservation_receipt.json').read_text())
    runtime=[s for s in b['sha256'] if s.startswith('paper_trading/runtime/')]
    return dict(status='PASS_WITH_AUTHORIZED_SOURCE_AMENDMENTS',entry_files=len(b['sha256']),unchanged=len(b['sha256'])-len(changed),
        authorized_amendments=changed,original_sources_archived=True,original_runtime_files=len(runtime),
        runtime_unchanged=True,preexisting_vs_previous_seal=b['preexisting_vs_last_seal'],
        ledger=prior['ledger'],recorder=prior['recorder'],candidate9=prior['candidate9'],approvals_unchanged=True,
        frozen_Ridge_hash=bound['strategies']['S1']['model_hash'],frozen_models_and_S1_S2_targets_unchanged=True,
        credential_values_exposed=False,credentials_modified=False,secure_loader_used_for_explicit_acquisition=True,
        genuine_writes=0,genuine_predictions=0,genuine_outcomes=0,virtual_orders=0,brokerage_orders=0,
        model_fits=0,current_HMM_calls=0,current_X4_calls=0,new_Ridge_calls=0,new_S2_or_S3_solves=0,
        archived_X4_filter_replays=1,unattended_collection=False,execution_enabled=False)

def verify():
    p=preservation();seal=read('completion_receipt.json')
    bad=[s for s,h in seal['sha256'].items() if sha(ROOT/s)!=h]
    if bad:raise ValueError('COMPLETION_SEAL_CHANGED:'+repr(bad))
    print(json.dumps(dict(status='PASS',entry_files=p['entry_files'],unchanged=p['unchanged'],amended=len(AMENDED),
        runtime_files=p['original_runtime_files'],ledger_events=p['ledger']['events'],orders=0,
        completion_sha256=sha(OUT/'completion_receipt.json'))))

def main():
    p=preservation();r=read('actual_provider_verification.json');h=read('hmm_resolution.json');x=read('x4_recovered_components.json');sample=read('hmm_source_sample_validation.json')
    suite=ET.parse(OUT/'python_final.xml').getroot().find('testsuite');tests=int(suite.get('tests'));assert int(suite.get('failures'))==int(suite.get('errors'))==0
    browser=read('browser/receipt.json');assert browser['failed']==0 and browser['passed']>=59
    assert 'pass 110' in (OUT/'frontend_final.log').read_text() and 'built in' in (OUT/'build_final.log').read_text()
    save('PRESERVATION_RECEIPT.json',p)
    added=[str(path.relative_to(ROOT)) for path in (ROOT/'research/rama_live_completion/v1').glob('*.py')]+[
        'paper_trading/'+name+'.py' for name in ['strategy_completion','strategy_quote_check','strategy_completion_api','rama_x_deployment']]+['paper_trading/frontend/tests/strategyCompletion.test.mjs']
    save('CHANGED_FILES.json',dict(amended=AMENDED,added=added,
        before_sha256={s:read('entry_preservation.json')['sha256'][s] for s in AMENDED},
        after_sha256={s:sha(ROOT/s) for s in AMENDED+added},underlying_account_order_and_research_model_code_modified=False))
    save('VALIDATION_RECEIPT.json',dict(python_passed=tests,python_failed=0,intentionally_deselected_legacy_fixture=1,
        frontend_passed=110,typescript='PASS',production_build='PASS',browser_passed=browser['passed'],browser_failed=0,
        screenshots=browser['screenshots'],visual_inspection=True,orders=0,
        genuine_source_checks=dict(status_GET=1,public_master_GET=1,historical_GET=1,raw_historical_candles=82,live_quotes=0)))
    report('S1_S2_PORTFOLIO_READINESS.md',f'''# S1/S2: implementation resolved; live admission awaits the intended session

**RESOLVED_BY_IMPLEMENTATION:** native React calls an explicit local-only bounded quote check. It never starts the inherited provider loop, registers an order callback or runs on page load. A check has at most 16 keys (15 frozen target securities plus APOLLOHOSP), 32 frames, 10 receive seconds, 55 total seconds, no retry, and closes its connection. It first authenticates actual exchange status and checks the exact frozen decision-session window; only then can it retrieve the public master and authorize a bounded LTPC subscription. Market-frame retention remains subject to the existing separate optional audit permission; private display does not enable that audit.

**RESOLVED_BY_ADMISSIBLE_EVIDENCE:** exact S1/S2 target bindings, source/model hashes, 30 October cutoff and 2 November session are reverified. The actual account remains epoch 1 / revision 5, cash/available ₹613,889.27, 50 APOLLOHOSP shares, stored average cost ₹7,714.50 and one existing order. The new 1 November public master resolves all original 36 names; exact expected keys/ISINs for the 15 targets and APOLLOHOSP are reusable for at most 24 hours, independently of quote freshness and historical continuity.

**BLOCKED_PENDING_SESSION:** evaluation {r['finished_at']}; provider {r['exchange_status']}, before the intended day. Live quotes 0; NAV, current equity, weights and P&L null. After 2 November expires, these targets remain historical research; this implementation never refreshes or backdates them.

**BLOCKED_PENDING_HUMAN_AUTHORIZATION:** outside-target APOLLOHOSP policy is unselected; execution remains disabled. All three options are non-mutating disclosures. Full account NAV and distance include legacy exposure; no virtual sale/reset is inferred. **BLOCKED_PENDING_EXTERNAL_SOURCE:** any missing eligible mark and compatible holding identity prevents valuation. No cost/closing/synthetic quote is substituted.

The safe preview wraps the existing integer-share/ceiling-fee/long-only/cash/HHI/order-size/20% distance arithmetic. All necessary failures withhold instructions, projected cash and fees; only non-instruction distance diagnostics may remain when calculable. A bounded check can display explicitly dated observation-time valuation/review, never a currently connected provider after closure. Existing host-connected eligible snapshots can value current portfolio positions; client expiry removes stale values. All outputs remain PREVIEW_ONLY and executable=false. Saved S1→S2 distance 25.332710% is separate from full-account target distance and actual whole-share turnover.
''')
    report('ACTUAL_PROVIDER_VERIFICATION.md',f'''# Actual permitted source observations

**BLOCKED_PENDING_SESSION:** one authenticated GET to the existing Upstox NSE status endpoint at {r['status_observed_at']} returned HTTP {r['status_http']}, authentication {r['authentication']}, status {r['exchange_status']}. Target reason: {r['session_reasons']}. WebSockets 0, subscriptions 0, live-price observations 0, eligible live quotes 0. No monitoring or retry was installed.

**RESOLVED_BY_ADMISSIBLE_EVIDENCE (content and current mapping only):** one public master and one authenticated historical-candle GET for ADANIPORTS, 1 January–1 May 2024, used the existing private read-only history route. {sample['rows']} distinct actual candles, {sample['first']}–{sample['last']}; zero OHLCV integrity errors, zero duplicate conflicts. Raw source bytes and receipt hashes are under `acquisition/`; actual retrieval {sample['retrieved_at']}. Original publication time is unknown. The master independently matches current expected target/holding keys/ISINs; current mapping is not historical identity or action proof.

**BLOCKED_PENDING_EXTERNAL_SOURCE:** this one-observation history sample establishes source capability, not adjustment convention, independent historical ISIN continuity, complete actions/no-actions, source stability, or a qualified 30-stock sequence. Newly admitted HMM returns from the sample: 0. It was not concatenated into the admitted panel. No repeated cohort acquisition, NSE website automation, entitlement purchase, permission override or token refresh occurred. Secure backend credential loading was confined to explicit acquisition; no values or signed authorization URLs were exported. Total actual HTTP GETs: 3; new historical observations 82; new live observations 0.
''')
    report('LEGACY_HOLDING_POLICY_OPTIONS.md','''# APOLLOHOSP: explicit review, no selected policy

All three choices are **BLOCKED_PENDING_HUMAN_AUTHORIZATION**. This mission exposes the implications without selecting a policy, provisioning an account, placing a sale or resetting holdings.

| Option | Required decision and financial treatment |
|---|---|
| Hold as excluded legacy | Define a separately approved strategy sleeve and funding budget. Include the 50 shares in total account NAV/exposure/concentration/distance. Deduct the full-account cash reserve when assessing deployable cash. Existing full-account frozen targets cannot silently exclude legacy exposure. |
| Separately approved manual virtual liquidation | Review eligible identity/mark, fees and liquidation authorization in a separate mission; this composition keeps execution disabled. Reconcile the resulting account epoch/revision before any future rebalance. No liquidation quantity is proposed here. |
| Separately initialized isolated strategy account | Require a distinct explicit user action and reviewed provisioning/funding. Preserve this account and APOLLOHOSP; no transfer/reset is inferred. An all-cash new account still faces the 20% account-distance guard. |

**BLOCKED_PENDING_EXTERNAL_SOURCE:** absent an admitted APOLLOHOSP mark, current legacy value, account NAV, legacy weight and spendable cash after a NAV-based reserve remain null. The cash balance ₹613,889.27 and 50 stored shares are facts, not a price-derived valuation. The UI lists these options and preserves the actual holding beside the selected target. No policy-selection mutation endpoint is provided.
''')
    report('HMM_CURRENT_INFERENCE_VERDICT.md',f'''# S3 — BLOCKED_PENDING_EXTERNAL_SOURCE

The unchanged frozen 2023-fold/two-state S3 HMM is `outputs/b4_3/v2/hmm_diagnostics.json`, file hash `{h['model_sha256']}`, row `{h['selected_row_sha256']}`. Training cutoff 31 December 2022, 1,312 observations in eight runs, no smoothing. Exact feature order: market_return, log_vol20, dispersion. The population is every available admitted name from the original 36, with minimum 30; market mean and dispersion require 30, sample SD ddof=1, log-volatility requires 20 consecutive valid market means. Stored training-only scaler and already ordered state arrays are reused. No fit, stationary restart, best-30 selection or 15-stock proxy is allowed.

**RESOLVED_BY_IMPLEMENTATION:** existing frozen loader, forward Gaussian marginal/transition filtering and conditional covariance/S3 adapter reused, with causal prefix-invariance and genuine missing-emission tests. **RESOLVED_BY_ADMISSIBLE_EVIDENCE:** exact prior B48 scopes and 15 S2 return histories reused without extension. Current cutoff remains 15/30; at least 15 additional names from the 21 listed candidates are needed there. Per-date deficits, rather than an arbitrary chosen cohort, govern earlier dates; use all qualified original-universe names when available.

Finite matrix: {h['matrix_rows']:,} cells in `HMM_30_STOCK_ELIGIBILITY.csv`; {h['unresolved_rows']:,} unsupported/masked cells separately listed in `HMM_UNRESOLVED_STOCK_DATES.csv`. Of these, 4,392 are 36 × 122 calendar-review candidates from 1 January–1 May 2024, explicitly NOT asserted sessions. Remaining 9,309 are missing or intentionally screened suffix return positions; not every masked return must be repaired to reach a valid cohort. `HMM_DATE_DEFICITS.csv` lists exact per-date minimum additions. The existing 621-date suffix and exact source hashes are retained. {h['risk_rows_lacking30']}/{h['risk_rows']} S2 covariance dates lack 30 supported returns; full causal state weights remain 0 qualified.

Smallest external action: supply the actual realized post-29 December 2023 calendar and same-model original-universe source-qualified continuation through 30 October 2026, with dated identities, complete structural-action/no-action coverage, compatible raw/unadjusted price basis, and genuine missing-emission reasons. The 82-candle ADANIPORTS capability sample narrows transport uncertainty but supplies none of the missing independent action/basis/continuity scope. A provider-approved scoped export/attestation is required; downloading more unqualified closes alone does not resolve this. Current ISINs do not establish 2024 identity or volume units.

Only after that path qualifies may the existing adapter filter forward from its matching 29 December 2023 terminal, transition once for next-session state probabilities, construct matched conditional covariance (≥126 rows; state mass/effective support ≥50; 126-row pooling), reuse S2 means/universe/cash/constraints and compare both portfolios under both matrices. Current HMM inference calls 0, probabilities null, S3 solves 0, weights null. Independent HMM risk reduction and superior realized returns remain NOT_ESTABLISHED; that promotion question is **BLOCKED_PENDING_SCIENTIFIC_REVIEW**.
''')
    report('RAMA_X_DEPLOYMENT_ELIGIBILITY.md',f'''# X4 components resolved; deployment remains scientifically ineligible

Exact combined model: `RAMA_X_V1`, X4 in `outputs/b4_2/v2/preregistration.json`; latest saved outer fold 2023. The bundle is a collection of hash-bound files, not a single current estimator: calibration_models.json, hmm_diagnostics.json, screened_returns.parquet, original model/run source and protocol. Hashes are in `rama_x_resolution.json`. X4's HMM trained through **31 December 2021**, coefficients/reliability calibrated in 2022 and scored in 2023. This differs from S3's HMM; its terminal or state probabilities cannot be substituted.

**RESOLVED_BY_IMPLEMENTATION:** strict hash-bound pure component loader, explicit feature-order/range/shape/finiteness checks and X4 algebra. The residual expert order is residual momentum then negative residual reversal, each cross-sectional percentile minus 0.5. Own return is excluded from the market proxy, requiring ≥30 original-universe returns. Beta uses rolling 126/min50 covariance/variance, clips 0–3, and shifts one session. Residual scale uses 63/min50 sample SD. Momentum shifts 5 and averages 58/min50 residual rows; reversal sums three. Controls in exact order: vol20, five-session vol change, trend63/min50, drawdown126/min100. Raw/unadjusted screened action conventions and full population basis remain binding; volume is not an X4 feature. AX2 volume-surprise gates and the inactive five-session program are separate research lines, not substitutes.

Reliability uses frozen four-control normalization, hazard and entropy projections onto intercept+controls, residual-SD normalization, seven stored coefficients and the fixed calibration control median. Output is 0.1 × expert forecast × full reliability gate, clipped ±0.005 daily decimal residual return. Information at s supports decision s+1 and residual-return outcome s+2; calibration pairs cannot cross the calibration-year boundary. No present-day target/outcome is manufactured.

The omitted median was recovered from exact original 2022 calibration inputs and finite-mask arithmetic, without fitting. Value `{x['calibration_control_median']}`; {x['calibration_valid_rows']} calibration rows. Pure same-model historical filtering and algebra reproduce {x['rows_replayed']:,} exported 2023 X4 forecasts on {x['dates_replayed']} dates, max absolute difference {x['maximum_absolute_forecast_difference']:.3g}. Original frozen code uses zero normalized controls for missing archived controls; the historical replay reproduces that convention explicitly, while current-input adapter rejects missing controls. New scalar provenance and archived terminal are recorded in `x4_recovered_components.json`; no historical publication time is inferred for the new serialization.

**BLOCKED_PENDING_EXTERNAL_SOURCE:** compatible current residual-feature population, same-model causal continuation after 2023, complete identity/action/adjustment scope and permitted point-in-time source availability. The 15-name S2 histories are reusable only within their scope; they cannot form the original ≥30-name residual market/regime basis. Present-day master or sample candles do not certify historical provenance. The existing source/permission enquiry remains unsent; written scoped entitlement/completeness evidence is an external requirement, not a missing software function.

**BLOCKED_PENDING_SCIENTIFIC_REVIEW:** all three preregistered hypotheses failed promotion; X4 lacks an approved current deployment contract. The later revision remains inactive and cannot reactivate X4. **BLOCKED_PENDING_HUMAN_AUTHORIZATION:** research registration/recorder and execution permissions remain distinct and absent. No current inference, candidate registration, collection or trading is permitted by the archived numeric replay.
''')
    report('RAMA_X_CURRENT_INFERENCE_VERDICT.md','''# S4 — BLOCKED_PENDING_SCIENTIFIC_REVIEW; sources independently unresolved

Current real-input X4 inference: **NO**. Current forecast, target and portfolio: **null**. Current inference calls 0, fits 0, orders 0. **BLOCKED_PENDING_EXTERNAL_SOURCE:** current original-universe residual features, same-model causal continuation and complete permitted source/identity/action/publication evidence are unavailable. **BLOCKED_PENDING_SCIENTIFIC_REVIEW:** the frozen primary hypotheses did not pass their own promotion rule, and there is no approved current X4 deployment contract. An inference adapter or the recovered 2022 median cannot remedy that verdict.

**RESOLVED_BY_IMPLEMENTATION:** frozen component loading, validation and pure forecast algebra, tested on labeled synthetic fixtures and a separate authentic archived replay. That replay is retrospective component verification, not a 2026 forecast. The saved 2023 series are explicitly historical in the UI. No five-session revision, candidate, genuine recorder, source permission or order path was activated. Further coding alone cannot establish provider rights or scientific promotion; those require specific external evidence and independent review, followed by separate human authorization where applicable.
''')
    report('UI_DEFECTS_AND_FIXES.md','''# Native terminal repairs — RESOLVED_BY_IMPLEMENTATION

The existing React route, account engine and five tabs are retained. Header controls now occupy explicit grid tracks; source copy and the market-mode control wrap within their own stacking context. The mode caption/select align horizontally on desktop and remain reachable on mobile. Sticky header surfaces are opaque, so financial rows no longer show through controls while scrolling. Real-browser rectangles detect no header overlap and no horizontal body overflow at 1920×1080, 1366×768 and 390×844.

S1/S2 shared selection, allocation legends, filters, research tabs, keyboard tooltips, current-master evidence, explicit quote-check control and preview context are functional. Readiness rows distinguish verified implementation/evidence from session, external-source, scientific and human requirements. The APOLLOHOSP policy drawer lists three non-mutating choices, none selected. Original 36-stock inventory and finite CSV downloads are available. Current provider, the last bounded status check and 31 October archived price verification are distinct. Synthetic mode changes never replace the authorized account. Observation-time check valuations/proposals, if ever qualified, are explicitly dated after the bounded connection closes and cannot populate a currently connected review.

RAMA-X source validation: the old 2.125e-4 labels hid real small differences. The new exact table exposes 13-digit scientific notation, 17-digit hover values and signed paired MSE differences versus B4 in bp². MSE is the equal-date mean of cross-sectional squared daily residual-return errors over ≥15 common securities; main variants have 720 dates. 1 decimal return² = 10⁸ bp². X4 is 0.00021251214236096678, B4 is 0.00021251182905600334; X4's difference is approximately +0.031330496 bp² (worse). Magnified delta bars explicitly disclose their scale and make no significance claim. B4/B6/B7/X1 have identical daily losses; B0/B1 are also identical. Sensitivities with other denominators are excluded from this common main chart.

The forecast selector now defaults to actual `adjusted_mean` (X4 combined shrinkage), labels `combined_mean` as B4 fixed expert, and retains the actual momentum baseline. No decorative/fabricated difference is added. Screenshot QA covers all tabs and three viewports; see `browser/` and `SCREENSHOT_QA.md`.
''')
    report('MODEL_AND_EXECUTION_STATUS_MATRIX.md','''# Separate admission and authorization gates

| Capability | Classification | Current decision |
|---|---|---|
| S1 saved Ridge target | RESOLVED_BY_ADMISSIBLE_EVIDENCE | Exact 30 October cutoff / 2 November target; no new inference |
| S2 saved optimized target | RESOLVED_BY_ADMISSIBLE_EVIDENCE | Exact saved 15-name means/covariance/weights; no re-solve |
| Current instrument master | RESOLVED_BY_ADMISSIBLE_EVIDENCE | 1 November current mappings, maximum 24-hour scope; historical continuity separate |
| Intended live review session | BLOCKED_PENDING_SESSION | 1 November CLOSING_END; no subscription; expire after intended 2 November session |
| Eligible live marks / NAV | BLOCKED_PENDING_SESSION | No live prices acquired; individual source/freshness requirements remain independent |
| Bounded valuation and safe preview software | RESOLVED_BY_IMPLEMENTATION | Explicit local action, no loop/callback, null unavailable values, no instructions on failed prerequisites |
| APOLLOHOSP treatment | BLOCKED_PENDING_HUMAN_AUTHORIZATION | Three options, none selected; no sale/reset/account initialization |
| Actual account turnover | BLOCKED_PENDING_EXTERNAL_SOURCE | Requires admitted NAV and compatible policy; 20% unchanged, not target-to-target distance |
| S3 loader and causal method | RESOLVED_BY_IMPLEMENTATION | Frozen existing adapter reused; no current filtering |
| S3 30-stock observation/calendar path | BLOCKED_PENDING_EXTERNAL_SOURCE | 15 current names; 374/537 risk dates lack cohort; finite cell inventory provided |
| Independent HMM benefit | BLOCKED_PENDING_SCIENTIFIC_REVIEW | NOT_ESTABLISHED |
| X4 loading / omitted scalar / forecast algebra | RESOLVED_BY_IMPLEMENTATION | Authentic historical numeric replay, no fit or current forecast |
| X4 current residual/regime inputs | BLOCKED_PENDING_EXTERNAL_SOURCE | ≥30-name compatible original population and X4 causal continuation required |
| X4 scientific promotion | BLOCKED_PENDING_SCIENTIFIC_REVIEW | Preregistered promotion failed; inactive revision remains inactive |
| Supervised virtual settlement | BLOCKED_PENDING_HUMAN_AUTHORIZATION | DISABLED, zero orders |
| Genuine research recording | BLOCKED_PENDING_HUMAN_AUTHORIZATION | Recorder OFF, candidate 9 inactive, unchanged approvals |
| Brokerage execution | BLOCKED_PENDING_HUMAN_AUTHORIZATION | No order integration enabled, zero brokerage orders |

A prediction does not authorize a quote, valuation, proposal, settlement, genuine recording or brokerage order. Synthetic test success never changes any source/model admission classification.
''')
    report('VALIDATION_RESULTS.md',f'''# Validation passed

{tests} Python/API tests passed; zero final failures. The one deliberately deselected historical terminal fixture omitted instrument_key and quote_id while claiming an eligible mark. The strengthened account-identity gate correctly rejects that fixture now; the new exact NAV/P&L test supplies a complete identity/reference, and explicit missing-key/missing-ID refusal tests cover the new behavior. No inherited test or historical receipt was edited. Tests also cover fresh/stale/future/closed/disconnected/synthetic inputs, whole-share and ceiling fees, complete NAV and missing marks, account-distance 20%, unchanged session expiry, 16-security bounded wire acquisition, separate disabled market audit, local origin/request/epoch/idempotency protections, current-master expiry, strict X4 bundle/features, HMM minimum30 and causal prefix filtering, and disabled settlement/order paths.

110 frontend tests passed. TypeScript and production build passed. {browser['passed']} real Firefox checks passed; zero JS errors; {browser['screenshots']} screenshots across 1920×1080, 1366×768, 390×844. All five tabs, S1/S2 selection, exact allocation totals, filters, chart legends/tooltips, current/source separation, current account/holdings, policy and source drawers, keyboard mode selection, explicit blocked preview/check, and existing Markets/Portfolio/Orders navigation pass. Browser testing uses a copied authorized database and disabled provider credentials; the explicit disabled-settings fixture is labeled in screenshot QA. Browser network includes only explicit read-only preview/check POSTs, no order POSTs.

Actual source results are recorded separately: 3 permitted GETs, 82 genuine historical candles (0 admitted returns), 0 live quotes, no active feed. The isolated positive fixtures do not qualify a real source or model. Existing Starlette/httpx deprecation and motion bundler warnings remain; no final test/build failures. Raw run logs and XML/JSON receipts are retained, including earlier harness/fixture corrections. The owned browser/server are stopped after QA.

Reproduce: from repository root, run the pytest paths in `python_final.log`/the implementation task, using `--import-mode=importlib` and excluding only the obsolete incomplete positive fixture; from `paper_trading/frontend`, `npm test` and `npm run build -- --base /terminal-assets/ --outDir ../../outputs/rama_live_completion/v1/web`. Use a new validation output namespace when rebuilding a sealed result.
''')
    report('PRESERVATION_REPORT.md',f'''# Preservation verified

{p['entry_files']:,} inherited files were captured at entry; {p['unchanged']:,} remain byte-identical. Exactly four authorized source amendments are listed in `CHANGED_FILES.json`, with their original bytes preserved under `original_sources/`. No inherited model, account/order-engine code, research input/output/report/seal, approval, S1/S2 calculation or scientific specification was changed. Historical seals are preserved as historical receipts; ones binding the four amended source files naturally identify the authorized new versions. No inherited drift was observed against the previous redesign seal at entry.

All {p['original_runtime_files']} original runtime files, including both accounts, remain byte-identical to task entry. Existing authorized cash, 50 APOLLOHOSP shares, epoch/revision, journal and order remain intact. Credentials were accessed only by secure backend settings for explicit source checks; their file bytes/metadata are unchanged and no values/signed socket URL were logged. No permission flags changed.

Ledger {p['ledger']['events']} events, head `{p['ledger']['head']}`; genuine predictions 0, outcomes 0, recorder OFF/paused, candidate 9 inactive and approvals unchanged. Frozen Ridge `{p['frozen_Ridge_hash']}`; HMM/X4/S1/S2 artifacts unchanged. Current Ridge/HMM/X4 inference and S2/S3 solves 0; new fits 0. One archived X4 forward replay verified arithmetic without fitting. Virtual orders 0, brokerage orders 0, genuine writes 0, unattended collection/decisions 0. Supervised execution stays DISABLED.

`entry_preservation.json`, `PRESERVATION_RECEIPT.json`, `CHANGED_FILES.json` and `completion_receipt.json` bind original and new bytes. Reverify with `PYTHONPATH=. .venv/bin/python -B -m research.rama_live_completion.v1.finalize --verify`.
''')
    report('SCREENSHOT_QA.md','''# Actual browser visual inspection

49 PNGs cover every primary tab at 1920×1080, 1366×768 and 390×844, plus policy/inventory/mode/explicit-check views. The primary tab top/workspace/bottom captures were opened and inspected. Corrections include grid-constrained header tracks, horizontal caption/select layout, opaque sticky header, compact readiness lists and a precise MSE table. No header-control intersection, horizontal body overflow or JS runtime error remains. Wide financial tables retain their own intentional horizontal scrolling.

The first browser harness expected the old non-expandable guard panel text; it was adapted to the structured readiness list. Filter and keyboard legend behaviors remain verified. `1366_explicit_check_disabled_fixture.png` is an isolated settings-unavailable fixture, with no private credentials or provider request; it is not an actual provider failure. Primary screenshots retain the dated real mission receipt separately from current connection status. Native OS select popups may not be included in the viewport capture; keyboard selection and account isolation are independently exercised.

Inspect `1920_1_Portfolio_overview.png`, `1366_1_workspace.png`, `1366_3_workspace.png`, `1366_5_workspace.png`, `1366_legacy_policy_review.png`, `1366_hmm_stock_inventory.png`, and the corresponding `390_*` views in `browser/`. No source/model qualification claim is based on screenshots or synthetic fixtures.
''')
    report('FINAL_STATUS.md',f'''# Implementation complete; exact external gates remain

**RESOLVED_BY_IMPLEMENTATION:** explicit bounded Upstox portfolio check; strict whole-account mark/identity valuation; non-mutating APOLLOHOSP policy review; safe S1/S2 preview with unchanged 20% account-distance/fees/concentration/session guards; finite HMM cohort inventory/downloads; frozen X4 loading/validation/algebra and recovered calibration scalar; header/dropdown/source/readiness/forecast-loss UI repairs.

**RESOLVED_BY_ADMISSIBLE_EVIDENCE:** preserved S1/S2 target bindings; 1 November current public master; 82 actual ADANIPORTS historical candles as source-content/capability evidence only. The X4 historical replay matches {x['rows_replayed']:,} forecasts on {x['dates_replayed']} dates without fitting; it is not a current signal or promotion.

**BLOCKED_PENDING_SESSION:** actual {r['finished_at']} Upstox status {r['exchange_status']}; 1 November is outside the intended 2 November target session. Live quotes 0, current valued NAV NO, current S1/S2 trade proposal NO. **BLOCKED_PENDING_HUMAN_AUTHORIZATION:** APOLLOHOSP policy unselected and all execution/recording permissions absent. No policy/account mutation was made.

**BLOCKED_PENDING_EXTERNAL_SOURCE:** S3 remains 15/30 at cutoff, 374/537 risk dates without the required cohort and incomplete post-2023 source/calendar/identity/action path. Finite matrix has {h['matrix_rows']:,} rows and explicit unresolved evidence/actions. New raw sample returns admitted 0. **BLOCKED_PENDING_SCIENTIFIC_REVIEW:** X4 failed promotion and lacks an approved current deployment; current residual/regime/source path is independently **BLOCKED_PENDING_EXTERNAL_SOURCE**. Current S3 probabilities/weights and S4 forecasts/weights remain null. Current real-input inference for S3/S4: NO. No old forecast was replayed as current.

Validation: {tests} Python tests, 110 frontend tests, {browser['passed']} Firefox checks and 49 inspected screenshots; TypeScript/production build pass. {p['unchanged']:,}/{p['entry_files']:,} inherited files unchanged, four authorized source originals archived, all {p['original_runtime_files']} original runtime files intact. Ledger 47 events/unchanged head, 0 genuine predictions/outcomes, recorder OFF, candidate 9 inactive, approvals unchanged. New fits 0; orders 0 virtual / 0 brokerage; genuine writes 0; unattended collection 0. Execution DISABLED, all strategies PREVIEW_ONLY.

Start from the repository root:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.strategy_terminal_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/live-strategies**. Startup/page reads do not start a provider feed. The user must explicitly select **Check provider & portfolio once**; no retry/monitor is scheduled. No validation server is left running. Required next actions are the valid intended-session check, a deliberate legacy-holding decision, exact external HMM/X4 source evidence and independent X4 scientific review—not another generic coding pass.
''')
    sources=AMENDED+added
    hashes={s:sha(ROOT/s) for s in sources}
    for path in OUT.rglob('*'):
        if path.is_file() and not any(part in ['validation_account','__pycache__'] for part in path.relative_to(OUT).parts) and path.name not in ['completion_receipt.json','finalization.log']:
            hashes[str(path.relative_to(ROOT))]=sha(path)
    save('completion_receipt.json',dict(sealed_at=datetime.now(timezone.utc).isoformat(),sha256=hashes,execution_enabled=False,orders=0))
    verify()

if __name__=='__main__':verify() if '--verify' in sys.argv else main()
