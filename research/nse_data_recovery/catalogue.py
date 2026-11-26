"""Explicit evidence review, 22 October 2026. Unknown rights remain unknown."""
import json
from .discover import OUT
from .controls import json_new
from .audit import csv_new

NSE = "https://www.nseindia.com"
PRODUCT = NSE + "/static/market-data/eod-historical-data-subscription"
RESEARCH = NSE + "/static/research/research-initiatives"
POLICY = NSE + "/static/market-data/nse-data-policy"
HF = "https://huggingface.co/datasets/tejhq/indian-markets"


def sources():
    # rows_inspected means numerical local market rows, NOT metadata entries or
    # publisher/viewer counts. Dataset coverage claims are kept separate.
    base = dict(review_date="2026-10-22", exchange="NSE India", actual_sessions=None,
                actual_instruments=None, rows_inspected=0, qualified_mbo_sessions=0,
                independent_return_certification=False, raw_redistribution_permission=False)
    rows = [
        dict(id="nse_securitywise", provider="NSE", url=NSE+"/report-detail/eq_security", origin="official", data_class="DAILY_OHLCV", category="FREE_DAILY_OHLCV_ACCESS_UNVERIFIED", cost="public browser export; no fee committed", authentication="interactive browser may be required", license_status="NSE educational/personal copyright permission; no general redistribution grant", download_status="UI_INSPECTED_NO_CSV_ACQUIRED", compatibility="Python CSV adapter after actual schema review; NOT C++ MBO", certification="NONE", blocker="no static ordinary export URL exposed by accessible UI; annual backend limit unverified"),
        dict(id="nse_local_bhavcopies", provider="NSE/user-supplied", url=NSE+"/all-reports#cr_equity_archives", origin="official claimed; original source authenticity scope varies", data_class="DAILY_OHLCV", category="FREE_DAILY_OHLCV_LOCAL_EVIDENCE", cost="already local", authentication="none for offline audit", license_status="local educational audit; original bytes retained; no raw redistribution grant", download_status="FIVE_LOCAL_ARCHIVES_REPARSED_NO_NEW_DOWNLOAD", actual_sessions=["2023-01-16","2023-06-14","2023-06-15","2023-06-16","2026-10-19"], actual_instruments=["RELIANCE","HDFCBANK","ICICIBANK","INFY","TCS"], rows_inspected=25, compatibility="existing Python legacy/UDiFF parser and RecoveryStore; NOT C++ MBO", certification="10 prior exact reference rows retained; 15 other rows no new capabilities", blocker="new June14/16 sidecars absent; UDiFF gate unchanged; complete action reviews absent"),
        dict(id="tejhq", provider="TejHQ", url=HF, origin="third-party exchange-derived", data_class="DAILY_OHLCV_AND_DERIVED", category="ACCESS_LICENSE_UNVERIFIED", cost="public Hub; no bulk download", authentication="public metadata; separate REST derived endpoints may need key", license_status="MIT label/publisher redistribution claim; underlying exchange authority unverified", download_status="METADATA_AND_INERT_PIPELINE_TEXT_ONLY", advertised_coverage="NSE 2010 onward; annual file paths 2010-2026 verified, row endpoints NOT verified", compatibility="Python Parquet candidate; NOT C++ MBO", certification="NONE", blocker="resolve exchange-derived reuse rights before pilot; complex-action factor handling not certification-ready"),
        dict(id="nse_mbo_sample", provider="NSE", url=PRODUCT, origin="official", data_class="MBO_SAMPLE_INCOMPLETE", category="FREE_SAMPLE_NOT_QUALIFIED_MBO", cost="sample public; production subscription", authentication="known sample offline catalogue; current ZIP browser retrieval failed once", license_status="sample demonstration; production undertaking required; no public raw publication", download_status="EXISTING_VALIDATION_REUSED_NO_NEW_SAMPLE_VERIFIED", actual_sessions=["2024-04-10"], actual_instruments="625 instrument-series catalogue entries (not necessarily 625 CM equities)", rows_inspected=600000, row_inspection_scope="prior A2/A3.2 results, not a new scan", compatibility="existing C++ full-pre-v1.13 parser/replay", certification="zero Qualified entries", blocker="partial sample; missing references/crossed books/unknown full session; no new distinct CM MBO sample found on product page"),
        dict(id="nse_historical_trade_sample", provider="NSE", url=PRODUCT, origin="official", data_class="TRADE_PRINTS_CANDIDATE", category="ACCESS_LICENSE_UNVERIFIED", cost="public sample link; production subscription", authentication="ordinary linked ZIP inaccessible via browsing tool", license_status="sample terms/retention to review", download_status="LINK_IDENTIFIED_NO_FILE_ACQUIRED", compatibility="separate trade format review required, not full MBO", certification="NONE", blocker="actual dates/schema/counts unknown; trade-only does not reconstruct additions/cancellations"),
        dict(id="shabbir", provider="ShabbirHasan1/NSE-Data", url="https://github.com/ShabbirHasan1/NSE-Data", origin="broker-captured Alice Blue per README; minute source points to Kaggle", data_class="LTP_OR_MBP_UNVERIFIED_AND_INTRADAY_BARS", category="ACCESS_LICENSE_UNVERIFIED", cost="public files listed", authentication="public metadata", license_status="GPL-3.0 repository label; Alice Blue/NSE recording/redistribution permission unverified", download_status="TREE_README_LICENSE_ONLY", advertised_coverage="minute 2017-2020; live filenames March-June2021; actual timestamps uninspected", compatibility="Python candidate after rights/schema; NOT accepted by C++ order-event parser", certification="NONE", blocker="no data-file schema inspected without permission; no evidence of genuine order lifecycle IDs"),
        dict(id="tickbytes", provider="QuantDev-stack/TickBytes", url="https://github.com/QuantDev-stack/TickBytes", origin="third-party broker/exchange pipeline not independently authenticated", data_class="MBP5_PLUS_LTP_AND_INTRADAY_BARS_DOCUMENTED", category="ACCESS_LICENSE_UNVERIFIED", cost="public small samples; larger packages subscription-only", authentication="public docs; paid private feed not accessed", license_status="MIT repository label; underlying exchange redistribution authority unverified", download_status="TREE_AND_SCHEMA_DOCS_ONLY", advertised_coverage="six NSE/BSE index underlyings, futures/options, not target five CM equities", compatibility="Python depth/bar candidate; NOT C++ MBO", certification="NONE", blocker="54 CSV sample paths; publisher 50-row claim not actual counted rows; actual sessions unknown; cash-equity scope unsupported"),
        dict(id="upstox", provider="Upstox V3", url="https://upstox.com/developer/api-documentation/v3/get-market-data-feed/", origin="authenticated broker real-time", data_class="MBP5_OR_MBP30_NOT_MBO", category="AUTHENTICATED_ACCESS_AND_RETENTION_UNVERIFIED", cost="free API marketing; D30 documented under Plus entitlement, not unconditional free access", authentication="account/app/OAuth bearer token; NO token requested", license_status="retention/non-display/research reuse and redistribution require confirmation", download_status="DOCUMENTATION_ONLY_NO_CONNECTION", compatibility="future Python snapshot collector only; no exchange queue reconstruction", certification="NONE", blocker="target instrument D30 entitlement and retention unresolved; 30-level subscription limit50 under Plus"),
        dict(id="nse_academic", provider="NSE EPR / Research Initiative 2.0 / Data Room", url=RESEARCH, origin="official approval channel", data_class="MBO_POSSIBLE_SUBJECT_TO_APPROVAL", category="ACADEMIC_APPROVAL_REQUIRED", cost="grant/concession discretionary, not awarded", authentication="faculty/institution proposal; approval and restricted workspace", license_status="NSE written research terms required", download_status="NO_DUPLICATE_ENQUIRY_SENT", compatibility="ask approval for existing C++ replay in NDR", certification="NONE", blocker="existing enquiry awaiting response; eligibility, exact data and export/retention terms unconfirmed"),
        dict(id="iima_library", provider="IIMA Vikram Sarabhai Library", url="https://library.iima.ac.in/a-to-z-databases/N.html", origin="licensed university facility", data_class="CM_ORDER_2019_2020_AND_TRADES_2022_LISTED", category="ACADEMIC_APPROVAL_REQUIRED", cost="institutional licence; not free public download", authentication="eligible affiliate/library approval; applicant entitlement unknown", license_status="restricted in-library use listing; no transfer authority", download_status="HOLDING_VERIFIED_NO_DATA_ACCESS", advertised_coverage="CM order2019-2020; CM/FAO trades2022; actual files not inspected", compatibility="C++ possible only with licence/workspace approval and file qualification", certification="NONE", blocker="user institution unspecified; never request informal copies"),
        dict(id="hf_minute", provider="xxparthparekhxx/indian-stock-market-minute-data", url="https://huggingface.co/datasets/xxparthparekhxx/indian-stock-market-minute-data", origin="third-party broker-derived per tags; upstream rights unverified", data_class="INTRADAY_OHLCV", category="ACCESS_LICENSE_UNVERIFIED", cost="public viewer; no download", authentication="no account created", license_status="MIT label does not establish exchange/broker rights", download_status="CARD_SCHEMA_PREVIEW_ONLY", advertised_coverage="viewer minute split ~713M rows; time column range2022-01-03 to2026-01-21; not independently verified coverage", compatibility="Python bars only; NOT C++ MBO", certification="NONE", blocker="no order IDs/lifecycle; permissions and adjustment conventions unverified"),
        dict(id="kaggle_minute", provider="hk7797/stock-market-india", url="https://www.kaggle.com/datasets/hk7797/stock-market-india", origin="third-party archive referenced by Shabbir README", data_class="INTRADAY_OHLCV_CANDIDATE", category="ACCESS_LICENSE_UNVERIFIED", cost="not verified", authentication="page returned no inspectable content; login requirements not verified", license_status="unknown", download_status="NO_FILES_ACQUIRED", compatibility="not MBO; Python only if later qualified", certification="NONE", blocker="actual files/schema/licence unavailable in bounded review"),
    ]
    for r in rows:
        if r["id"] == "kaggle_minute":
            r.update(license_status="CC BY-NC-SA 4.0 reported by prior project Kaggle API audit; current page uninspectable; underlying market rights not inferred",
                     authentication="prior catalogue records authentication required; no credentials used",
                     cost="public catalogue, authentication and rights review required; no paid commitment",
                     blocker="prior API metadata preserved in FREE_NSE_DATA_MANIFEST.json; actual files not acquired here; current webpage supplies no inspectable rows")
    return [dict(base, **r) for r in rows]


def main():
    rows = sources()
    ev = OUT / "source_evidence"
    hf = json.loads((ev/"tej_hf_repo.json").read_text())
    tree = json.loads((ev/"tej_hf_tree.json").read_text())
    parquet = [x for x in tree if x["type"] == "file" and x["path"].endswith(".parquet")]
    details = dict(hf_revision=hf["sha"], hf_last_modified=hf["lastModified"], parquet_count=len(parquet),
                   parquet_total_bytes=sum(x["size"] for x in parquet), files=parquet,
                   row_coverage_verified=False, market_data_downloaded=False,
                   caveat="tree filenames and publisher metadata are not actual row coverage or legal authorization")
    for label in ("tej_code", "shabbir", "tickbytes"):
        r = json.loads((ev/(label+"_repo.json")).read_text())
        t = json.loads((ev/(label+"_tree.json")).read_text())
        blobs = [x for x in t["tree"] if x["type"] == "blob"]
        details[label] = dict(tree_revision=t["sha"], tree_truncated=t["truncated"], pushed_at=r["pushed_at"],
                             files=len(blobs), csv_files=sum(x["path"].endswith(".csv") for x in blobs),
                             licence_label=r["license"]["spdx_id"], actual_data_rows_inspected=0)
    json_new(OUT / "external_tree_review.json", details)
    json_new(OUT / "source_registry.json", dict(schema_version="a35-recovery-sources-v1", sources=rows,
        policy_url=POLICY, review_scope="bounded non-exhaustive discovery, not legal advice; no rights inferred from availability",
        new_source_market_data_downloads=0))
    cols = ["id","provider","url","origin","data_class","category","actual_sessions","actual_instruments","rows_inspected","cost","authentication","license_status","download_status","compatibility","certification","blocker"]
    csv_new(OUT / "orderbook_source_matrix.csv", [{k: json.dumps(r[k]) if isinstance(r[k],list) else r[k] for k in cols} for r in rows])
    receipts = []
    for name in ("metadata_receipts.json", "documentation_receipts.json"):
        receipts.extend(json.loads((OUT/name).read_text()))
    json_new(OUT / "download_receipts.json", dict(schema_version="a35-download-receipts-v1", scope="metadata/documentation only; existing local market downloads have unknown retrieval dates", receipts=receipts,
        actual_new_market_files=0, actual_new_market_sessions=0,
        skipped=[dict(source="NSE legacy bhavcopy archive endpoint", reason="prior bounded attempts timed out; no retry"),
                 dict(source="NSE security-wise export", reason="interactive UI; no documented static export URL verified; manual instructions"),
                 dict(source="TejHQ/Shabbir/TickBytes", reason="underlying market-data rights unresolved; no data download"),
                 dict(source="NSE CM sample ZIP / trade-only sample ZIP", reason="one browsing-tool link open each failed; no retry or acquisition claim")]))
    json_new(OUT / "capability_decision.json", dict(schema_version="a35-recovery-capabilities-v1", review_date="2026-10-22",
        source_validity="PARTIAL; official local attribution evidence varies; third-party rights unresolved",
        integrity="FIVE_LOCAL_ARCHIVES_CRC_SCHEMA_HASH_PASS",
        exact_prior_reference_observations_retained=10, new_reference_certifications=0,
        structurally_valid_diagnostic_rows=25, vendor_comparable_rows=20,
        verified_analytical_returns=0, verified_total_returns=0,
        mbo_qualified_sessions=0, new_free_verified_mbo_sources=0,
        fresh_evaluation="NOT_AUTHORIZED; exposure ledger and prospective freeze required",
        execution_simulation="BLOCKED_UNCHANGED", executable_performance="BLOCKED_UNCHANGED",
        exploratory_return_capability="UNCHANGED_LOWER_TRUST_VENDOR_QUALIFIED_EXPLORATORY_RETURN",
        historical_forecasts_run=False, hmm_fits_run=False, mvo_run=False, backtests_run=False,
        permitted=["offline evidence inspection", "source metadata discovery", "exact prior reference reads through existing RecoveryStore"],
        decision="STOP_AFTER_DATA_RECOVERY_AUDIT; no execution or return-certification promotion"))
    json_new(OUT / "acquisition_plan.json", dict(schema_version="bounded-recovery-requests-v1", requests=[],
        status="NO_NEW_MARKET_DOWNLOAD_AUTHORIZED_BY_COMPLETED_RIGHTS_REVIEW",
        pending_pilot=dict(provider="TejHQ", symbols=["RELIANCE","HDFCBANK","TCS"], dates=["2023-06-14","2023-06-15","2023-06-16"],
                          reason="only after written rights review and documented filtered transfer; annual 2023 Parquet contains far more symbols/dates than the authorized pilot")))


if __name__ == "__main__":
    main()
