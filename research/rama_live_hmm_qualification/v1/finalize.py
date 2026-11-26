"""Seal the HMM admission verdict, actual-app integration and preservation."""
import csv,json,sys
import xml.etree.ElementTree as ET
from .core import ROOT,OUT,S2,read,save,now,digest
from .preserve import verify as preserve

SOURCES=['research/rama_live_hmm_qualification/v1/'+name+'.py'for name in
    ['core','audit','test_hmm','test_api','serve_validation','verify_browser','preserve','finalize']]+[
    'paper_trading/live_hmm_api.py','paper_trading/frontend/src/current-hmm.js']


def report(name,text):
    with(OUT/name).open('x')as f:f.write(text.strip()+'\n')


def xml(name):
    e=ET.parse(OUT/name).getroot().find('testsuite')
    return {k:int(e.get(k,'0'))for k in ['tests','failures','errors','skipped']}


def verify():
    state=preserve();seal=read(OUT/'completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items()if not(ROOT/p).is_file()or digest(ROOT/p)!=h]
    if bad:raise ValueError('HMM_QUALIFICATION_SEAL_CHANGED:'+repr(bad))
    if(OUT/'CURRENT_S3_PORTFOLIO.csv').exists():raise ValueError('UNQUALIFIED_S3_FILE')
    print(json.dumps(dict(status='PASS',HMM_observations_qualified=False,current_filter_executed=False,
        S3_computed=False,S2_preserved=True,protected_files=state['protected_files'],sealed_files=len(seal['sha256']),
        ledger_events=state['ledger']['events'],ledger_head=state['ledger']['head'],orders=0,
        completion_sha256=digest(OUT/'completion_receipt.json')),sort_keys=True))


def main():
    state=preserve();p=read(OUT/'qualification_payload.json');requirement=read(OUT/'frozen_HMM_requirements.json')
    admission=read(OUT/'observation_admission.json');risk=read(OUT/'risk_date_state_admission.json')
    row=requirement['row'];s2=read(S2/'CURRENT_S2_CALCULATION.json')
    assert p['s3']['weights']is None and p['hmm']['filtered_probabilities']is None
    assert not(OUT/'CURRENT_S3_PORTFOLIO.csv').exists()
    new,retained=xml('tests_decisive.xml'),xml('regressions.xml');browser=read(OUT/'browser/browser_receipt.json')
    assert new==dict(tests=59,failures=0,errors=0,skipped=0)
    assert retained==dict(tests=72,failures=0,errors=0,skipped=0)
    assert browser['passed']==20 and browser['failed']==0
    save('preservation_receipt.json',state)
    save('validation_receipt.json',dict(new=new,retained=retained,python_passed=131,python_failed=0,
        actual_browser_passed=20,actual_browser_failed=0,JS_syntax='PASS',dashboard_build='NOT_RUN_OR_NEEDED',
        current_HMM_filter_calls=0,current_S3_allocator_calls=0,new_S2_allocator_calls=0,
        Ridge_or_HMM_fits=0,orders=0,credentials_loaded=False,provider_enabled_in_validation=False,
        original_runtime_accounts_used=False,validation_server_closed=True,repeated_attempts_not_pooled=True))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],
        added_source_sha256={s:digest(ROOT/s)for s in SOURCES},output_namespace=str(OUT.relative_to(ROOT)),
        preserved_S2_weights_and_receipt=True,preserved_existing_dashboard_bundles=True))
    report('FROZEN_HMM_DEPLOYMENT_AUDIT.md',f'''# Frozen two-state HMM audited; current deployment input gate BLOCKED

The selected archived artifact is the **2023fold,2state** row of `outputs/b4_3/v2/hmm_diagnostics.json`, file SHA256 `{requirement['model_file_sha256']}`, canonical selected-row SHA256 `{requirement['selected_row_sha256']}`. Parameter cutoff is **31December2022**;1312complete training observations in8contiguous runs,23iterations, no smoothing. Minimum500training rows describes the existing fit; this mission did not fit or change the model/scaler.

Transition matrix, in saved training-log-volatility state order:

```text
[[0.9842940909524373,  0.015705909047562746],
 [0.01895076647619726, 0.9810492335238027]]
```

Stored initial prior is `[0.6235706927614997,0.3764293072385004]`, used at the original first training session without a preceding transition. It is **not a current probability**. The saved emission means,2x3x3diagonal covariance matrices, initial prior, transition, state order and training-only scaler are complete in `frozen_HMM_requirements.json`; dimension/finiteness/probability/positive-covariance checks pass. Stored arrays are already reordered; a second permutation would break their meaning.

Exact observation order from `research/b4/pilot.py::features`:

1. `market_return`: equal-weight mean of qualified daily price returns across the **original36-name universe**, only when>=30valid names.
2. `log_vol20`: natural log of sample SD(ddof1) of20consecutive finite market means; no shortened window or zero-volatility logarithm.
3. `dispersion`: sample cross-sectional SD(ddof1), also requiring>=30valid names.

Frozen center `[0.0008042757944093983,-4.740728651149041,0.015699218555980818]`; scale `[0.011532966607710563,0.42768050006800495,0.005810098828405261]`. No current normalization fit is allowed. Raw-close corporate-action/identity masks must match the existing source convention. The15-stock S2investment pool is distinct from this36-name regime-observation population; choosing a convenient best30subset would change the feature definition.

The original complete-run EM fit separated missing training sequences. **Subsequent inference behaves differently:** `research/nse_alpha_repair/filtering.py::forward_filter` follows every admitted session, marginalizes observed Gaussian dimensions, and applies transition-only propagation for genuinely known absent emissions. It does **not reset** after a gap. Holidays outside the explicit clock consume no transition. Unavailable/unqualified market history must not be relabeled as a genuine missing emission to manufacture a posterior. This corrects any generic earlier description implying a reset rule.

The saved same-model filtered file extends through29December2023 and can be identified by source/model binding. It supplies a historical terminal candidate, not a current state. A qualified full clock and observation continuation to30October2026, or an independently justified full same-model replay, is absent. In particular,1January–1May2024lies before the admitted621-session suffix, and the broader historical path is not source-qualified. A fresh stationary/start-prior restart in2026is not the frozen continuation rule.

S3uses one next-session transition `filtered_cutoff @ transition`. The pilot's two-transition outcome moments are a different diagnostic horizon and must not be substituted. The conditional covariance needs causal state weights on the exact537S2risk dates,>=126matched finite rows, per-state probability mass and effective support>=50, and126-row pooling toward the global covariance. No current parameters, probabilities or conditional support were inferred from archived2023states.
''')
    report('THIRTY_STOCK_OBSERVATION_ADMISSION.md',f'''# Current30-stock observation basis: BLOCKED

At30October2026, **15qualified stock returns are available**, versus30required; at least15additional current names are missing from the original36-name basis. All21original-universe names outside S2need scoped coverage extension, with enough qualified names to form the actual original-population feature at each relevant date. Their exact names, scopes and blockers are in `stock_scope_inventory.json`/`STOCK_SCOPE_INVENTORY.csv`.

Existing evidence was reused first. The prior B48matrix distinguishes **36source-admitted scopes** from the33names meeting its old Rank-feature eligibility. Earlier shorthand “33names” referred to that Rank result; it does not require discarding the other supported source scopes. This audit reuses the exact original36-name data and masks only within **16January–23October2026**, while the15S2histories retain their separately qualified2May2024–30October2026scope. It does not extend any old review merely because a present master/key matches.

Across the621-date suffix, **{admission['dates_at_least30']}dates** meet30valid returns and **{admission['complete_feature_dates']}dates** have all3feature components. The latest supported feature-input date is **23October2026**. The five subsequent regular sessions26–30October have only15names; their missing basis is independent of the completed-bar S2admission. `THIRTY_STOCK_DATE_COVERAGE.csv` gives exact daily counts; action masks can legitimately reduce counts within a supported source interval.

Of the **537S2covariance dates**, only **{risk['risk_dates_with_at_least30_currently_admitted_returns']}** presently have>=30supported stock returns; **{risk['risk_dates_lacking30']}lack that basis**. Even the163potential dates do not establish a causal HMMstate without the intervening same-model path. Current matched state weights qualified: **0/537**. Earliest required S2risk date is6May2024; fetching only new cutoff candles would not qualify that historical state sequence.

No new Upstox/provider/official-price requests were made; credentials were not read. Saved real Upstox and official S2history and broader B48evidence were consumed read-only. `acquisition_decision.json` records why speculative partial acquisition was stopped before any request: a bounded last-week fetch cannot solve the historical calendar, original-universe identity/actions/share basis and causal-continuation gates. This is not an authentication failure, unavailable-token claim, blanket provider-history impossibility or request for another coding pass.

The precise external evidence needed is a permitted, source-hashed original36-name historical return/feature continuation after29December2023 through30October2026, explicit full trading-session clock, scoped identities/share units/action coverage and version/stability/availability evidence. Real source gaps must be documented independently. Equivalent independently captured exact frozen features need the same basis/scaler/cutoff provenance; an unsupported feature vector is not a substitute. Existing source permissions do not imply automated bulk NSEcollection rights; the task grants no new source licence or unattended capture.
''')
    report('CAUSAL_FILTERING_VERDICT.md',f'''# BLOCKED — no current real-input causal filtering executed

Actual audit: `{p['audited_at']}`. Requested information cutoff30October2026; intended decision2November2026before09:15IST. At this audit the saved S2target remains within its recorded window; no HMMstate or S3target was backdated.

The frozen model/scaler can be loaded without fitting. The actual current30-stock observation basis, full same-model continuation clock/path and state weights on537S2risk dates do not qualify. `blocked_current_computation_receipt.json` records the fail-closed call: filter calls0, probabilitiesnull, covariance/weightsnull, optimizer calls0. Current filtered and next-session probabilities are **NOT_ESTIMABLE**, not zero vectors or the old initial prior.

The archived29December2023terminal candidate is recognized under the same parameters but not replayed as current. It requires a genuine source-qualified chronological path to the cutoff. Transition-only updates for known missing emissions are supported by the original filter; inventing unobserved transitions/clock entries or treating an unqualified two-year history as certified missing data is not. Synthetic tests demonstrate causal prefix invariance, missing/partial Gaussian inference, same-model terminal binding, probability normalization and deterministic replay, without producing a current real-input posterior.

No source request, new Ridgeinference, parameter/scaler fit, genuine recorder write, order or current HMMfilter occurred. The saved S2calculation stays qualified independently. After the2Novemberdeadline the existing targets must be labeled dated snapshots; no later-current inference is implied by refreshing the API/UI.
''')
    report('CURRENT_HMM_COVARIANCE_VERDICT.md', '''# BLOCKED — current conditioned covariance not constructed

S2's admitted537x15raw-return matrix and conventional Ledoit-Wolf covariance remain unchanged. S3requires state weights `filtered_s` at each of those exact stock/date rows, plus the cutoff state's one-transition-ahead probabilities. Those matched causal weights are unqualified, so current HMMcovariance, state mass/effective support, eigenvalues and condition number remain null. No archived matrix or unrelated volatility multiplier is substituted.

Frozen construction in `research/rama_rank/risk.py::conditional`:>=126matched finite observations; for each state's weights require mass and effective support>=50; estimate the weighted state mean/covariance; pool using126prior rows toward the same global covariance. `core.py::mixture` combines within-state covariances plus between-state-mean dispersion using the next-session probability. Stock order, date alignment, finite values and PSDmust pass. Numerical validation cannot replace source admission.

The unchanged allocator also computes its regularization reference from the covariance supplied to it. Replacing C2with an admissible C3would therefore change that minimum-variance reference. Holding it artificially constant would amend the frozen constructor; this mission preserves the rule and discloses the confound. Any future qualified result must be labeled a covariance-plus-reference change, not covariance-only isolation. No present common-matrix risk improvement or HMMbenefit is established.
''')
    report('FIRST_CURRENT_S3_VERDICT.md',f'''# BLOCKED — no current S3portfolio computed

Thirty-stock observation admission: **NO**. Frozen-model current causal filtering: **NO**. Current filtered/next-session state probabilities: **null / NOT_ESTIMABLE**. Current HMMcovariance: **not constructed**. Current S3optimizer calls: **0**. No `CURRENT_S3_PORTFOLIO.csv` was generated.

Exact blockers:15current qualified stock returns versus30needed from the original36-name population; five latest sessions outside the broader source scope;374of537S2risk dates without the30-stockbasis; missing same-model continuation calendar and source-qualified observation path afterDecember2023. Archived probabilities and a newly assumed start/stationary distribution cannot solve these gates.

S2is preserved: actual computation31October2026at08:02:19UTC, cutoff30October2026, intended2Novemberdecision,15qualified assets,537common returns,90%equity/10%cash,10%stockcap. Its receipt SHA256 remains `{state['S2_receipt_sha256']}`. Its conventional daily estimated volatility remains0.708320%and expected daily active-price-return estimate0.022748bp. These are saved model estimates, not realized returns or a new solve.

New Upstoxobservations consumed: **0new**; saved real observations and official evidence reused. HMM/Ridgeretraining0, new Ridgeinference0, new S2solves0, S3solves0, unattended evaluation0, virtual orders0, brokerage orders0, genuine-ledger writes0. Ledger47events/unchanged head/0predictions/0outcomes; recorderOFF, candidate9inactive and approvals unchanged. Independent HMMrisk/return improvement remains NOT_ESTABLISHED.
''')
    weights='|Stock|Preserved current S2weight|Current S3weight|\n|---|---:|---|\n'
    for symbol,w in s2['weights'].items():weights+=f'|{symbol}|{100*w:.4f}%|NOT_ESTIMABLE|\n'
    weights+='|CASH|10.0000%|NOT_ESTIMABLE|\n'
    report('S2_VS_S3_CURRENT_COMPARISON.md',f'''# Current controlled comparison: NOT_ESTIMABLE

{weights}
S2means, exact asset/identity order, conventional C2and frozen constraints remain bound in its unchanged receipt. Current S3weights/C3do not exist, so L1distance, hypothetical one-way reallocation, concentration/exposure changes, expected-return changes and binding-constraint differences are **null**, not zero. No BUY/SELLpreview is produced.

|Common matrix|S2daily estimated volatility|S3daily estimated volatility|S3minusS2|
|---|---:|---|---|
|Conventional C2|0.708320%|NOT_ESTIMABLE|NOT_ESTIMABLE|
|HMMconditioned C3|NOT_ESTIMABLE|NOT_ESTIMABLE|NOT_ESTIMABLE|

Subtracting separately optimized own-model risk would mix definitions and is prohibited. When qualified, both portfolios must use the exact same15-stock means/order and90/10long-only10%cap constraints, then each vector is evaluated under **both** matrices. The covariance-derived regularization reference changes under the frozen method and remains an explicit confound.

The preserved33-date archived study found allocation changes with opposite estimated-risk directions under common conventional versus HMMmatrices,0strict historical-PITpairs and no independently established HMMbenefit. Those results are not current estimates and are not rerun or promoted here. Current S2remaining qualified does not make current S3eligible.
''')
    report('NEXT_RAMA_X_REQUIREMENTS.md', '''# Readiness after HMMaudit

Current S3needs source evidence, not another model fit: source-qualified original36-name observations/features and full calendar after29December2023 through the intended cutoff, compatible identities/actions/share units, frozen scaler/order and same-model causal state continuation. At least15additional names are needed at the current cutoff, but acquiring those five latest sessions alone does not supply the required537historical state weights. No synthetic missing-data bridge or convenient30-name selection is allowed. Once independently qualified, perform the conditional filtering, state support/covariance checks and one existing S3solve; a later decision requires its own actual current cutoff/window.

RAMA-Xremains an independent preserved research program. The existing scientific/source-permission review retains its source-access feasibility and design/precision questions; no new collection permission, protocol approval or alpha evidence is supplied by S2or this HMMaudit. Resolve the authorized delivery/source route, publication/correction/identity/volume-unit gates and scoped scientific design before any new forward capture. No RAMA-Ximplementation, broad audit, fit or experiment occurred here.

Supervised virtual paper trading remains separately unapproved. The saved S2target is available for research display, but a valid account/quote valuation, revision/idempotency protections, explicit supervised execution authority and unchanged20%target-distance/HHIguard are still required. Existing90%all-cash deployment and25.33%Rank-to-S2target distances do not satisfy20%; no guard was relaxed or staged-trading policy invented. S3has no target to preview. Virtual and brokerage orders remain0; recorderOFF and genuine approvals unchanged.
''')
    report('FACULTY_EXPLANATION.md', '''# Qualified S2and honest current HMMblock

The project has a genuine current frozen Ridge shadow ranking and an admitted current S2Markowitz target for30Octoberinputs/2Novemberintended decision. S2uses15stocks and537common daily risk observations. It remains unchanged and visible in the actual QuantLab Live Strategies panel.

The frozen HMMuses a **different observation population**: market return,20-session market volatility and dispersion across the original36names, with>=30valid returns. Fifteen valid investment histories do not define that market state. We reused the broader older evidence rather than discarding it, but its scope ends23October; the final five sessions and much of the earlier causal path remain unqualified. Therefore current probabilities, conditioned covariance and S3weights are honestly unavailable.

The HMMparameters exist and load without retraining. The blocker is compatible source evidence and causal continuity, not a need to invent a different HMMor borrow a2023state. The filter's legitimate missing-emission mechanism cannot convert unverified market history into a qualified observed gap. No present S3result was fabricated to complete the comparison.

The archived33-date S2/S3study may demonstrate allocation mechanics on its original2021–2023dates. It is not a current market decision, has0strict historical-PITpairs and did not establish independent HMMrisk/return advantage. Evaluating portfolios under different own-model covariance matrices would be misleading; future current comparisons must evaluate both vectors under each common matrix and disclose the changing regularization reference.

The Live Strategies view now shows the admitted S2weights, HMMsource cutoff/basis blockers, null S3/paired-risk values and unchanged execution controls. It reuses the existing React/FastAPIworkspace with a small read-only add-on, without rebuilding its dashboard bundle. Refresh reads sealed evidence only. No fit, collection, automatic order or genuine recording is triggered by viewing it.
''')
    report('VALIDATION_AND_PRESERVATION.md',f'''# Validation and preservation: PASS

**131focused Python tests passed,0final failures:**59new HMM/APItests plus72retained S2source/solver-receipt/reconciliation regressions. **20actual Firefox checks passed,0failed**. New JavaScript syntax check passed; no dashboard, frontend production or C++rebuild was needed or run. Tests are in `tests_decisive.xml`, `regressions.xml` and `browser/browser_receipt.json`, with logs/screenshots retained.

Coverage includes29/30stock thresholds; original-universe order, chronology, finite/future observations; frozen parameter/scaler/transition/PSDvalidation; causal prefix invariance and deterministic replay; partial Gaussian and genuine missing-emission propagation without reset; same-model terminal binding; state mass/effective support/alignment; conditional covariance PSD; paired risk under both common matrices; and synthetic constrained S3feasibility using the same mean vector. Real blocked inputs patch filtering, conditional covariance and optimizer to raise and return before any call. All positive inference/portfolio fixtures are explicitly synthetic; they are not current S3probabilities or weights.

Actual-app APItests prohibit credential loading, provider streaming, current filtering and order submission. Every new mutation route returns403; hash drift fails closed503without probabilities or weights; repeated GETs preserve account/activity and saved S2. Browser checks cover existing Reactshell/navigation, latest supported feature cutoff,15current names/30minimum, all15S2weights with null S3, both common-risk panels, disabled execution, read-only refresh,390/1500px layout, no JavaScript errors and no mutating requests. Validation used disabled provider settings and isolated scratch accounts; its owned browser/server were stopped.

An initial new test run passed53and failed5DELETEtest invocations because the client convenience method rejects a `json`argument. The harness now uses the generic request method; product behavior was unchanged. That run is retained in `tests.xml/log`. A subsequent58pass run is retained; the decisive59pass run adds an independent future-observation guard/test. Repeated attempts are not pooled. Existing Starlette/httpx warning remains. No whole-repository/legacy-test pass is claimed.

All **{state['protected_files']:,} task-entry protected files** and **{state['runtime_files']} original runtime files** match. Full S2/predecessor seal chain verified at entry; existing S2weights, means, covariance, timestamps, immutable receipts, frozen models, AX1/AX2panels/specifications, historical reports/seals and old frontend bundles remain unchanged. Ten additive source files and exact hashes are in `CHANGED_FILES.json`; new outputs remain in this isolated namespace.

Genuine ledger:47events, head `{state['ledger']['head']}`,0predictions/0outcomes; recorderOFF/paused, candidate9inactive, approvals unchanged. Ridge SHA256 `{state['frozen_Ridge_sha256']}` and candidate protocol `{state['candidate_protocol_hash']}` match. `.env` inode,size,mode and modification timestamp match; credentials were not read, changed or exposed. New provider requests0, current HMMfilter calls0, current S3solves0, new S2solves0, new Ridgeinference0, Ridge/HMMfits0, virtual orders0, brokerage orders0, genuine writes0. No scheduler, unattended collector or automatic evaluation was enabled.

`preservation_receipt.json` and `completion_receipt.json` bind the state and new source/report/browser evidence. Scratch account/test databases are excluded from the final mission seal; protected existing runtime bytes remain covered. This mission adds a new composition/endpoint/add-on; the earlier sealed APIviews remain historical, and no existing application route/asset was overwritten.
''')
    report('VIEW_LIVE_STRATEGIES.md', '''# Open the current HMMqualification view

From the project root:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.live_hmm_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open `http://127.0.0.1:8000/live-strategies`. This composes the existing Upstox-capable FastAPI/Reactapplication, reuses its original built dashboard assets and adds the read-only HMMmodule. No dashboard rebuild or old-file modification is required. The older saved blocked-Markowitz panel is hidden only in this new composition, while the new panel displays the later genuinely qualified S2receipt and current S3blockers. Existing navigation/APIs remain available.

GET `/api/v2/live-hmm` verifies sealed source/model/S2evidence and serves qualification facts; it does not infer, fit, collect or trade. Refresh only rereads those facts. After2November09:15IST the recorded session is explicitly a dated snapshot. No execution control was enabled.

Credential-free validation used `research.rama_live_hmm_qualification.v1.serve_validation:create_app` with disabled provider settings and isolated scratch accounts. All servers started by this mission are stopped; no unattended service was installed. Original QuantLab account workflows remain separate from shadow qualification.
''')
    report('FINAL_STATUS.md', '''# SHADOW_ONLY — S2preserved; current HMM/S3BLOCKED

-30-stock observations qualified:**NO**. Current cutoff has15qualified names; original basis36/minimum30. Older source scopes through23October are reused;621-date suffix has188dates meeting30and169complete feature dates.
-537S2risk dates:163have>=30supported returns;374lack the basis. Qualified matched causal state weights0. Full same-model calendar/observation continuation afterDecember2023is unavailable.
-Frozen HMMcausal filtering executed on current data:**NO**. Current filtered/forecast probabilities:null. No archived state, stationary restart or synthetic gap was used as current.
-Current HMMcovariance/S3computed:**NO**. Current S3weights/cash/means/risk and paired allocation/risk differences remain null. No CURRENT_S3_PORTFOLIO.csv.
-S2preserved:**YES**.15stocks/537common rows,90%equity/10%cash,10%stockcap; original31October08:02:19UTCsolve unchanged. Saved conventional daily estimated volatility0.708320%; no new S2solve.
-New Upstoxobservations/requests:**0**. Saved real provider/official evidence reused; credentials not read. No speculative partial acquisition or provider-access-failure claim.
-Integration: actual QuantLab Live Strategies/APIshows current S2and HMMblockers, latest supported feature-input cutoff23October, null probabilities/S3comparisons and disabled execution. Existing dashboard reused without rebuilding.
-Validation:**131Python tests +20browser checks passed**,0final failures; JSsyntax passed. **7,197protected files** and130runtime files preserved; ledger47events/unchanged head/0genuine predictions/outcomes, recorderOFF, candidate9inactive and approvals unchanged.
-Orders/genuine recording:**0virtual,0brokerage,0genuine writes**. No retraining, scheduler or unattended evaluation.

Exact next evidence is the original36-name source-qualified continuation/calendar through the current cutoff with compatible identities/actions/share units, then causal state weights on the537S2risk dates. Current-only candles cannot solve it. RAMA-Xscience/source permissions remain independent and unpromoted. Supervised virtual execution still needs separate account/quote/authorization prerequisites and unchanged20%distance/HHIguards. Independent HMMbenefit remains NOT_ESTABLISHED. See VIEW_LIVE_STRATEGIES.md for the additive app entry point.
''')
    preserve()
    paths=[ROOT/s for s in SOURCES]
    for path in OUT.rglob('*'):
        rel=path.relative_to(OUT)
        if not path.is_file()or any(part in {'scratch','validation_account','__pycache__'}for part in rel.parts):continue
        if path.name in {'completion_receipt.json','finalization.log'}:continue
        paths.append(path)
    save('completion_receipt.json',dict(schema='CURRENT_HMM_QUALIFICATION_COMPLETION_V1',sealed_at=now(),
        HMM_current_observations_qualified=False,current_filter_calls=0,S3_computed=False,S2_preserved=True,
        orders=0,model_fits=0,sha256={str(path.relative_to(ROOT)):digest(path)for path in sorted(set(paths))}))
    verify()


if __name__=='__main__':verify()if'--verify'in sys.argv else main()
