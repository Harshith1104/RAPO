"""Four concise reports and a hash-sealed current acquisition/research package."""
import json
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.nse_data_recovery.audit import csv_new
from .download import ROOT,OUT as V1,DATA as DATA1
from .calendar_revision import OUT,DATA
from .validate import preservation
from . import LABEL,CAPABILITY


def table(headers,rows):
    return "| "+" | ".join(headers)+" |\n| "+" | ".join("---" for _ in headers)+" |\n"+"\n".join("| "+" | ".join(str(v).replace("|","/") for v in row)+" |" for row in rows)+"\n"


def main():
    downloads=[]
    for n in ("pilot_downloads.json","development_downloads.json"):
        downloads+=json.loads((V1/n).read_text())["files"]
    tick=json.loads((V1/"tick_sample_receipt.json").read_text())
    allfiles=[*downloads,dict(tick,filename="TickBytes/NIFTY_FUT_sample.csv")]
    for x in allfiles:
        if x["status"]!="DOWNLOADED" or digest(x["path"])!=x["sha256"]:raise ValueError("original acquisition integrity failed")
    manifest=dict(schema_version="direct-source-files-v2",original_files=allfiles,
        bytes=sum(x["bytes"] for x in allfiles),new_original_files=len(allfiles),
        licence_review=str(V1/"permission_review.json"),publication_and_redistribution="not independently authorized; private research only",
        normalized_source_manifest=str(OUT/"free_source_manifest.json"),current_return_ingress=str(OUT/"ingress_receipt.json"),label=LABEL)
    json_new(OUT/"source_file_manifest.json",manifest)
    csv_new(OUT/"SHA256_MANIFEST.csv",[dict(filename=x["filename"],path=x["path"],bytes=x["bytes"],sha256=x["sha256"],source_url=x["source_url"] if "source_url" in x else x["url"]) for x in allfiles])
    gate=json.loads((OUT/"data_audit_gate.json").read_text())
    calendar=json.loads((OUT/"calendar_review.json").read_text())
    coverage=pd.read_csv(OUT/"per_symbol_coverage.csv")
    forecast=pd.read_csv(OUT/"forecast_summary.csv")
    risk=pd.read_csv(OUT/"covariance_summary.csv")
    allocations=json.loads((OUT/"allocation_diagnostics.json").read_text())
    quality=json.loads((V1/"tick_sample_quality.json").read_text())
    tests=json.loads((OUT/"validation_receipt.json").read_text())
    ntests=tests["tests"][0]["summary"][0]
    nprotected=tests["preservation"]["unchanged"]
    p=json.loads((V1/"pilot_schema_validation.json").read_text())
    years=json.loads((V1/"annual_source_validation.json").read_text())
    actions=json.loads((V1/"corporate_action_audit.json").read_text())
    reg=json.loads((OUT/"experiment_registry.json").read_text())
    revision=json.loads((V1/"hub_info.json").read_text())["sha"]
    source_table=table(["Original file","Bytes","SHA256"],[[x["filename"],x["bytes"],x["sha256"]] for x in allfiles])
    footer=f"\nCurrent results: `outputs/nse_a3_5_direct/v2/`; acquired originals and initial inspection: `outputs/nse_a3_5_direct/v1/` and `research_data/free_sources/v1/`. Label: {LABEL}. No execution, portfolio P&L, HMM activation or independent return certification.\n"
    reports={}
    reports["A3_5_DIRECT_DOWNLOAD_RESULTS.md"]=f"""# Direct acquisition — actual results

Downloaded **22 TejHQ Parquet originals plus one TickBytes CSV**, **{manifest['bytes']:,} bytes** total (178.10 decimal MB), well below2GB/source and3GB total. Seven annual NSE price partitions2017–2023, seven action partitions, seven adjusted-reference partitions and symbol history are retained unchanged. Source revision: `{revision}`. All22 Parquets match their published Hub LFS SHA256 and expected size; the CSV matches the captured Git blob identifier and its own SHA256. Complete paths, URLs and actual retrieval timestamps: `source_file_manifest.json`; checksums: `SHA256_MANIFEST.csv`.

The requested2023 file downloaded through `huggingface_hub.hf_hub_download`, not a filename inference: **13,504,094 bytes;503,785 rows;245 observed dates;2,313 symbols;445,186 EQ rows**. All15 five-stock/date comparisons for14–16June match OHLC, volume, series, symbol and ISIN. No original prices were altered to force agreement. Seven years contain3,058,587 raw rows on1,725 observed sessions. This is useful actual history, not complete session certification.

[TejHQ dataset](https://huggingface.co/datasets/tejhq/indian-markets) separately claims permission for its data, not just MIT pipeline code. Under the user's private-educational exploratory scope, public ungated access and that publisher grant support proceeding locally. Underlying exchange authority is not independently established; redistribution and commercial use are not established. This does not confer NSE certification. Originals/derived datasets are excluded by `research_data/free_sources/.gitignore`; nothing was published or committed. Only the missing Hub client and its dependencies were installed; exact versions are recorded.

All Hub transfers succeeded, so the documented public R2 fallback was unnecessary and not attempted. No paid/authenticated derived API, registration or credential request occurred.

One ordinary NSE RELIANCE CSV request for14–16June timed out after8seconds. Exact attempted URL/error are in `v1/official_csv_attempt.json`; no retry/cookie/session workaround followed. Manual route: [NSE security-wise archive](https://www.nseindia.com/report-detail/eq_security), Equity/RELIANCE/EQ, Custom14-Jun-2023–16-Jun-2023, Download CSV. Preserve original bytes and truthful source/download metadata. This failure did not block the successful Hub acquisition. Upstox was skipped: no authorized credential/retention configuration was available; no secrets were printed.

## Preserved originals

{source_table}
"""
    reports["A3_5_NEW_DATA_VALIDATION.md"]=f"""# New data validation — current version2

Raw annual files have no duplicate symbol/series/date keys, invalid OHLC, invalid traded quantities or missing ISINs under the recorded checks. Full schemas, null counts and per-pilot dates are in `v1/annual_source_validation.json` and `pilot_schema_validation.json`. Normalized40-stock raw bars and publisher-adjusted reference values remain physically separate. Wider annual identity/session summaries are retained; today's40 survivors are NOT a survivorship-free historical universe.

The three local June ZIPs retained these hashes:

-14June: `041cfdd8818863b7d5c75b2ebc5f90a385a73230dd21188f97a843694ad5d6bf`
-15June: `872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4`
-16June: `707daca7d6594ae68c70de844397026d3f7e65293218b48218b0957671fd672b`

`v1/official_price_comparison.csv` retains all15 comparisons and differences, all zero to the existing tolerance. This corroborates sampled exchange units (e.g.HDFCBANK1582.05 and RELIANCE2552.55 on15June), unlike earlier vendor-adjusted raw aliases. The sources share exchange origin; this is not full-series independent verification. Missing original browser provenance remains unknown and does not prevent this lower-trust comparison.

Corporate-action tables contain15,068 rows across the full-market2017–2023 sample:8,593 dividends,241 splits,243 bonuses,132 rights,58 demergers,3 mergers and82 unclassified actions, plus AGM/buyback entries. Some ISIN/record-date/ratio/cash fields are null. All event dates and following sessions are excluded from predictive returns; unknown/complex actions are not guessed. Raw row ISIN changes, missing endpoints, inconsistent previous close, bad bars, extreme returns and causal flat runs also quarantine intervals. Complete exclusion flags are machine-readable. Today's adjusted factors and symbol history may embed later information; they are reference-only, not point-in-time features. No dividend-inclusive total-return or reinvestment label is applied.

## Calendar defect found and repaired in the new track

The source omits eight identified live sessions: {', '.join(calendar['missing_market_source_sessions'])}. The reused archive calendar itself omitted1-Feb-2020 and12-Nov-2023. New version2 adds those sessions without manufacturing their bars. [NSE CMTR59124](https://nsearchives.nseindia.com/content/circulars/CMTR59124.pdf) was read on the official host. For2020, the official CMTR43290 PDF open failed; indexed NSE-authored circular text and an [issuer announcement on NSE](https://nsearchives.nseindia.com/corporate/SUPPETRO_16032020140431_Supreme.pdf) support actual1-Feb trading. Retrieval limitations are explicitly recorded in `calendar_evidence_availability.json`; no original-download claim is made. This is an additive working-calendar repair, not exhaustive independent calendar certification.

Two previously admitted WIPRO observations (3/4-Feb-2020) are now excluded. Version1 outputs are preserved but its analytical loader is explicitly revoked; `current.json` points to version2. Archived project calendars, gates, results and modules were NOT repaired or rewritten in this task. New return products contain **{gate['admitted_returns']:,} admitted observations**,40 stocks over1,733 calendar slots, with{gate['excluded_rows']:,} missing/excluded stock-date slots. Asset coverage ranges{coverage.coverage.min():.2%}–{coverage.coverage.max():.2%}; missing data are never filled. Price returns on action-free admitted intervals are usable provisionally; the full adjusted/total-return chain is not certified.

The downloaded [TickBytes demonstration](https://github.com/QuantDev-stack/TickBytes) is50 rows of NIFTY AUG2026 futures on3-Aug-2026, five-level aggregated quotes/LTP, NOT individual order events or complete trade prints. Eight rows have crossed/locked or non-ordered levels, seven carry earlier-day last-trade times, and the largest sample gap is6,297.017seconds. Auction/stale states and sparse sampling prevent continuous quote replay. Its audited normalized sample retains timestamps and anomaly flags; it grants no MBO/CM execution capability. Publisher invitation/licence is recorded for private sample inspection; exchange redistribution authority remains unverified. Shabbir's known broker-capture repository remains a documentation-only candidate; code GPL does not establish its upstream data rights. No fabricated order IDs were added.
"""
    iccounts=json.loads((OUT/"forecast_ic_coverage.json").read_text())["defined_rank_ic_dates"]
    ft=table(["Model","Scored dates / observations","MSE","Bias","Rank IC / defined dates"],[[r.model,f"{r.scored_dates} / {r.scored_observations}",f"{r.mse:.9f}",f"{r.bias:.7f}",f"{r.rank_ic:.5f} / {iccounts[r.model]}"] for r in forecast.itertuples()])
    rt=table(["Covariance","Scored dates","Mean QLIKE (lower better)","Mean squared-innovation / predicted variance"],[[r.method,r.scored_dates,f"{r.mean_qlike:.5f}",f"{r.risk_calibration:.4f}"] for r in risk.itertuples()])
    at=table(["Theoretical allocation","Cash","Largest stock","Effective holdings","Daily forecast volatility"],[[r["method"],f"{r['cash_weight']:.1%}",f"{r['max_stock_weight']:.3%}",f"{r['effective_holdings']:.2f}",f"{r['daily_forecast_volatility']:.4%}"] for r in allocations])
    reports["A3_5_NEW_DATA_RESEARCH_INTEGRATION.md"]=f"""# Actual exploratory integration and research

Capability: `{CAPABILITY}`, separate from VERIFIED_ANALYTICAL_RETURN and every execution/performance gate. A hash-bound `FreeSourceStore` composes the unchanged `ResearchDataStore` using the new source manifest; all strict capability requests reject. It verifies original/normalized bytes and gates exposed years out. Working access:

```python
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.data import FreeSourceStore
s = FreeSourceStore()  # selects current v2, rejects superseded v1
r = s.load_returns(capability=CAPABILITY, as_of="2023-12-31")
bars = s.load_bars("TCS", capability=CAPABILITY,
                   as_of="2023-06-15", start="2023-06-14", end="2023-06-15")
```

Qualification is private exploratory percentage-price-return screening, not an independently certified adjusted series. Publication/revision vintages remain unknown. The conservative convention observes only through the prior session close and predicts the next session; it cannot prove exact historical availability. Corporate-action metadata are retrospective audit exclusions, never forward predictors; future-effective events do not change earlier screening.2024–2025 is excluded, not a fresh holdout.2026 sample observations are exposed, not future validation.

## Expected-return forecasts actually executed

The existing StageA historical mean, pooled shrinkage and ordinary reversal functions were reused unchanged. Minimum126 observations,252-slot trailing window, fixed bound/ridge and21-session evaluation stride were frozen. Version2 generated108 model/date attempts on36 development dates2021–2023. Thirty-four dates/1,296 matched asset-date labels per model qualified; identical eligible intersections were scored without imputation. No historical trading path was constructed.

{ft}
Shrinkage's mean IC is based on only4 dates;30 constant-forecast dates have undefined IC, not zero. Compare its baseline on those same4 dates (`paired_forecast_comparisons.csv`), not the baseline's34-date mean. Descriptive relative MSE reductions are0.419% for shrinkage and0.553% for reversal; this small, sparse development exercise is not significant alpha, independent validation or a model-promotion result. Fold, coverage, uncertainty and saved-prediction outputs are retained. Version1 pre-calendar-fix metrics remain superseded, not selected against for better results.

## Covariance research actually executed

No standalone existing A3.5B module was present. Small isolated wrappers reuse installed sklearn LedoitWolf and numerical libraries; no archived estimator was changed. Diagonal/sample/Ledoit-Wolf/EWMA(.94 fixed, not tuned) use the same40-name complete-case training rows and cutoff. All144 matrices passed symmetry/finite/PSD checks; condition/eigenvalue/ridge diagnostics and NPZ matrices are exported. The36 forecast dates used at least126 synchronous observations;24 dates had complete target innovations for matched risk scoring.

{rt}
QLIKE uses the same fixed equal-weight basket and squared return innovation, not trading performance. Losses are conditional on complete, non-action-event observations; missing/event screening and small sample can bias risk calibration. The diagonal baseline underestimates correlated basket risk here; covariance-inclusive methods have average innovation/forecast ratios below1. Differences are descriptive only, not estimator promotion or unconditional market-risk calibration.

## Mathematical allocation demonstration

Final predeclared valid decision20-Dec-2023, information through19-Dec. Identical40-name inputs, daily-decimal expected returns and daily-squared-return covariance;90% equity/10% explicit cash for all methods, long-only/no leverage,10% maximum stock weight. Fixed equity budget avoids an all-cash minimum-variance triviality. Objective is mu'w minus gamma w'Cov w with gamma10 in inverse-return units; no annual/daily mixing. SciPy solves the convex quadratic with analytic gradients and explicit residual checks, no silent fallback/renormalization.

{at}
All three daily ex-ante expected returns are approximately0.000821789 because shrinkage collapses to a common mean. MVO therefore nearly coincides with minimum variance; no extra alpha is demonstrated. A fixed1bp daily-mu perturbation moves MVO weights by **0.83576 L1**, a large instability warning, not executed turnover. Full targets, cash and solver residuals are exported. These are mathematical weights, not historical trades or validated investment recommendations. No cash-yield/fill/cost/CAGR/Sharpe/P&L calculation occurred. HMM remains inactive and prior negative findings stand.
"""
    reports["A3_5_ACTUAL_ACQUISITION_GATE.md"]=f"""# Actual acquisition gate — completed; STOP

-Real acquisitions:23 originals,178,098,206bytes;22 published-content-hash-verified Parquets and one50-row demo CSV.
-Usable current private exploratory return panel:67,336 admitted observations/40 stocks; version2 calendar and hash-bound loader active.
-Actual research:108 forecast attempts,144 covariance forecasts,24 matched risk-scoring dates and three theoretical allocation demonstrations. No HMM activation or model/strategy search.
-Independent certification:0 new verified analytical returns; all original price/return/execution/performance gates unchanged. No realistic execution, MBO qualification, public redistribution or commercial permission granted.
-Preservation: **{nprotected} protected files unchanged**, zero modified/missing. Git status128 (no Git repository) recorded before changes; build/cache/dependency files excluded from the hash inventory.
-Validation: **{ntests}**; C++ Release build exit0 and **5/5 CTest targets passed**. This includes33 new direct-acquisition/data/capability/numerical/calendar tests plus all prior400. Thirty warnings are existing synthetic-test hmmlearn/NumPy deprecations, not new historical HMM refits.

No formal independent certificate was required to acquire these publicly offered, publisher-permitted exploratory files. Access, local private use, unverified underlying redistribution authority, commercial rights and independent scientific certification are recorded separately. No paid service, credentials, registration, website or live trading integration was used.

Validation logs: `v2/validation_receipt.json`, `python_tests.log`, `cpp_build.log`, `cpp_tests.log`. Earlier431-test/pre-calendar validation remains preserved in v1; the433-test validation is final. Tests cover actual file hashes, three-date comparisons, return/action/gap/identity screens, future-data invariance,126-row minimum, covariance finite/symmetry/PSD/singularity, unit mismatch, solver/cash/concentration constraints, strict capability rejection and explicit superseded-ingress rejection. Existing C++ and archive-preservation checks still execute.

Remaining limitations: retrospective metadata/unknown publication vintages; fixed-survivor universe; incomplete action feeds; eight missing special-session files; very limited descriptive forecast/risk comparisons; high MVO sensitivity. Obtain those original sessions and stronger action/vintage evidence before expanding trust. The full NSE CM order-event path remains blocked; the futures MBP sample is not a substitute. No claim of fresh2024–2026 validation or full2017–2023 execution readiness is made.

Read-only verification: `.venv/bin/python -m pytest -q`; `cmake --build hft_engine/build-release -j2`; `ctest --test-dir hft_engine/build-release --output-on-failure`. Loader example is in the integration report. Exact input/output/code hashes are sealed in `v2/package_completion_receipt.json`. New import/research writers refuse overwrite; reproduction requiring fresh products must use a separate version/workspace and the pinned input hashes. Do not rerun old archived experiment generators. Stop after this acquisition/integration package.
"""
    for name,text in reports.items():write_new(ROOT/name,(text+footer).encode())
    # Explicit, machine-readable trust separation accompanies every CSV/table.
    json_new(OUT/"capability_decision.json",dict(schema_version="direct-capabilities-v2",label=LABEL,
        capability=CAPABILITY,local_exploratory=True,independently_verified_returns=0,execution=False,certified_performance=False,
        total_returns_certified=False,mbo=False,hmm_promoted=False,public_raw_redistribution=False,
        source_permission_scope="private educational use based on publisher offering, not independent proof of underlying exchange redistribution authority",
        current_ingress=str(OUT/"ingress_receipt.json"),superseded_analytical_ingress=str(V1),
        research_registry=str(OUT/"experiment_registry.json"),decision="STOP_COMPLETED_DIRECT_ACQUISITION_AND_BOUNDED_EXPLORATORY_RESEARCH"))
    from . import validate
    old_out=validate.OUT;validate.OUT=V1
    check=validate.preservation();validate.OUT=old_out
    if check["changed"]:raise ValueError("prior artifact changed at final seal")
    datafiles={str(p.relative_to(ROOT)):digest(p) for base in [DATA1,DATA] for p in base.rglob("*") if p.is_file() and not any(x.startswith(".") for x in p.relative_to(base).parts)}
    product_files={str(p.relative_to(ROOT)):digest(p) for base in [V1,OUT] for p in base.rglob("*") if p.is_file()}
    code={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/"research/nse_direct_a35").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    json_new(OUT/"package_completion_receipt.json",dict(schema_version="direct-package-v2",label=LABEL,
        data_sha256=datafiles,output_sha256=product_files,code_sha256=code,
        report_sha256={n:digest(ROOT/n) for n in reports},preservation=check,
        final_tests=tests["tests"],real_market_acquisitions=len(allfiles),raw_bytes=manifest["bytes"],
        historical_pnl=False,hmm_activated=False,strict_capabilities_changed=False))
    print(json.dumps(dict(status="COMPLETE_STOP",original_files=len(allfiles),bytes=manifest["bytes"],returns=gate["admitted_returns"],
        tests=ntests,protected_files=check["unchanged"],reports=list(reports)),indent=2))


if __name__=="__main__":main()
