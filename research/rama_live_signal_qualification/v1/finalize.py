"""Close the qualification package; no network, signal generation or old writes."""
import csv,hashlib,io,json,sys
from datetime import datetime,timezone
from pathlib import Path
import xml.etree.ElementTree as ET
from research.rama_live_signal_qualification.v1.preserve import ROOT,OUT,verify as preserve

SOURCES=['paper_trading/qualified_rank_history.py','paper_trading/qualified_rank_api.py']+[
    'research/rama_live_signal_qualification/v1/'+n+'.py' for n in ['acquire','official','audit','test_admission','test_api','preserve','finalize']]
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(name):return json.loads((OUT/name).read_text())
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def report(name,text):
    with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def counts(name):
    e=ET.parse(OUT/name).getroot().find('testsuite')
    return {k:int(e.get(k,'0')) for k in ['tests','failures','errors','skipped']}
def verify():
    state=preserve();seal=read('completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    if bad:raise ValueError('NEW_QUALIFICATION_SEAL_CHANGED:'+repr(bad))
    print(json.dumps(dict(status='PASS',protected=state['protected_files'],runtime=state['runtime_files'],
        ledger_events=state['ledger']['events'],recorder=state['recorder'],current_signal_computed=False,
        completion_sha256=digest(OUT/'completion_receipt.json')),sort_keys=True))
def main():
    state=preserve();result=read('admission_result_final.json');inventory=read('history_inventory.json');acquisition=read('acquisition_summary.json')
    new,old=counts('tests_decisive.xml'),counts('regressions.xml')
    assert new==dict(tests=36,failures=0,errors=0,skipped=0) and old==dict(tests=58,failures=0,errors=0,skipped=0)
    assert not result['current_signal_computed'] and result['eligible_count']==0 and result['scores'] is None
    assert acquisition['new_daily_candles_received']==390 and acquisition['new_action_records_received']==1
    save('preservation_receipt.json',state)
    save('test_receipt.json',dict(new_tests=new,prior_shadow_regressions=old,total_passed=94,total_failed=0,
        source='Focused Python/API tests; no full repository/frontend/browser/C++ suite rerun',
        positive_inference_cases='Synthetic fixtures only, never reported as real signals',
        no_current_real_model_inference=True,no_new_fits=True,actual_acquisition_not_mocked=True,
        earlier_development_failures_retained=True,earlier_runs_not_pooled=True,
        prior_legacy_gitignore_failure_not_retested_or_repaired=True,
        deterministic_identical_fixture_inputs=True,blocked_real_path_model_function_prohibited=True))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],
        added_source_sha256={p:digest(ROOT/p) for p in SOURCES},output_namespace=str(OUT.relative_to(ROOT)),
        no_changes_to_model_protocol_ledger_approvals_credentials_or_prior_seals=True))
    fields=['symbol','isin','instrument_key','data_qualified','valid_returns','observed_closes','latest_observed_session','cutoff','reasons']
    with (OUT/'history_admission_matrix.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in result['rows']:w.writerow({k:';'.join(row[k]) if k=='reasons' else row[k] for k in fields})
    report('FIRST_SHADOW_SIGNAL_VERDICT.md',f'''# BLOCKED — no genuine current RAMA-Rank signal computed

Evaluation: **{result['evaluated_at']}** (31 October 2026). Latest requested completed cutoff: **30 October 2026**. Next scheduled regular decision session: **2 November 2026**, with a pre-open deadline of 09:15 Asia/Kolkata. No Saturday session or backdated 26 October prediction was invented.

**0 of the required 15 stocks qualify together.** The frozen Ridge inference function was not called on current real inputs. Scores, ranks and input-feature forecasts remain null; no target or order was produced. The adapter and optional actual-app API are implemented and tested, including a qualified synthetic path; this does not make a current real-input prediction admissible.

**Real Upstox observations were consumed for qualification:** one current public master; three successful authenticated read-only GETs; two 195-candle ICICIBANK history responses (**390 observations / 195 distinct sessions**) through 30 October; and one corporate-action record. No LTPC/websocket observation was collected. There was no permission change or token refresh. The secure backend loader accessed the private configuration without exposing credential values.

The pilot is stable under the two-observation policy. All **190 overlapping OHLCV tuples** match the saved history exactly; zero conflicts or silent overwrites occurred. Current provider mappings match all **36 frozen-universe instrument keys/ISINs**. These facts do not extend independent historical identity or price-basis evidence automatically.

The existing authenticated B4.8 V3 review supported 33 names for its **16 January–23 October** input scope and the **26 October** signal session. It remains preserved and valid within that recorded scope. The earlier integration's blanket missing-history description was incomplete; this mission reuses the later evidence instead of discarding it. Its earlier score exports were not read or replayed as current scores.

The present 190-close feature window is **23 January–30 October**. Identity, action-coverage and price-basis reviews all stop at **23 October**, so every name lacks a current scope extension. Only ICICIBANK has two newly observed stable cutoff histories; the other 35 names lack newly observed cutoff bars. Three ordinary official-source requests for a 30 October bhavcopy, security file and 24–30 October action range timed out. No received official bytes or current complete export is claimed. No access control was bypassed and no indefinite retry or speculative whole-universe collection was started.

This is a data-admission blocker, not evidence of a bad model, missing token, required Ridge retraining or a need to enable the genuine recorder. Current-market closure is not itself a Rank blocker: completed daily inputs may support an after-close/pre-open shadow ranking when qualified. A fresh LTP quote is not a substitute or a prerequisite for that daily feature calculation.

Genuine prospective ledger: **47 events**, unchanged head, zero predictions/outcomes; recorder OFF, candidate 9 inactive, approvals unchanged. Virtual orders **0**, real orders **0**, new fits **0**, unattended collection **0**. No current alpha or independently established risk/return improvement is claimed.
''')
    report('HISTORY_ADMISSION_RESULTS.md', '''# Read-only history admission results

| Gate | Observed result | Qualification |
|---|---|---|
| Existing scoped history | 7,956 saved normalized real Upstox rows audited; B48 V3 reconstruction and source closure verified | Reusable inside recorded scope; not a current forecast |
| Current instrument identities | Public Upstox master resolves all 40 app names; all 36 frozen keys/ISINs agree | Current mapping established, effective historical interval still needs extension |
| Private source access | Three authenticated GETs returned successful envelopes | Existing private read-only access works; no broader license or execution permission inferred |
| Pilot history | ICICIBANK 195 candles in each of two responses through 30 October | 390 received observations, 195 distinct dates |
| Pilot completion | Two full normalized OHLCV observations agree, separated by more than two seconds and after cutoff close plus 30 minutes | Completion policy passes for this pilot; not an exchange-finality guarantee |
| Price/volume reconciliation | 190 old/new overlapping OHLCV tuples agree | Zero conflicts; both sources retained |
| Current stable cross-section | 1/36 names observed twice at the new cutoff | At least 15 jointly eligible names required |
| Identity/basis/action intervals | Current supported intervals 0/36; prior reviewed intervals end 23 October | All three need scoped extension through 30 October |
| Official refresh | Three bounded ordinary public requests timed out | No current official archive/export received or inferred |
| Final admission | 0 jointly eligible names | BLOCKED; no current real feature/model inference |

Exact per-stock results are in `history_admission_matrix.csv` and `admission_result_final.json`. ICICIBANK has 190 observed closes in the current window and 187 screened returns; its only remaining reasons are the three out-of-date interval reviews. Other names retain missing/masked current-cutoff and stability reasons as well. Valid historical numeric counts never override these reasons.

The adapter verifies server-side allowlisted evidence hashes, actual observation/review timestamps before evaluation, unchanged model and freeze bindings, all frozen processing pins, admitted session adjacency and the after-close/pre-open window. It refuses missing or future evidence, wrong identities, stale current mappings, changed units, unknown action dates, source conflicts, removed known-event masks, fabricated return ratios, insufficient history and nonfinite current features. It independently ties each finite return to the observed adjacent closes. Known ex-dates and following intervals remain masked with the original screen; there is no forward filling, price rescaling or fabricated adjustment.

The scoped identity/basis reviews are the existing authenticated composite reviews, not newly asserted lifetime certificates. A current ticker/ISIN point is not extended into an interval by assumption. No requirement for impossible original download timestamps or full historical execution certification was added. New retrieval timestamps represent new observations available prospectively; original publication timestamps remain unknown.

Model compatibility: the exact final-v1 freeze snapshot used by B48 V3 is selected, with the same coefficient/preprocessing artifact and six code pins. The older root freeze copy contains two superseded processing pins for ledger/service; it is preserved and not treated as the authoritative V3 snapshot or silently relaxed. See `model_compatibility_audit.json`. Genuine candidate registration/approval remains independent and untouched.

Production integration is additive: `paper_trading.qualified_rank_api:create_app` composes the existing actual Live Strategies/QuantLab factory. `GET /api/v2/qualified-rank` performs admission only, never model inference or network collection. The local-guarded explicit `POST /api/v2/qualified-rank/evaluate` accepts only an idempotency identifier and attempts inference only after all gates pass. There are no feature/model/price uploads or execution/activation endpoints. Requests and diagnostic history are bounded; duplicate requests retain their original evaluation result and timestamp. No new frontend assets or older sealed source were changed.
''')
    report('RIDGE_FEATURE_REQUIREMENTS.md', '''# Exact frozen Ridge daily-history requirements

Frozen model file: `outputs/b4_3/v2/models/ridge_2023.json`, SHA256 `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`. Canonical prospective artifact including the empty indicator-index list: `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4`. Authoritative scope: the final-v1 freeze snapshot used by the B48 V3 review. No coefficient, scaler, imputation rule, feature order, universe, horizon or training data was changed.

The model has 15 features in this exact order. Let r be an admitted daily raw-close price return, l=log(1+r), and m the cross-sectional arithmetic mean return requiring at least 15 observations on that date. Every feature is shifted one admitted session into the decision slot.

| Feature | Existing exact calculation |
|---|---|
| ret1 | Previous completed admitted return |
| ret5 | exp(sum of five log returns) − 1; five required |
| momentum20 | exp(sum of 20 log returns) − 1; all 20 required |
| logsum60 | Sum of logs over 60 slots; at least 50 |
| vol20 | Sample return SD over 20 slots; at least 15 |
| vol60 | Sample return SD over 60 slots; at least 50 |
| downside20 | Square root of mean squared min(r,0), 20 slots/minimum 15 |
| beta60 | Rolling stock/market sample covariance divided by market variance, 60 slots/minimum 50 |
| relative20 | Stock 20-session compounded price return minus compounded market proxy return |
| momentum_rank | Cross-sectional percentile of stock momentum20 |
| volatility_rank | Cross-sectional percentile of vol20 |
| market20 | exp(sum of 20 market log returns) − 1 |
| market_vol20 | Market sample SD over 20 slots; all 20 |
| breadth | Positive-return count divided by nonmissing stock-return count |
| dispersion | Cross-sectional sample return SD |

Minimum eligibility is **126 valid stock returns in the prior 189 slots**, plus a current finite return, finite momentum20/vol60 and ultimately every finite required feature. This is not a requirement for 126 consecutive returns. An ideal gap-free minimum is 127 closes, but the existing prospective context requires at least a 128-session calendar prefix and inspects up to 190 closes. Event masks and missing observations may require more physical source history. Current evaluation uses the last **190 close sessions, 23 January–30 October 2026**, yielding at most 189 within-window returns.

At least 15 names must qualify coherently from the unchanged 36-name frozen universe. Data-only eligibility and finite-feature exclusions determine the cross-section; no model score, future label or realized performance selects names. The market basket and cross-sectional ranks are recomputed on the final eligible set, with fixed-point finite-feature checks. The current row is appended empty, so completed features are shifted once without consuming decision-session prices.

Inference is the existing saved standardization followed by the saved Ridge dot product and intercept. Current nonfinite features cause abstention; no new median/scale fitting or imputation fallback is introduced. Outputs are 20-session ranking scores and ranks, not calibrated monetary returns. Markowitz's 600-in-756 risk history and expected-return calibration are separate requirements and are not imposed on this Rank-only attempt.

History must have a qualified calendar, instrument/effective identity, unadjusted-consistent share units/basis, scoped corporate-action coverage, retained event masks, raw source bindings and availability before the actual decision. The latest cutoff must be the preceding admitted session and stable under two post-close observations at least two seconds apart. The decision must occur after close plus 30 minutes and before the next scheduled open, with no backdating. Original training survivorship and retrospective source limitations remain disclosed, not newly certified or repaired.

LTPC ticks alone cannot supply these windows. The existing historical endpoint returns OHLC candles and requires authenticated requests; API format reference: [Upstox historical candles V3](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/). Actual permissions/access here are evidenced by the recorded successful requests, not inferred solely from that documentation.
''')
    report('NEXT_UNBLOCKING_ACTIONS.md', '''# Smallest exact unblocking work

1. **Extend the existing supported reviews from 23 to 30 October 2026.** Preserve the already authenticated prefix. Obtain current dated independent NSE identity/unit/price anchors and a source-authenticated action query/export covering 24–30 October, or equivalently scoped authoritative issuer/exchange evidence. Reconcile new events, security IDs, face values, share units and raw OHLC units with the current provider observations. An empty/default filter, matching ticker or two same-provider responses cannot substitute for this review. The three direct public requests timed out; their receipts remain available for a later ordinary browser/download workflow. No access-denial bypass or repeated acquisition campaign is required or authorized by the adapter.

2. **Reach at least 15 jointly qualified current histories.** ICICIBANK already has two stable observations and a complete numeric window, so at least 14 additional supported frozen names are needed. Use evidence-only selection from the unchanged frozen universe. Obtain bounded same-source histories through the required cutoff twice under the completion policy; preserve and reconcile all overlap revisions and conflicts. Refresh only within the existing private source permissions. No credential renewal is indicated by this run: all three authenticated reads succeeded.

3. **Recheck clock and current identity at the actual attempt.** Current master observations expire after 24 hours in the adapter; a later operator attempt may need a new master. Reconfirm the previous completed cutoff and next admitted session. The present candidate is 30 October → 2 November, not 23 October → 26 October. If that decision window has closed, advance to the then-current qualified cutoff/session rather than replaying this run or backdating availability. Preserve unknown original publication times as unknown.

4. **Run one explicit read-only shadow attempt after all gates pass.** The adapter is now implemented. Bind the new scope/evidence to a new versioned review and input manifest; admit at least 15 finite coherent feature rows; use the exact saved Ridge arithmetic. Do not enable the genuine recorder, alter its processing commitment, retrain, fit new calibration or create orders. Shadow feasibility and source admission do not establish predictive advantage or authorize future paper execution.

The original 33-name V3 qualification need not be re-proven from scratch, and no full lifetime action-absence certificate or invented original download date is requested. Only a defensible extension and a current joint feature cross-section are missing. Old reviews/scores must remain historical. Genuine ledger registration, approvals and prospective statistical evaluation stay separate and OFF.
''')
    report('VALIDATION_AND_PRESERVATION.md',f'''# Focused validation and preservation

**94 focused tests pass, zero failures:** 36 new adapter/API tests and 58 retained shadow-integration regressions. Cases cover frozen bindings, exact feature arithmetic, masked nonconsecutive history, current effective intervals, session/cutoff timing, observed availability, source tampering, return/close consistency, missing cross-section, stability of full bar contents, unit/action conflicts, forbidden model overrides, read-only GET behavior, explicit/idempotent requests and no execution or provider polling. The real current path is tested with the inference function replaced by a failure sentinel; it remains blocked without calling that function. Qualified positive cases are explicitly synthetic software fixtures and are never presented as real signals. The existing Starlette/httpx deprecation warning remains.

Earlier development receipts are retained: one check caught selection of an older root freeze with superseded processing pins; the exact final-v1 snapshot used by V3 was selected without altering any freeze. An API test caught the original SPA catch-all preceding the additive GET; the new routes are now ordered before that fallback, with no old route/source edits. Decisive receipts are `tests_decisive.xml` and `regressions.xml`; repeated runs are not pooled. The complete repository/frontend/browser/C++ suites were not rerun because no UI, dependencies or C++ changed. Prior sealed build/browser receipts remain preserved. The older known B0 `.gitignore` regression mismatch was not repaired or relabeled.

All **{state['protected_files']:,} protected files** and **{state['runtime_files']} original runtime files** match, including the completed shadow-integration seal and all prior reports, models and approvals. Genuine ledger is **47 events**, head `{state['ledger']['head']}`, zero predictions/outcomes, recorder OFF/paused and candidate 9 inactive. No registration, approval, collection activation, schedule, account mutation, order or fit occurred. Nine source files were added; exact paths/hashes are in `CHANGED_FILES.json`.

The existing secure loader was used for the authorized reads. Credential values were never printed or recorded, and `.env` inode/size/mode/modification time match the baseline. Raw received market data is isolated in this mission's private content-addressed files (mode 0600), with separate timestamped receipts. Neither provider permissions nor the original active mapping pointer was changed. No validation server or browser was started, and no background process remains required.

Recheck without source requests or model inference:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
PYTHONPATH=. .venv/bin/python -B research/rama_live_signal_qualification/v1/finalize.py --verify
```

To rerun focused tests, use a fresh scratch path and leave sealed receipts untouched:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_live_signal_qualification/v1/test_admission.py research/rama_live_signal_qualification/v1/test_api.py
```

Optional actual-app factory: `paper_trading.qualified_rank_api:create_app`. It preserves the existing frontend and adds `GET /api/v2/qualified-rank` and explicit local `POST /api/v2/qualified-rank/evaluate`. GET never generates a forecast or performs network retrieval. Later requests outside this version's decision window fail closed; archived results retain their original timestamps.
''')
    report('FINAL_STATUS.md', '''# Qualified-history adapter implemented; first current signal blocked

Current real RAMA-Rank signal computed: **NO**. Jointly eligible current names: **0/15 required**. Latest cutoff assessed: **2026-10-30**; next scheduled session **2026-11-02**. No real current Ridge inference, target or order was generated.

Real Upstox observations consumed: **YES, for qualification only**. One current public master, two authenticated history responses of 195 candles each (390 observations, 195 distinct sessions), and one corporate-action record. All 36 frozen instrument identities agree with the current provider mapping. The ICICIBANK pilot has a stable current cutoff and 190 exact historical OHLCV overlap matches. New LTPC/websocket observations: **0**.

Remaining blockers: independently supported identity/action/price-basis intervals stop at 23 October for all names; three current official-source GETs timed out; only one name has newly observed stable current history. At least 15 coherent qualified names and a reviewed scope extension are required. The prior 33-name B48 V3 real-input preview remains preserved for its original cutoff and was not reused as current evidence.

Implementation: read-only typed history admission, source/model/freeze/code/timestamp checks, exact-return checks, retained event masks, coherent feature admission and conditional saved Ridge arithmetic; optional actual-app API with admission-only GET and explicit idempotent POST. No old source, seal, model, protocol or approval was edited.

Validation: **36 new tests + 58 shadow regressions = 94 passed, 0 failed**. Preservation: **6,637 protected files and 130 runtime files unchanged**. Genuine ledger remains **47 events**, original head, zero predictions/outcomes; recorder OFF and candidate 9 inactive. Credentials were accessed only through the existing secure loader, never logged or modified. Virtual orders **0**, real orders **0**, new model fits **0**, unattended collection **0**.

Read FIRST_SHADOW_SIGNAL_VERDICT.md, HISTORY_ADMISSION_RESULTS.md, RIDGE_FEATURE_REQUIREMENTS.md and NEXT_UNBLOCKING_ACTIONS.md for exact evidence and the smallest next work.
''')
    excluded={'scratch','__pycache__'}
    paths=[ROOT/p for p in SOURCES]+[p for p in OUT.rglob('*') if p.is_file() and not any(x in p.parts for x in excluded) and p.name not in {'completion_receipt.json','finalization.log'}]
    save('completion_receipt.json',dict(schema='RAMA_CURRENT_RANK_QUALIFICATION_V1',sealed_at=datetime.now(timezone.utc).isoformat(),
        sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(paths))},excluded_directories=sorted(excluded),
        excluded_in_flight_logs=['finalization.log'],current_signal_computed=False,
        real_authenticated_candle_observations_consumed=390,unique_candle_sessions=195,source_action_records=1,
        orders_executed=0,new_fits=0,protected_ledger_changed=False,state='BLOCKED_CURRENT_SCOPE_EXTENSION_AND_CROSS_SECTION'))
    verify()
if __name__=='__main__':
    if sys.argv[1:]==['--verify']:verify()
    elif not sys.argv[1:]:main()
    else:raise SystemExit('Use --verify for read-only checks')
