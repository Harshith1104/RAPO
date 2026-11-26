"""Publish scoped reconciliation decisions and seal additive evidence products."""
import csv
import json
import sys
import xml.etree.ElementTree as ET
from .core import ROOT,OUT,HISTORY,RANK,read,save,now,digest
from .preserve import verify as preserve

SOURCES=['research/rama_live_s2_reconciliation/v1/'+name+'.py'for name in ['core','audit','test_reconciliation','preserve','finalize']]


def report(name,text):
    with(OUT/name).open('x')as stream:stream.write(text.strip()+'\n')


def xml(name):
    e=ET.parse(OUT/name).getroot().find('testsuite')
    return {k:int(e.get(k,'0'))for k in ['tests','errors','failures','skipped']}


def verify():
    state=preserve();seal=read(OUT/'completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items()if not(ROOT/p).is_file()or digest(ROOT/p)!=h]
    if bad:raise ValueError('S2_RECONCILIATION_SEAL_CHANGED:'+repr(bad))
    if(OUT/'CURRENT_S2_PORTFOLIO.csv').exists():raise ValueError('UNQUALIFIED_PORTFOLIO_FILE')
    print(json.dumps(dict(status='PASS',protected_files=state['protected_files'],sealed_files=len(seal['sha256']),
        ledger_events=state['ledger']['events'],ledger_head=state['ledger']['head'],S2_computed=False,orders=0,
        completion_sha256=digest(OUT/'completion_receipt.json')),sort_keys=True))


def main():
    state=preserve();p=read(OUT/'qualification_result.json');a=read(OUT/'action_record_reconciliation.json')
    c=read(OUT/'calibration_review.json');b=read(OUT/'hdfcbank_basis_review.json')
    reviews=read(OUT/'identity_extension_review.json');date=read(OUT/'common_date_reconciliation.json')
    new,old=xml('tests.xml'),xml('regressions_final.xml')
    assert new==dict(tests=33,errors=0,failures=0,skipped=0)
    assert old==dict(tests=93,errors=0,failures=0,skipped=0)
    assert a['complete_observed_query']and p['supported_long_intervals']==14 and not p['S2_computed']
    assert p['diagnostic_lost_dates']==84 and c['feature_order_match']
    save('preservation_receipt.json',state)
    save('validation_receipt.json',dict(new=new,retained=old,total_passed=126,total_failed=0,
        positive_optimizer_tests='Synthetic inherited fixtures only; no market-data fitting',
        actual_current_estimator_calls=0,actual_current_optimizer_calls=0,new_Ridge_inference_calls=0,
        source_requests_in_tests=0,credential_reads_in_tests=0,orders=0,website_rebuild=False,
        attempts_not_pooled=True,failed_harness_attempt_retained=True))
    save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],
        added_source_sha256={p:digest(ROOT/p)for p in SOURCES},output_namespace=str(OUT.relative_to(ROOT))))
    with(OUT/'PER_STOCK_QUALIFICATION.csv').open('x',newline='')as stream:
        writer=csv.writer(stream);writer.writerow(['symbol','isin','qualified_start','qualified_end','qualified_returns','long_interval_supported','earlier_price_basis','information_cutoff'])
        for r in reviews:writer.writerow([r['symbol'],r['isin'],*r['qualified_interval'],r['valid_qualified_returns'],r['full_window_supported'],r['conclusion']['price_basis_supported'],r['information_cutoff']])
    report('OFFICIAL_ACTION_COUNT_RECONCILIATION.md',f'''# Gate A: PASS — observed query reconciled at record level

The original4,277-versus4,276 discrepancy is **explained as an exact content difference between exports**, rather than inferred from count subtraction. The original CSV has4,276 distinct data rows, one header,4,277 physical lines and0blank/duplicate records. Its line count cannot be used as its action count. A single bounded repeat of the same normal official1May2024–15January2026 query returned4,277 distinct data rows/4,278 physical lines. Every original record matches exactly across all nine fields; no record was removed or altered. The new export adds this one record:

|Field|Added record|
|---|---|
|Symbol / series|COASTCORP / EQ|
|Issuer|Coastal Corporation Limited|
|Purpose|Annual General Meeting/Dividend - Rs1.2 Per Share|
|Face value|2|
|Ex-date|20September2024|
|Record date|-|
|Book closure|21–27September2024|

COASTCORP is outside the fixed15-stock cohort. This conclusion follows the identified symbol/series/effective record, not an assumption that a one-row difference is immaterial. Original SHA256 `{a['old_sha256']}`; new SHA256 `{a['new_sha256']}`. Both original exports remain unchanged. `ACTION_RECORD_MANIFEST.csv` binds every new record number and canonical record hash to its old/new membership; `action_record_reconciliation.json` retains the full delta and field-level first/last-page matches.

The normal official [NSE action interface](https://www.nseindia.com/companies-listing/corporate-filings-actions) showed the exact custom dates and blank company/purpose filters. First page:50observed rows; final page:27observed rows, **Displaying4251–4277 of4277**. All77visible first/last records match the new export; truncated visible purposes are checked by explicit prefix with all other eight fields exact. The last page contains an empty DOM row, which is not a data record. The export count equals the independently observed page count and page arithmetic. There was no full86-page crawl, forged API parameter, cookie/header/proxy manipulation or source-access bypass.

**Confidence:** high for completeness of this observed bounded query/export and identification of the earlier CSV omission relative to it. The underlying mechanism of the earlier omission remains unknown: no evidence distinguishes transient export behavior, version timing or a backend change. The page count alone did not prove exactly one missing corporate action; record comparison now demonstrates one added export record. No original transmission/publication time is reconstructed. As with the retained B48 policy, complete observed query does not guarantee that no issuer filing is absent, misclassified or subsequently revised.

New official observations/export were received31October2026; exact page times and controls are under `official_browser_final/`. The first datepicker attempt did not set its start field; the journal preserves the correction and the final verified scope before export. No Upstox candles/master/actions or credentials were requested in this mission.
''')
    price_table='|Field|Official raw|Provider|Exact half of raw|Provider minus exact half|\n|---|---:|---:|---:|---:|\n'
    for r in b['price_comparisons']:price_table+=f"|{r['field']}|{r['official']}|{r['provider']}|{r['exact_half']}|{r['provider_minus_half']}|\n"
    report('HDFCBANK_PRICE_VOLUME_BASIS.md',f'''# Gate B: BLOCKED — bonus verified; provider cash-history convention unqualified

The authoritative evidence confirms a **1:1 bonus**, not a new split assumption. Existing authenticated issuer PDF SHA256 `62674bb7d8f4b9f09eba645df14c6793f66114743fd8f48f73d1fca348b1fe94` states record date27August2025 and allotment28August2025 of7,677,039,761 new Re1shares, producing15,354,079,522 paid-up Re1shares. [Issuer disclosure](https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/about-us/stakeholders-information/disclosures/other-stock-exchange-disclosure/18/28aug2025-se-disclosure-allotment.pdf). The issuer references the19July decision and later intimations; record/allotment dates are not substituted for the ex-date.

Fresh official web verification of [NSE FAOP69840,25August2025](https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf) independently confirms **ex/effective26August2025**, faceRe1, ratio1:1 and factor2 for derivatives. The already saved MSE circular and newly reconciled NSE action record agree. This new NSE check is recorded as official PDF web extraction, not a fictitious local PDF download/hash. Its derivatives tick-rounding/lot-adjustment instructions do not specify Upstox's cash-equity historical-candle rounding or quantity normalization.

At the independent2May2024 CM final-price anchor, ISIN is the same `INE040A01034`/EQ. The compared column is official `CLOSE`, not `LAST` or `PREVCLOSE`:

{price_table}
Official traded quantity **16,737,503** versus provider **33,475,006**, exactly twice. The ratio/direction is consistent with bonus-adjusted price/share units; that is a supported explanation of the approximate scale, **not** a certified whole-history transformation. Doubling provider close gives1532.20 rather than1532.25; doubling its low gives1520.40 rather than1520.35. A tick-rounding hypothesis can fit these points, but is many-to-one and does not recover the exact original cash prices. A known bonus factor alone does not establish the provider's effective boundary, all other adjustments, tie-breaking, close definition, or historical volume policy. Constant scaling would cancel in exact same-segment returns, but these values are not exact constant rescalings; rounding and event boundaries remain relevant.

The reviewed [Upstox V3 documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) describes OHLCV fields but does not provide the needed entire-history adjustment/rounding/volume-unit contract. No absence-of-policy claim beyond the reviewed evidence is made. Both raw/provider records, response hashes and all old conflict evidence are retained. No price multiplication, volume division, return filling, adjustment fit or unit splice was applied. HDFCBANK's earlier history therefore remains unqualified; its accepted16January–30October2026 scope and191returns remain valid and unchanged.
''')
    table='|Stock|ISIN|Long interval|Qualified returns|Result|\n|---|---|---|---:|---|\n'
    for r in reviews:
        table+=f"|{r['symbol']}|{r['isin']}|{'2May2024–30October2026'if r['full_window_supported']else'16January–30October2026 only'}|{r['valid_qualified_returns']}|{'SUPPORTED'if r['full_window_supported']else'EARLIER BASIS BLOCKED'}|\n"
    report('HISTORICAL_IDENTITY_EXTENSION.md',f'''# Gate C:14 supported extensions; aggregate15-stock gate BLOCKED

This mission extends the existing reviewed evidence without changing its policy or overwriting old reports. It applies the unchanged `research/qualification_b48/review_v3.py::composite_conclusion` prospective-input standard to the earlier interval. A present-day instrument master or matching endpoint price alone cannot pass that standard.

{table}
For each supported name the evidence jointly binds the2May2024 official EQ price/ISIN anchor and dated security point; the independently authenticated16January/19October/23October2026 points and30October extension; unchanged `FinInstrmId`, ISIN, series, face-value encoding and board lot; effective-dated official symbol/name-change lists; the now reconciled earlier action export plus both retained2026 action ranges; every recovered bar's instrument key and two stable source observations; exact source overlaps; independent price anchors; and the original raw-close/event-masked feature/return convention. These elements are not inferred from current master content alone. No symbol/ISIN/series mismatch or intervening effective name/symbol change was observed for these15 names. Security fields' internal update stamps are not represented as their publication times.

All14 supported names have no unresolved structural action in the requested interval, exact independent OHLCV anchors and no unexplained integrity trigger; all known dividend/buyback dates and following returns remain masked. HDFCBANK has an independently documented bonus and incompatible historical price/quantity units, so the existing unsupported-structural-event and independent-basis rules fail it. Same ISIN and unchanged face value do not neutralize a bonus share-unit change. It retains only its already admitted scope.

`identity_extension_review.json` records every acceptance/rejection fact, instrument, requested and accepted effective intervals, action dates, dated points, actual review timestamp, information cutoff **30October2026**, and exact source/content hashes. `PER_STOCK_QUALIFICATION.csv` summarizes the results. Known masks, including accepted-history boundary exclusions, were preserved. Original availability/revision times remain unknown; sources were actually observed before the2November prospective decision window. These are bounded composite research-input assessments, not independent certification of each historical daily raw price, listing membership outside the interval, historical executable prices or strict historical point-in-time publication.
''')
    report('COVARIANCE_WINDOW_VERDICT.md',f'''# Gate D: BLOCKED —14 risk-eligible assets, minimum15

The actual frozen wrapper in `research/rama_rank/risk.py` is unchanged (SHA256 `{digest(ROOT/'research/rama_rank/risk.py')}`). It takes756past session slots; retains **each asset with>=600valid returns**; requires **>=15assets**; then uses complete-case deletion and requires **>=126joint dates**. The underlying Ledoit-Wolf estimator requires126finite rows. **Neither requires600synchronized dates.** Six hundred individual returns do not guarantee126common dates. No pairwise deletion, forward fill, threshold change or estimator substitution was introduced.

The recovered621close/session suffix is within the756slot ceiling. Of621diagnostic dates, **537remain jointly aligned;84are excluded**. The complete9,315stock-date `COMMON_DATE_GAP_MATRIX.csv` classifies every cell and both diagnostic/admitted joint flags:

|Mutually exclusive lost-date class|Dates|Explanation|
|---|---:|---|
|Corporate action or following return|80|Union of52stock-action cells and52following-action cells; overlapping stock exclusions are not double-counted as dates|
|Initial return and following exclusion|2|2–3May2024: no preceding close at window start, plus unchanged screening propagation|
|Preserved accepted-history boundary|2|16and19January2026; old exclusions remain intact when joining source scopes|
|Genuine missing observations|0|All15have all621reviewed sessions|
|Unexplained identity/timestamp/validation date losses|0|HDFCBANK basis instead blocks its earlier scope; it was not mislabeled a missing candle|

There are164excluded diagnostic stock-date cells:15initial,15following-initial,52action,52following-action and30preserved-boundary. Weekends/holidays outside the reviewed calendar are not silently counted as missing returns. Special live sessions18May2024,1February2025,1February2026 and weekday Muhurat sessions remain included. All diagnostic losses are explicitly accounted for; no additional candle request is needed for these dates.

After action reconciliation and composite review, **14stocks have605–613qualified returns**; HDFCBANK still has191, short409. The supported14-stock intersection contains **543dates**, but14assets cannot satisfy the minimum15. Across the required15stocks there are **168joint admitted dates**; although168exceeds126, HDFCBANK fails600 and the estimator pool has only14members. Diagnostic all15counts would give605–613returns and537common dates, sufficient numerically if the missing source/basis evidence qualified; diagnostic content cannot authorize estimation.

Current covariance estimation and optimizer calls remain0. Matrix, PSD result, condition number and current risk are null, not a recycled archived covariance. The frozen estimator remains daily Ledoit-Wolf, symmetric validation and diagonal floor `max(trace(C)/n*1e-8,1e-12)` with nonnegative floor-minus-minimum-eigenvalue addition; numerical safeguards are not substituted for source admission. The stored qualified panel is cutoff30October, contains no future-date row and preserves prior admitted return values. Input/return hashes are sealed in the completion receipt.
''')
    report('CALIBRATION_COMPATIBILITY_VERDICT.md',f'''# Gate E: BLOCKED —current required risk cohort/basis not fully supported

An independent audit confirms **the exact frozen Ridge artifact, feature order and preprocessing**: original file SHA256 `{state['frozen_Ridge_sha256']}`, canonical model hash `{read(RANK/'current_ridge_result.json')['model_hash']}`. All model values match the frozen manifest, and its `feature_names` equals the unchanged15-feature order. Coefficients, saved median imputations, scale means and scales each retain15dimensions; no scaling/imputation/model fit occurred. Full comparisons and source references are in `calibration_review.json`.

Calibration artifact SHA256 `{c['artifact_sha256']}` selects the original Ridge2023 row: slope20 **0.0005129248351150667**, horizon20, shrinkage0.1, residual SD20 **0.0678742266585428**,162dates/4400pairs. Training labels end13November2020; validation labels3November2021; calibration labels30December2022, before the2023 outer evaluation and the current decision. Frozen source/split/code provenance and current availability are bound; original historical publication vintages are not invented.

The exact deployment rule is rank the saved scores by percentile on the actual S2 risk-eligible pool, subtract0.5, multiply by frozen slope20/20, clip[-0.002,0.002]. Calibration used20-session stock price returns centered by same-date cross-sectional mean. Output is **daily decimal active price return**, with first-order20-to1conversion, not absolute/annual return or compounded wealth. No future current labels are needed to apply the map; the2023fold year does not itself expire it. The retained coefficient is not refit or numerically replaced.

The long basis now supports14members, but the required15-stock pool remains unsupported at HDFCBANK and below the frozen asset minimum. The exact whole-cohort source/event-mask/price-unit mapping needed for applying the expected-return magnitudes has therefore **not passed**. The14-member pool must not replace the required15 or be ranked as an unauthorized substitute. Current `mu` remains null. No current calibration accuracy or benefit is claimed. Resolve the HDFCBANK basis and resulting risk-pool eligibility, then complete a substantive evidence-based assessment of this same frozen map's current source/selection/magnitude applicability; a signed review field alone supplies no evidence and a refit is not authorized.
''')
    stamp=p['computation']['decision_at']
    report('FIRST_ELIGIBLE_S2_VERDICT.md',f'''# BLOCKED — no eligible S2 allocation

Actual decision assessment: **{stamp}**. Saved Rank inference: **2026-10-31T06:20:01.902492+00:00**. Cutoff30October2026; intended regular session2November2026 before09:15Asia/Kolkata. At this assessment the saved target remains within its recorded prospective decision window; it was not rerun, backdated or presented as a later signal. The computation guard rejects it automatically at/after the deadline.

GateA now passes observed action-query reconciliation. GatesB/C fail HDFCBANK's earlier structural/price-volume basis; GateD has only14of15required risk-eligible members; GateE lacks full current risk-cohort/basis compatibility. These failures are recorded independently. The conditional path refused **before** applying current means, estimating covariance or running the optimizer. Current estimator calls0, optimizer calls0, Ridge inference0, fits0; S2weights, risk and expected return remain null. No misleading portfolio CSV was created.

Fourteen stocks now qualify605–613returns; HDFCBANK retains191. The all15admitted intersection is168dates, the supported14-stock intersection543, and the diagnostic all15intersection537. The84lost diagnostic dates are fully explained and are not a requirement for600synchronous rows. The exact smallest remaining asset gate is HDFCBANK's **409additional valid admitted returns** within the unchanged trailing756slots; its already recovered content is numerous enough but its basis is not certified.

The previously admitted S1 Top-10 shadow target remains9%each/10%cash. It is neither S2 nor actual account holdings; S2-minus-S1 allocation/risk/cost comparisons remain null. No orders or previews were created. Real saved Upstox data was consumed, including all12,840recovered observations, with **0new Upstox requests**,0newcandles and0credential reads. One bounded official query/export and its first/last pages supplied new action evidence. Virtual orders0, brokerage orders0, recorderOFF, candidate9inactive, genuine ledger47events/unchanged head/0predictions/0outcomes. No alpha, realized performance or independent risk reduction is claimed.
''')
    report('NEXT_UNBLOCKING_ACTIONS.md', '''# Remaining exact work

1. Reuse all saved raw/provider histories and now reconciled action export. GateA's content discrepancy is resolved; do not repeat full-history acquisition or request missing candles for already explained masked dates.
2. Resolve HDFCBANK's historical cash-equity basis over2May2024–30October2026: independently bind its effective bonus/unit timeline, provider close/rounding/volume adjustment convention and entire-history applicability. The verified1:1bonus does not supply the missing candle methodology. Exact official raw observations under a permitted source route could instead support an independently qualified raw basis; do not silently invert rounded prices, divide quantities or splice sources. Preserve both records and conflicts. Source-specific evidence must show a justified method, not fit a factor to force agreement.
3. Apply the unchanged composite interval review and action masks to HDFCBANK. It needs>=600valid admitted returns (currently191), within756slots. Then verify>=15eligible assets and>=126complete common dates. Existing diagnostic605–613returns/name and537common dates show numerical feasibility, not admission. Keep prior boundary exclusions unless a separately justified policy review explicitly changes them; this mission retained them.
4. Finish the frozen calibration's actual15-stock source/selection/magnitude compatibility assessment with exact model/calibration hashes, saved preprocessing and20-session active-return/daily-unit convention. No refit, invented coefficients, changed horizon or future current labels. Only all gates passing may trigger the existing S2 optimizer once, with provenance/constraints and0orders. If completion is after2November09:15IST, the saved signal is a dated snapshot: no backdated2November allocation or silent later-current claim.
5. HMM/S3 remains blocked on admitted S2 inputs plus the original>=30-stock regime observation basis, frozen scaler/parameters, same-model terminal and complete causal filtering path. State mass/effective support>=50 and126-row conditional pooling must hold; no smoothed/archived-other-date state substitutions. Compare both qualified portfolios under common matrices and disclose covariance-dependent regularization anchors. No independent HMM benefit is established.
6. RAMA-X remains a separate scientific/source-permission program. This reconciliation grants no RAMA-X alpha, protocol approval or forward collection authority. Preserve its sealed historical publication/correction/identity/volume gates and the source-access/design questions in the existing scientific-permission review. Do not treat equity price-history admission as volume-unit qualification or permission for automated official-site collection. No new RAMA-X implementation/audit/experiment was run.

Supervised virtual execution also remains separately unauthorized and needs qualified targets, account/quote valuation, revision/idempotency and unchanged operational20%distance/HHI guards. Brokerage orders, genuine recorder activation and unattended collection remain outside this mission.
''')
    report('VALIDATION_AND_PRESERVATION.md',f'''# Validation and preservation: PASS

**126focused Python tests passed,0final failures:**33new record/gap/gate tests plus93retained covariance-extension/Markowitz/API tests. New tests cover record deltas independently of counts, header/line distinctions, first/last-page content, pagination/filter changes, source-conflict retention, noninvertible bonus-price rounding, independent ex/record/allotment dates, exact source hashes, unchanged composite-rule refusal, all9,315stock-date masks, per-stock/common-date minima, saved feature/scaling/calibration consistency and each independent failed gate. Deadline tests reject future and expired/backdated inference. Real-input tests make estimator/optimizer/fits raise and verify blocked refusal before any call. Retained positive fixtures verify numeric feasibility/bounds/cash only on synthetic data with a mocked covariance; they do not compute current S2 or fit models.

JUnit receipts: `tests.xml`33pass; `regressions_final.xml`93pass. An initial retained run passed84but had9temporary-fixture setup errors because the parent of the explicit scratch directory did not exist; its log/XML are preserved. Creating the isolated parent resolved it with no old code/test change. Attempts are not pooled. The existing Starlette/httpx deprecation warning remains. No website/C++ rebuild or whole-repository/legacy-test pass is claimed. The initial audit copy retained under `initial_audit/` recorded the feature-order field under the wrong manifest key; it is preserved, and final source/tests explicitly compare `feature_names` with the unchanged15-feature order.

All **{state['protected_files']:,} protected task-entry files** match; all **{state['runtime_files']} protected runtime files** remain preserved. The full predecessor seal verified at entry; task baseline binds its receipt and all protected/source/research bytes. Five new research source files and exact hashes are listed in `CHANGED_FILES.json`. No existing source file, frontend/API, dataset, model, AX1/AX2panel, specification, protocol, report or seal was overwritten. New accepted/diagnostic views live solely in this versioned namespace. The web view's old sealed result remains historical and was not silently changed.

Genuine ledger independently verified read-only:47events, head `{state['ledger']['head']}`, zero predictions/outcomes; recorderOFF/paused, candidate9inactive and approvals unchanged. Ridge SHA256 `{state['frozen_Ridge_sha256']}`, candidate protocol `{state['candidate_protocol_hash']}` match. `.env` inode,size,mode and modification timestamp match; this mission did **not read credentials**, refresh tokens or change provider permissions. No private credential values were logged.

New Upstox requests0, new Ridge inference0, current covariance calls0, current optimizer calls0, model fits0, virtual orders0, brokerage orders0. One normal official action query/export and2page observations were bounded in `source_plan.json`; the temporary browser is closed. No scheduler, unattended collector, app server, automatic rebalance, genuine registration or recording was activated. `preservation_receipt.json` and `completion_receipt.json` bind machine-readable state and all new nontransient sources/reports; scratch databases/caches are excluded from the new seal.
''')
    report('FINAL_STATUS.md',f'''# SHADOW_ONLY — GateA resolved;14 histories extended; S2 still BLOCKED

- **4,277vs4,276 explained:** new same-scope official export has4,277data records, exactly the original4,276plus a20September2024COASTCORP action. No old record changed/removed; first50/last27records independently reconcile. Original omission mechanism remains unknown. Complete observed query now supported.
- **HDFCBANK:** issuer/NSE independently verify1:1bonus,26August2025exdate,27Augustrecord,28Augustallotment. Provider close766.10versus raw1532.25 and double volume are not an exactly invertible entire-history cash-candle method. Basis remains BLOCKED; no transformation applied.
- **Common-date losses:**84of621diagnostic dates=80action/following+2initial+2preserved-boundary exclusions;164stock-date cells. Missing candles0, unexplained losses0. Diagnostic common537; frozen minimum126, not600common.
- **Qualified now:**14stocks have605–613returns; HDFCBANK191. Supported14-stock common543dates; required15-stock common168dates. Only14assets pass600, below minimum15.
- **Calibration:** exact model/feature/preprocessing and20-session daily-active-return map verified; current full15-stock source/risk-cohort compatibility NOT QUALIFIED. No refit/current mean vector.
- **S2 computed:NO.** Current estimator/optimizer calls0; weights/risk/means null; no S2portfolio CSV. Existing Rank Top-10 shadow target remains scoped to30October/2November. Actual assessment `{stamp}` precedes the recorded2November09:15ISTdeadline; no backdating.
- **Sources/operations:** all12,840recovered Upstox observations reused;0newUpstoxrequests/credentialsreads. One bounded official action export. New Rank inference0, fits0, virtual orders0, brokerage orders0, scheduler0.
- **Validation/preservation:**33new+93retained=**126tests passed**,0final failures. **7,085protected files** and130runtime files preserved. Ledger47events/unchanged head/0predictions/0outcomes; recorderOFF, candidate9inactive, approvals unchanged. Five additive research files, no existing source/UI changes.

Remaining: reconcile HDFCBANK cash-history units and qualify its earlier interval, then recheck15-asset600/126admission and frozen calibration compatibility before one conditional S2 calculation. HMM still requires admitted S2 inputs and compatible30-stock causal filtering evidence; RAMA-X design/source permissions and sealed qualification gates remain independent. No alpha or independent risk/return improvement is established. See `NEXT_UNBLOCKING_ACTIONS.md` for exact scope.
''')
    preserve()
    paths=[ROOT/p for p in SOURCES]
    for path in OUT.rglob('*'):
        rel=path.relative_to(OUT)
        if not path.is_file()or any(part in {'scratch','__pycache__'}for part in rel.parts):continue
        if path.name in {'completion_receipt.json','finalization.log'}:continue
        paths.append(path)
    save('completion_receipt.json',dict(schema='S2_RECONCILIATION_COMPLETION_V1',sealed_at=now(),
        GateA_resolved=True,long_intervals_supported=14,S2_computed=False,orders=0,model_fits=0,
        sha256={str(path.relative_to(ROOT)):digest(path)for path in sorted(set(paths))}))
    verify()


if __name__=='__main__':verify()if'--verify'in sys.argv else main()
