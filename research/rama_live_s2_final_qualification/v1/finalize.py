"""Seal the first admitted current S2 shadow calculation; never solve again."""
import csv
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo
from .core import ROOT,OUT,PRIOR,HISTORY,RANK,read,save,now,digest
from .preserve import verify as preserve

SOURCES=['research/rama_live_s2_final_qualification/v1/'+n+'.py'for n in
         ['core','audit','test_final','preserve','calculate','test_saved_result','finalize']]


def report(name,text):
    with(OUT/name).open('x')as stream:stream.write(text.strip()+'\n')


def xml(name):
    row=ET.parse(OUT/name).getroot().find('testsuite')
    return {k:int(row.get(k,'0'))for k in ['tests','failures','errors','skipped']}


def verify():
    state=preserve();seal=read(OUT/'completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items()if not(ROOT/p).is_file()or digest(ROOT/p)!=h]
    if bad:raise ValueError('FINAL_S2_SEAL_CHANGED:'+repr(bad))
    local=read(OUT/'S2_CALCULATION_RECEIPT.json')
    if any(digest(ROOT/p)!=h for p,h in local['sha256'].items()):raise ValueError('SHADOW_CALCULATION_RECEIPT_CHANGED')
    print(json.dumps(dict(status='PASS',S2_computed=True,current_optimizer_calls=1,current_estimator_calls=1,
        protected_files=state['protected_files'],sealed_files=len(seal['sha256']),ledger_events=state['ledger']['events'],
        ledger_head=state['ledger']['head'],orders=0,completion_sha256=digest(OUT/'completion_receipt.json')),sort_keys=True))


def main():
    state=preserve();ad=read(OUT/'final_admission.json');source=read(OUT/'hdfcbank_source_admission.json')
    cal=read(OUT/'frozen_calibration_admission.json');s2=read(OUT/'CURRENT_S2_CALCULATION.json')
    baseline=read(RANK/'top10_shadow_target.json')['weights'];rank=read(RANK/'current_ridge_result.json')
    assert ad['covariance']['status']=='QUALIFIED'and cal['status']=='QUALIFIED_FROZEN_MAP_APPLICATION'
    assert source['qualified_returns']==607 and ad['common_return_dates']==537 and ad['newly_admitted_common_dates']==369
    assert s2['estimator_calls']==s2['optimizer_calls']==1 and s2['orders']==0
    tests=[xml(n)for n in ['tests.xml','regressions.xml','saved_tests.xml']]
    assert [r['tests']for r in tests]==[34,57,5]
    assert all(not(r['failures']or r['errors']or r['skipped'])for r in tests)
    for p,h in read(OUT/'input_manifest.json')['sha256'].items():
        if digest(ROOT/p)!=h:raise ValueError('FINAL_BOUND_INPUT_CHANGED')
    stamp=s2['actual_computation_start'];ist=datetime.fromisoformat(stamp).astimezone(ZoneInfo('Asia/Kolkata')).isoformat()
    save('preservation_receipt.json',state)
    save('validation_receipt.json',dict(new_contract_tests=tests[0],retained_covariance_tests=tests[1],
        post_calculation_replay_tests=tests[2],total_passed=96,total_failed=0,
        current_covariance_estimator_calls=1,current_S2_allocator_calls=1,
        current_allocator_includes_frozen_minimum_variance_reference=True,
        current_Ridge_or_HMM_fits=0,new_Ridge_inference_calls=0,orders=0,
        current_solver_rerun=False,metric_replay_without_estimation=True,
        frontend_rebuilt=False,whole_repository_pass_claimed=False,credentials_read=False,
        original_scope_validation_failure_retained=True))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],
        added_source_sha256={p:digest(ROOT/p)for p in SOURCES},output_namespace=str(OUT.relative_to(ROOT))))
    save('bounded_source_receipt.json',dict(recorded_at=now(),normal_browser=True,
        primary_url='https://www.nseindia.com/report-detail/eq_security',selected_symbol='HDFCBANK',series='EQ',
        start='2024-05-02',end='2026-10-30',new_official_exports=2,export_rows_each=621,
        repeated_export_gap_seconds=source['repeat_gap_seconds'],original_source_publication_times=None,
        first_complete_observation=source['actual_observations'][0],second_complete_observation=source['actual_observations'][-1],
        CSV_sha256=digest(OUT/'official_browser_final/downloads/02-05-2024-TO-30-10-2026-HDFCBANK-EQ-N.csv'),
        source_price_conversion=False,wide_market_scraping=False,new_Upstox_requests=0,
        credentials_read=False,automated_bulk_data_rights_inferred=False,normal_browser_closed=True,
        documentation_checks=[dict(url='https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/',
            observed_date='2026-10-31',finding='No complete cash-history adjustment/rounding contract found in reviewed page'),
          dict(url='https://upstox.com/help-center/can-i-access-historical-data-from-the-upstox-web-platform-and-mobile-app-229955/',
            observed_date='2026-10-31',finding='Chart history availability, not provider adjustment provenance'),
          dict(url='https://upstox.com/help-center/why-does-my-traded-price-not-reflect-among-the-high-and-low-values-on-the-chart-249886/',
            observed_date='2026-10-31',finding='Discusses chart sampling/TbT; cannot certify V3 daily cash-close adjustment')]))
    table='|Stock|Qualified daily returns|\n|---|---:|\n'
    for symbol,count in ad['covariance']['per_stock_valid_returns'].items():table+=f'|{symbol}|{count}|\n'
    weights='|Stock|Current S2 shadow weight|Rank shadow comparator|\n|---|---:|---:|\n'
    for symbol,w in s2['weights'].items():weights+=f'|{symbol}|{100*w:.4f}%|{100*baseline[symbol]:.2f}%|\n'
    weights+=f"|CASH|{100*s2['cash']:.4f}%|10.00%|\n"
    population='|Current stock|Original2022 calibration pairs|\n|---|---:|\n'
    for symbol,count in cal['population_counts'].items():population+=f'|{symbol}|{count}|\n'
    report('HDFCBANK_FULL_PERIOD_BASIS_AUDIT.md',f'''# QUALIFIED through independent official raw history

HDFCBANK now has **621 qualified raw closes and607 qualified daily returns** over2May2024–30October2026. This resolves the consumed-history gate **without converting any Upstox price or volume**. The exact provider adjustment/rounding formula remains unqualified and is not used. Both original records and all prior conflict evidence remain unchanged.

The alternative direct route succeeded through the normal [NSE security-wise price/volume archive](https://www.nseindia.com/report-detail/eq_security). One exact HDFCBANK/EQ custom window was selected using visible controls; two exports yielded identical104,251-byte CSVs, SHA256 `5dbb9473c0846061141032bdbfee4630e0ace0543d15f6042cc00dbb649cd906`, separated by{source['repeat_gap_seconds']:.6f}seconds between complete observations. Each CSV contains exactly621unique expected sessions; no missing, duplicate, wrong-series or future row. The visible table's70rows are a page/display limit, not an assumed history limit: full CSV coverage was checked against the retained official calendar. Controls, normal symbol suggestion selection, full-range heading, screenshots and actual observation times are under `official_browser_final/`. No API parameters, headers, cookies, proxy or browser identity were forged, and no credentials or broad price-history download was used. The bounded private educational source interaction follows the explicit user mission; public availability is not treated as general automation/redistribution authority.

The official2May2024 raw OHLCV tuple matches the separately recovered dated CM bhavcopy exactly: close1532.25 and traded quantity16,737,503. Provider close766.10 and quantity33,475,006 are preserved as different units. All **329 pre-bonus rows differ** in at least one OHLCV field; all **292 post-bonus OHLCV rows agree exactly**, including every one of the195already admitted current-window closes. `official_provider_reconciliation.json` keeps both complete tuples/date. `Close Price` is the selected official final close; `Last Price` is a separate column (2May1532.90), so LAST/CLOSE confusion does not explain the original conflict.

Primary issuer/NSE evidence already saved verifies the1:1bonus: ex/effective26August2025, record27August and allotment28August. Allotment doubled the Re1share count without a documented in-window ISIN change. The complete observed action range plus retained2026extension identifies five effective dates: **10May2024,27June2025,25July2025,26August2025 and19June2026**. Four dividends and the bonus are treated under the frozen action/following-return exclusion. Older historical ISINs in the2017–2023 training source and an obsolete local-vendor action ISIN are not spliced into this2024–2026 identity interval.

Identity is bound jointly to official EQ/ISIN/security points on2May2024 and the authenticated2026points/current extension, unchanged security id1333, `INE040A01034`, face-value encoding and board lot, dated symbol/name-change evidence, issuer bonus disclosure and complete observed action coverage. The security-wise history CSV does **not** itself contain ISIN: the assigned scoped identity and its independent evidence are explicit in the date-level table. A present-day master alone was not used as historical proof. The documented bonus is now a supported structural boundary rather than an unresolved change requiring a guessed conversion.

All consumed HDFCBANK closes and quantities use this **single direct official raw source** across the entire window. Pre/post-bonus share levels are not concatenated into an accepted return: the ex-date return and following return are excluded, and every admitted adjacent-price pair remains within one share-unit segment. The raw bonus discontinuity is the only large noninitial return trigger and is documented/masked. Official `Prev Close` agrees with the prior raw close throughout; invalid OHLC/quantity/identity and flat-run flags are0. Initial2returns and retained16/19January boundary exclusions remain unchanged. Thus621slots minus14exclusions=607returns. No dividend reinvestment or adjusted-total-return series is introduced.

`HDFCBANK_DATE_LEVEL_ADMISSION.csv` contains all621dates, original official OHLC/previous close/quantity, provider comparison values, raw share segment, event flags, accepted return or exact exclusion, source hashes, actual availability and cutoff. Original publication/correction times remain unknown; today's retrieval is not represented as original historical publication. This is qualified forward computational research input at the actual decision time, not historical executable-price/PIT certification.
''')
    report('INDEPENDENT_HISTORY_ALTERNATIVES.md', '''# Direct official route selected; undocumented conversion abandoned

|Candidate|Evidence finding|Final use|
|---|---|---|
|Saved Upstox621-close HDFCBANK history|Stable observations;329earlier OHLCV differences consistent with bonus adjustment, but exact rounding/volume contract unqualified|Preserved comparison/provenance; earlier adjusted values are not consumed as raw|
|Direct NSE HDFCBANK/EQ export|Two identical621-session exports; independent raw anchor and all292post-bonus OHLCV matches; scoped identity/actions supported|Selected for the full HDFCBANK covariance history|
|Existing normalized local vendor|2May close766.125, quantity33,475,006; separate adjusted close733.591...; a column labeled raw/Close is not evidence of exchange-unadjusted prices|Not used as replacement or to fit a conversion|
|Existing local corporate-action parquet|In-window HDFCBANK records carry obsolete ISIN `INE040A01018`, whereas current scoped identity is `INE040A01034`|Contradiction retained; not a historical identity or action certificate|
|Archived exchange-derived2017–2023 panel|Stops29December2023, outside the required621-session current suffix|No old/new gap concatenation|
|Post-bonus-only segment|292observed closes, at most291returns before exclusions|Cannot independently satisfy600; no need to pretend it does|

The successful alternative is an independently sourced **raw** history; it does not declare incompatible provider values equivalent. Original files, hashes and rejected evidence remain preserved. No sixteenth stock or14-stock substitute was introduced. The request used one security and one necessary custom span, two normal repeat exports within a maximum-three-export bound, with no provider refetch or daily-market scraping. Source receipts and exact alternative file hashes are in `independent_history_alternatives.json`, `bounded_source_receipt.json` and `input_manifest.json`.

The [provider API documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) and limited official help pages reviewed did not provide the missing full-period cash-candle conversion contract. Chart-depth or chart-sampling guidance is not that contract. No outside provider confirmation or further speculative factor fitting is necessary for this S2 calculation because the admitted direct route bypasses conversion. Any later use of the earlier adjusted provider values would still need independently documented methodology and tolerances.
''')
    report('FROZEN_CALIBRATION_FINAL_VERDICT.md',f'''# QUALIFIED — frozen map application, no accuracy or alpha claim

The stored Ridge-to-return map now qualifies for this **15-stock forward SHADOW_ONLY computation**. This conclusion distinguishes artifact/application compatibility from the empirical assumption that its expected-return relationship transports to2026. It does not certify current forecast accuracy, profitability, or an unchanged market distribution.

Exact Ridge SHA256 `{cal['model_file_sha256']}`; canonical model hash `{cal['model_hash']}`; calibration SHA256 `{cal['calibration_file_sha256']}`. Model coefficient/intercept, training-only median imputation, scale means/scales and15-feature order match the frozen manifest and unchanged implementation exactly. Saved current scores are reused from31October06:20UTC, with no new Ridge inference. Current HDFCBANK Rank-window closes are unchanged because all195accepted OHLCV observations match the new raw source; no feature or model input order was changed.

The selected Ridge2023calibration has horizon20, slope20 **0.0005129248351150667**, shrinkage0.1 and residual SD20 **0.0678742266585428**. Original training labels end13November2020, validation labels3November2021 and calibration labels30December2022. Independent read-only inspection of the immutable panel confirms4,400pairs/162dates, last calibration decision5December2022 and last label30December2022. No2023outer or current future label was used for fitting, selecting or changing the coefficient. The panel was inspected for provenance/membership only; no slope was recomputed or refit.

All15current stocks appeared in that calibration. Its36unique names occurred in daily cross-sections of **15–35stocks**, already covering the current population size. Original pair counts:

{population}
This resolves the earlier missing population evidence: the fixed15cohort is not an unseen-stock population, and the unchanged risk constructor intentionally reranks scores on its independently eligible subset. There is no documented mandatory36-stock or fixed2022-membership requirement. Population overlap does not prove absence of drift; it establishes application consistency with the frozen minimum15/risk-subset rule.

The current consumed histories now share the original screened **raw-close price-return** convention, with identity/action boundaries excluded and no dividend reinvestment. HDFCBANK's raw direct source removes the earlier unit ambiguity. Therefore the full required risk pool can be formed without substituting names or adjusting the mean map to force feasibility.

Exact transform: `mu = clip((rank(score,pct=True)-0.5) * slope_20 / 20, -0.002,0.002)`, in exact risk-asset order. Positive frozen slope retains percentile direction. Target is20-session stock price return minus same-date cross-sectional mean; output is **daily decimal active price return**, not rupees, annual return, absolute wealth growth or an assured realized return. Division by20 is the preserved first-order approximation. With fixed90%equity a common active-return offset does not change allocation ordering; expected-return numbers remain labeled active.

Confirmed: hashes, ordering/preprocessing, historical endpoints, horizon/frequency/scale/direction, all15identities/population support and same current price/target basis. Assumptions retained: rank-to-return stability, fixed-survivor universe and daily approximation/shrinkage. Unknown: original historical publication vintages and current economic efficacy. A frozen map does not expire solely because its outer-fold label says2023; requiring unavailable future current labels would prevent legitimate deployment. No new approval form, refit or efficacy gate was invented. Full machine-readable evidence is `frozen_calibration_admission.json`; final expected means are in the sealed calculation/portfolio outputs.
''')
    report('FINAL_COVARIANCE_ADMISSION.md',f'''# QUALIFIED —15assets,537complete daily return rows

The final matrix was independently recomputed from `FINAL_QUALIFIED_RETURNS.csv`, not borrowed from diagnostic counts. HDFCBANK contributes607qualified returns, **416newly admitted** beyond its previous191. All14other accepted series and every previously admitted HDFCBANK return remain unchanged.

{table}
The frozen rules are **>=600valid returns per asset within756past slots**, **>=15eligible assets**, then **>=126finite synchronized rows** after complete-case deletion. Current supported suffix is621session slots; earlier unobserved slots are not treated as known or filled. All15meet600;537joint rows remain, versus168previously, so **369new common dates** qualify. The bound is not600common dates. No pairwise deletion, forward fill, unqualified gap splice or asset substitution was used.

The common84date exclusions remain the previously explained80action/following,2initial and2retained-boundary exclusions. HDFCBANK's earlier numeric diagnostic count also happened to be607, but final return values come from actual raw official prices, and their source/basis admission is now independent. Matching counts were not used as proof of equal returns. Every admitted row precedes/corresponds to30October cutoff; all actual source observations and reviews precede the current solve.

The unchanged Ledoit-Wolf estimator was invoked **once** on the537x15finite admitted matrix. Estimated shrinkage `{s2['covariance_diagnostics']['shrinkage']}`; minimum eigenvalue `{s2['numerics']['minimum_eigenvalue']}`; condition number **{s2['numerics']['condition_number']:.6f}**; symmetry error `{s2['numerics']['symmetry_max_error']}`. Matrix is finite, symmetric and positive definite. Existing diagonal floor `max(trace(C)/n*1e-8,1e-12)` required0additional ridge; allocator safeguard likewise required0. No arbitrary new conditioning threshold was introduced.

Covariance units remain daily decimal return squared, mean inputs daily decimal active price return, horizon1, and exact saved15-asset order. This covariance estimation is the explicitly authorized risk-statistic fit, **not Ridge/HMM retraining**. Actual matrix, diagnostics, weights and input hashes are sealed in `CURRENT_S2_CALCULATION.json` and `S2_CALCULATION_RECEIPT.json`. Reproducibility checks replay stored vector/matrix arithmetic; neither estimator nor current optimizer was rerun.
''')
    cmp=s2['comparison']
    report('CURRENT_S2_FINAL_VERDICT.md',f'''# QUALIFIED — first current S2 shadow portfolio computed once

Actual computation: **{stamp} UTC / {ist} Asia/Kolkata**; finished `{s2['actual_computation_finished']}`. Completed data cutoff **30October2026**; intended regular decision **2November2026 before09:15Asia/Kolkata**. Sources were available by `{ad['source_available_at']}` and all reviews completed before the solve. The saved original Rank inference timestamp remains31October06:20:01UTC. This computation was not backdated; it qualified within the intended decision window.

HDFCBANK direct raw history and frozen calibration application both pass. Covariance uses15qualified stocks/537complete rows. The existing constrained S2 allocator was called once, including its preserved internal minimum-variance reference construction. No extra target trial, retuning, new Ridge prediction or model retraining occurred.

{weights}
Displayed weights are rounded only for reading; full precision, including numerical near-zero holdings, remains in `CURRENT_S2_PORTFOLIO.csv`. Long-only,90%equity,10%cash and10%per-stock bounds pass with constraint violation `{s2['solver']['constraint_violation']}`. Frozen gamma10,L2penalty0.02,target-distance penalty0.0001 and primary0.9distance from an independent all-cash research reference remain unchanged. The covariance-derived reference is retained. Stocks with lower/negative calibrated means can receive weight because the objective also penalizes covariance risk and distance from that reference; this is not a pure score-ranked target.

Under the **same current matrix and mean vector**, S2daily estimated volatility is **{100*s2['risk_daily']:.6f}%** versus Rank **{100*cmp['common_covariance_risk_Rank']:.6f}%**. Daily expected active price-return estimate: S2 **{10000*s2['expected_daily_active_return']:.6f}bp** versus Rank **{10000*cmp['same_mu_active_return_Rank']:.6f}bp**. Stock HHI: `{cmp['stock_hhi_S2']}` versus `{cmp['stock_hhi_Rank']}`. These are model estimates; the S2mean estimate is lower and concentration slightly higher, so no blanket superiority is inferred. Hypothetical target-to-target one-way reallocation is **{100*cmp['half_L1_including_cash']:.6f}%**; it is not a holdings rebalance, fee or execution claim.

**No orders generated or executed.** Operational20%target-distance and HHI<=0.09guards remain unchanged: both the90%all-cash deployment and25.33%Rank-to-S2distance exceed20%. This research target does not bypass that operational guard or supply account/quote prerequisites. Outputs are SHADOW_ONLY and uncommitted to the genuine prospective ledger. Genuine recorderOFF, candidate9inactive, approvals unchanged,47ledger events with0genuine predictions/outcomes. No current alpha, realized Sharpe/CAGR, realized risk reduction, fill or profit is claimed.

Original archived and earlier blocked reports remain sealed historical artifacts; this new verdict supersedes their current S2readiness only for the recorded cutoff/session. After2November09:15IST, this remains a dated shadow calculation and must not be rebranded as a later-current signal. S3was not computed and independent HMM benefit remains unestablished.
''')
    report('FACULTY_READY_EXPLANATION.md',f'''# What can be shown at the BTP review

**A genuine current Rank shadow ranking and a qualified current S2shadow portfolio now exist.** The new result is a computational research target, not a paper fill or genuine prospective-ledger prediction.

|Evidence|Input/decision scope|What it demonstrates|What it does not demonstrate|
|---|---|---|---|
|Current frozen Ridge Top-10|30October2026cutoff;2Novemberintended session; original31Octoberinference|Real admitted daily features produced a ranking and9%each/10%cash shadow target|Trading authority or future realized profitability|
|New current S2|Same saved ranking; qualified raw histories; actual computation `{stamp}`|Frozen calibrated means plus537-date common covariance yield a feasible90/10constrained target|Realized return, independently verified risk reduction or a trade|
|Archived S2/S3 allocations|33computational pairs,1January2021–1November2023|Historical allocation and covariance/HMM mechanics; same-date archived comparisons|Current2026decisions; strict historical-PIT eligibility; independent HMM benefit|
|Current S3/HMM|Not computed|Remaining evidence requirements are explicit|An admissible current regime allocation|

The earlier block was a real unit-evidence problem. A1:1bonus and doubled provider volume did not justify reversing rounded prices. We resolved it by obtaining the official raw history directly, retaining the conflicting provider records. That qualified HDFCBANK607returns and369additional common cohort dates. Calibration provenance/membership then confirmed the existing map could be applied without refitting. All15current names were present in its original sample and its minimum historical cross-section already included15stocks. This supports computational applicability; drift and expected-return accuracy remain assumptions/unknowns.

The current allocation differs from Rank because constrained Markowitz balances expected active return, common covariance risk and its frozen reference penalty. Current estimated daily volatility is0.7083%versus0.8032%for Rank under that model, while its expected active-return estimate is lower. This is useful for explaining trade-offs, not claiming established alpha or actual future risk reduction. Full current weights are in `CURRENT_S2_PORTFOLIO.csv`.

For archived demonstrations use the original `outputs/btp_hmm_markowitz_contribution/v1/ALLOCATION_DIFFERENCES.csv` and `PER_DATE_COMPARISON.csv`, preserving dates and limitations. Those33archived pairs have0strict historical-PIT-qualified pairs and no independent HMM advantage established. Changing an old date label or replaying its weights as current would create a false signal; this mission did neither. There is no need for the blocked-S2fallback because current S2now qualifies, but the historical/current distinction remains essential.

Current S3still needs the compatible>=30-stock regime observation basis, frozen scaler/parameters, same-model causal filtering continuity and state-support checks. RAMA-Xscience, source permissions and volume-unit/publication gates remain a separate preserved program. Supervised virtual execution separately needs qualified valuation/quotes, account/revision/idempotency prerequisites and authorization; the unchanged20%distance guard presently blocks deployment. No missing S2input is being concealed as an execution-permission question.
''')
    report('VALIDATION_AND_PRESERVATION.md',f'''#96focused tests passed; protected state preserved

Final focused validation: **34new source/calibration/guard tests +57retained covariance-extension tests +5post-calculation saved-result tests =96passed,0failed**. JUnit/log receipts are `tests.xml`, `regressions.xml`, `saved_tests.xml` and corresponding logs. Positive feasibility/reproducibility fixtures use synthetic data with a mocked covariance; no current solve is repeated by a test. Actual S2was computed once only after the first91tests passed.

Adversarial coverage includes complete/duplicate/missing/future official rows, wrong symbol/series, invalid OHLC/quantities, independent repeat/anchor agreement, retained329pre-bonus discrepancies, multiple effective transitions and no cross-unit accepted return, obsolete historical ISIN rejection, source-basis/model/order/population incompatibility,599-versus600HDFCBANKthreshold,14-versus15assets and126common-date eligibility, source/decision time restrictions, blocked absence of weights and orders, finite PSDconditioning and synthetic long-only/cap/cash feasibility. Post-run tests replay exact frozen means, common-matrix metrics, saved weights, source hashes and actual timing, then confirm reinvocation returns the stored receipt without another estimator/optimizer call.

The initial source-scope audit rejected a normal trailing URL fragment (`#`). Its log is preserved as `audit_initial_scope_failure.log`. The corrected parser validates HTTPSorigin/path/query while allowing a fragment, with all observed control/date/symbol/series and content requirements retained. No source access workaround or evidence alteration occurred. No whole-repository, UI/frontend or C++build pass is claimed; the requested UI was not rebuilt. Existing known unrelated test issues were not audited or repaired.

All **{state['protected_files']:,} protected task-entry files** and **{state['runtime_files']} protected runtime files** match their baseline. Full predecessor completion chain verified at entry; all sealed reports, raw sources, AX1/AX2research panels/specifications, frozen Ridge/HMM models, approvals and old application code remain unchanged. Seven additive research source files and exact hashes are in `CHANGED_FILES.json`. All new raw/direct/admitted/output evidence stays in this versioned namespace.

Genuine ledger remains **47events**, head `{state['ledger']['head']}`,0predictions/0outcomes; recorderOFF/paused, candidate9inactive and approvals unchanged. Frozen Ridge SHA256 `{state['frozen_Ridge_sha256']}` and candidate protocol `{state['candidate_protocol_hash']}` match. `.env` inode,size,mode and modification timestamp match; credentials were not read, modified or printed. No token refresh or provider-permission change occurred.

Actual new covariance estimation: **1Ledoit-Wolf risk-statistic fit**; actual current S2allocator calls: **1** (including its original internal minimum-variance reference solve). Ridge/HMMretraining0, new Ridge inference0, new Upstox requests0, virtual orders0, brokerage orders0, genuine-ledger writes0. All12,840saved Upstox backfill observations remain preserved/reused for the source comparison and accepted other-stock histories;2new official HDFCBANKexports supplied the independent raw route. Browser closed; no app server, unattended collector, scheduler, automatic rebalance or protocol activation was installed.

`S2_CALCULATION_RECEIPT.json` seals the actual shadow result immediately after its single solve; `completion_receipt.json` seals the additive final mission. Neither commits a genuine observation, changes the recorder or grants execution authority. Scratch test data/caches are excluded from the final mission seal; protected original runtime bytes remain covered by preservation checks.
''')
    report('FINAL_STATUS.md',f'''# QUALIFIED — first current S2 shadow portfolio computed

- HDFCBANK: **621official raw closes,607qualified returns**,416newly admitted. No provider conversion applied; its exact adjustment formula remains unqualified and unused.
- Final covariance: **15/15assets pass600**, **537joint admitted return dates**, **369new common dates**. Frozen756/600/15/126rules unchanged. Covariance finite/symmetric/positive definite; condition number15.436011.
- Frozen calibration: **QUALIFIED for forward computational application**. Same model/preprocessing/order/units/horizon, all15members represented in original15–35-stock calibration cross-sections and same current raw-price basis. No refit or current efficacy/alpha claim.
- S2computed:**YES, once**, at `{stamp}` / `{ist}`. Cutoff30October2026; intended2Novemberbefore09:15IST. No backdating or new Ridge prediction.90%equity/10%cash, long-only and10%stockcap pass.
- Model-estimated daily volatility **0.708320%**, versus Rank **0.803210%** under the same covariance. Model-estimated daily active return **0.022748bp**, versus Rank **0.046163bp**. These are estimates, not realized improvements.
- Sources:2bounded normal NSE HDFCBANKexports; saved Upstox data reused;0newUpstoxrequests/credentialsreads. No broad history refetch/UIrebuild.
- Orders:**0virtual,0brokerage**. Current target is SHADOW_ONLY and uncommitted. Operational20%distance/HHIguards unchanged;90%all-cash and25.33%Rank-to-S2distances do not pass20%. No execution/account/quote prerequisite was bypassed.
- Validation:**96tests passed,0failed**. **7,145protected files** and130runtime files preserved; ledger47events/unchanged head/0predictions/0outcomes, recorderOFF, candidate9inactive, approvals/credentials unchanged.

Exact weights: `CURRENT_S2_PORTFOLIO.csv`; immutable actual calculation: `CURRENT_S2_CALCULATION.json` and `S2_CALCULATION_RECEIPT.json`; full per-date admission: `HDFCBANK_DATE_LEVEL_ADMISSION.csv`. The faculty explanation distinguishes this current shadow target from the preserved2021–2023archived S2/S3allocations. Current S3/HMMand RAMA-Xremain separate, unpromoted programs. After the recorded2Novemberdecision window this result remains a dated snapshot, not a later-current signal.
''')
    preserve()
    paths=[ROOT/p for p in SOURCES]
    for path in OUT.rglob('*'):
        rel=path.relative_to(OUT)
        if not path.is_file()or any(part in {'scratch','__pycache__'}for part in rel.parts):continue
        if path.name in {'completion_receipt.json','finalization.log'}:continue
        paths.append(path)
    save('completion_receipt.json',dict(schema='FIRST_CURRENT_S2_FINAL_COMPLETION_V1',sealed_at=now(),
        S2_computed=True,calibration_qualified=True,covariance_qualified=True,HDFCBANK_returns=607,
        common_returns=537,newly_admitted_common_dates=369,orders=0,new_Ridge_inference=0,
        sha256={str(path.relative_to(ROOT)):digest(path)for path in sorted(set(paths))}))
    verify()


if __name__=='__main__':verify()if'--verify'in sys.argv else main()
