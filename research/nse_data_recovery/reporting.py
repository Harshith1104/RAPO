"""Create new reports exclusively. Never regenerate archived research reports."""
import json
from pathlib import Path
import pandas as pd
from .discover import ROOT, OUT
from .controls import write_new
from .catalogue import HF, PRODUCT, RESEARCH, POLICY, sources


def table(headers, rows):
    return "| " + " | ".join(headers) + " |\n| " + " | ".join("---" for _ in headers) + " |\n" + "\n".join("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in r) + " |" for r in rows) + "\n"


def main():
    files = json.loads((OUT/"source_manifest.json").read_text())
    ext = json.loads((OUT/"external_tree_review.json").read_text())
    val = json.loads((OUT/"validation_receipt_final.json").read_text())
    rec = pd.read_csv(OUT/"price_reconciliation.csv")
    plan = pd.read_csv(OUT/"required_sessions.csv")
    receipts = json.loads((OUT/"download_receipts.json").read_text())["receipts"]
    total_bytes = sum(r.get("bytes", 0) for r in receipts if r["status"] == "ACQUIRED")
    reference = "outputs/nse_a3_5_data_recovery/v1/"
    footer = f"\nVersion: recovery-v1, reviewed 22 October 2026. Evidence and machine-readable outputs: `{reference}`. Existing research/capabilities are unchanged; no market-data model training, allocations, strategy evaluation or P&L was run. Local derived evidence is not approved for public raw-data redistribution.\n"
    bodies = {}
    bodies["FREE_SOURCE_DISCOVERY"] = """# A3.5 — bounded free-data discovery

Completed inventory, local validation and metadata discovery. No newly downloaded market-data session and no new freely usable, qualified multi-day NSE CM MBO source was verified. This is a bounded negative finding, not proof none exists.

Five local bhavcopy archives pass CRC, filename/header/date and five-stock EQ structural checks. Four are 2023 sessions; the fifth is 19-Oct-2026. Twenty 2023 observations were reconciled; five 2026 observations have no qualified vendor comparator. The two newly supplied June files do not have required provenance sidecars. Prior ten exact reference capabilities remain; no new certification is granted.

The consolidated inventory is `dataset_inventory.json`; original hashes are in `protected_before.json`. It covers vendor normalized files, corporate actions, exploratory returns, official ZIPs, C++ catalogue, strict return manifest and loader pointers. Raw vendor/archived-result hashes remain in the protected inventory and existing download receipt. Vendor history extends beyond the qualified 2017–2025 loader window; file coverage is not research permission.

## Source comparison

""" + table(["Source", "Class / status", "Market rows inspected", "Permission / blocker"], [
        [r["provider"], r["data_class"]+"; "+r["category"], str(r["rows_inspected"])+( " (prior audit reused)" if r["id"]=="nse_mbo_sample" else ""), r["blocker"]] for r in sources()]) + f"""
The full matrix, including URLs, dates, authentication, origin, licence, Python/C++ compatibility and certification, is `source_registry.json` / `orderbook_source_matrix.csv`.

Locally captured metadata/documentation: {len(receipts)} successful captures, {total_bytes:,} bytes; no external market file acquired. Git status was attempted before modifications and returned 'not a git repository'. A hash baseline substitutes for Git, not for licensing or authenticity.

Priority: supply source-bound provenance for June14/16, complete the official interval action/identity review, then pursue the faculty enquiry already sent. Metadata-only sources stay blocked pending rights review. No paid purchase, contact, credential request or collector activation occurred.
"""
    bodies["OFFICIAL_NSE_PRICE_RECOVERY"] = """# A3.5 — official daily-price recovery

## Security-wise archive

The current [NSE interface](https://www.nseindia.com/report-detail/eq_security) exposes Type, Symbol and Series, 1Y/5Y/Custom selectors and CSV download. This establishes a browser route, NOT successful annual export or a verified maximum range. No static export URL was exposed in the accessible rendered page, so no hidden API, session/cookie workaround or blind download request was attempted. Actual CSV headers, ISIN availability, units and annual row counts remain unverified; zero security-wise rows acquired.

Manual procedure: open that page in an ordinary browser; select equity/security, then RELIANCE and EQ; choose Custom 01-Jan-2023–31-Dec-2023 and Download CSV. If the UI rejects that range, retain the exact error and use only its allowed subranges; never assume a one-year limit. Initial NEW-source pilot is RELIANCE/HDFCBANK/TCS and 14–16 June only; a full-year five-symbol export is a later expansion, not authorized by the three-symbol/three-date pilot. Preserve original CSV and the actual download URL, date and hash. Do not edit headers or fill gaps. Inspect actual date/symbol/series/ISIN and INR/share conventions before adding a CSV adapter; do not feed it into the order-event parser. Broader annual exports need a separately recorded scope review.

For bhavcopies use [NSE All Reports](https://www.nseindia.com/all-reports#cr_equity_archives), select the exact date, Capital Market legacy bhavcopy for 2023, and retain the ZIP unchanged. The [official historical reports index](https://www.nseindia.com/static/resources/historical-reports-capital-market-daily-monthly-archives) links security-wise and daily archives. Known inaccessible legacy archive endpoints were not retried.

## Actual local evidence

""" + table(["Session", "ZIP", "CSV rows / pilot rows", "SHA-256", "Origin accepted by existing gate"], [
        [f["session"], Path(f["path"]).name, f'{f["file_rows"]} / {f["pilot_rows"]}', f["sha256"], f["provenance"]["accepted"]] for f in files]) + """
Internal filenames and complete actual headers are recorded in `file_manifest.json`. The legacy CSVs have SYMBOL/SERIES/ISIN, OHLC, TOTTRDQTY, TOTALTRADES and TIMESTAMP (including the permitted trailing empty column). Volume is traded shares; prices are exchange quote INR per share, not adjustment factors. UDiFF uses TradDt/BizDt, TckrSymb/SctySrs, ISIN, OpnPric/HghPric/LwPric/ClsPric, TtlTradgVol and instrument/session fields. Only the existing tested UDiFF subset is claimed, not a fresh full-workbook specification certification.

All 13,380 CSV rows received layout/date reading; detailed OHLC/quantity/identity validation covers only the 25 selected EQ rows. CRC/schema success does not authenticate download origin. January16/June15 retain their existing hash-bound, user-identified official-origin scope, not a newly authenticated retrieval. June14/16 have no sidecars. Download dates remain unknown. File birth/mtime are in `stat_timestamps.txt`, never substituted for independent download evidence. Original ZIP bytes were not copied or rewritten.

If security-wise exports become available, compare exact OHLC/volume against these files and resolve duplicates atomically. Both are exchange-origin representations, not independent price-generating sources. No whole-history or executable-fill certification follows.
"""
    bodies["TEJHQ_DATA_PILOT"] = f"""# A3.5 — TejHQ metadata pilot; market-data pilot blocked

[Dataset]({HF}); [pipeline](https://github.com/tejhq/tej-bazaar). Captured Hub revision `{ext['hf_revision']}`, last modified `{ext['hf_last_modified']}`. Tree contains **{ext['parquet_count']} actual Parquet paths totaling {ext['parquet_total_bytes']:,} bytes**. NSE raw annual paths run 2010–2026; these are file/year claims, not independently checked daily coverage. Full enumeration/object identifiers and advertised sizes: `external_tree_review.json`. Raw 2023 file is 13,504,094 bytes; its advertised LFS SHA is `b83d4a68ea1a8a8e5a277fccb5802c2535371c903a7dbc88bf6f0054c2f5e887`, NOT a locally verified download checksum. The full tree exceeds 1 GB; no bulk clone/download occurred.

Pipeline tree `{ext['tej_code']['tree_revision']}` is pinned; inert source text and licences were reviewed, never executed. Focused review covered legacy/modern parsing, factors, backward adjustment, identity chaining and calendar. Rights/demergers/mergers/unknown actions default to factor 1; missing inputs can also pass through. Symbol/ISIN chaining uses a 30-day heuristic. NSE calendar maps to XBOM, which still needs exact NSE/special-session reconciliation. These are scientific audit flags, not proof of erroneous particular rows. Dividend backward factors are not by themselves certified entitlement/reinvestment returns; current historical files can include later information.

Publisher's MIT/redistribution assertions do not independently establish exchange permission. [NSE usage policy]({POLICY}) must be reconciled with the claimed downstream rights. Acquisition stopped at metadata. Actual pilot market files/rows/dates inspected: **0 / 0 / 0**; no official-price reconciliation or adjustment-factor certification claimed.

Pending permitted pilot: RELIANCE/HDFCBANK/TCS, 14/15/16-Jun-2023, at a pinned revision using documented filtered access. Do not download an annual rollup as though it were a three-date/three-symbol pilot. ICICIBANK/INFY, a corporate-action window and recent 2026 observations are deferred to a separately reviewed expansion. Need source-chain rights evidence first; do not infer authority from matching prices or a public URL. Actual history/update continuity remains unverified beyond captured metadata; the commit-history web page was inaccessible and was not retried.
"""
    bodies["FULL_ORDERBOOK_SOURCE_AUDIT"] = f"""# A3.5 — full MBO source audit

No new free, qualified multi-day NSE India CM order-event dataset verified. Full MBO requires genuine individual order references, add/modify/cancel/execution lifecycle, stable sequence/order rules, trade links and reconstructable resting quantities. Aggregated quotes, 'tick' labels and OHLCV cannot substitute.

The current [NSE product page]({PRODUCT}) still links the v1.19 technical specification and the known CM sample. Separate historical trade-only and F&O/CD samples are not additional CM MBO evidence. The linked CM sample and trade-only ZIP each failed one ordinary browsing-tool open; no repeat acquisition or freshness/hash claim followed. Specification link: [v1.19](https://nsearchives.nseindia.com//web/mediaattachment/2026-09/NSE_Hist_Order_Trade_Data_1.19_20260902144045.pdf). No evidence of a changed parser requirement was found; existing C++ behavior was untouched.

Previously audited sample: 2024-04-10, 300,000 orders and 300,000 trades; 625 instrument-series catalogue entries; zero Qualified, 74 Partial and 551 Rejected. Original ZIP hash `0469792bafa2320814edc526cfb2af50e7144d80c294a535666376b0d647bdb4` is a prior local provenance hash, not an exchange-published checksum or a new retrieval. Layout full-pre-v1.13, 87/100 characters before line endings; not current full/trimmed schemas. Raw sample resides outside project source control per prior reports; current file availability is not presumed.

Reconstruction remains limited by missing references, quantity anomalies, crossed/locked books and unknown full-session coverage. Production SFTP/online access is a subscription/undertaking route, not a free acquired history. Existing parser/catalogue/replay tests remain the authoritative lifecycle checks; no new partial sample was promoted.

The bounded academic search covered Zenodo, Mendeley Data, Figshare, Harvard Dataverse, Kaggle, Hugging Face, institutional holdings and paper availability statements. No candidate passed actual-file + Indian NSE CM + lifecycle + permission checks. This is non-exhaustive. A [published study](https://doi.org/10.1002/fut.22073) identifies its NSE order-level data as not publicly available. [Another study](https://www.sciencedirect.com/science/article/abs/pii/S1049007817303147) describes April–July2015 orders/trades but no verified public licensed dataset was obtained. A [2014–18 study](https://www.sciencedirect.com/science/article/pii/S1544612319305331) uses sparse snapshots plus transactions, not necessarily MBO. Publications/marketing are not downloads. Zenodo search also returned a derivative-market paper PDF, not an event dataset. No suitable inspectable CM MBO files were found on Mendeley/Figshare/Harvard in this search. Foreign NSE acronyms, NASDAQ/LOBSTER/Nordic and synthetic data are excluded from Indian empirical evidence. See `academic_search_evidence.json` and the source matrix.
"""
    bodies["TICK_AND_DEPTH_DATA_AUDIT"] = """# A3.5 — tick/depth classification and prospective collector design

Classes: (1) order-level MBO; (2) price-aggregated MBP; (3) true trade prints; (4) intraday bars; (5) daily bars. LTP updates may repeat a trade; they are not necessarily every exchange execution.

[ShabbirHasan1/NSE-Data](https://github.com/ShabbirHasan1/NSE-Data): tree has 2,372 files, 2,369 CSV paths, not truncated; last push 13-Jun-2021, so 'daily upload' README language is not evidence of current updates. Filename folders indicate March–June2021 and README claims minute data2017–2020; row timestamps and continuity were NOT inspected. README names Alice Blue capture and a Kaggle minute source; GPL-3.0 does not establish exchange/broker retention/redistribution authority. Metadata only; precise LTP-vs-depth schema remains unverified, no MBO evidence.

[TickBytes](https://github.com/QuantDev-stack/TickBytes): 54 actual CSV sample paths (18 each tick/1sec/1min), six index underlyings with spot/FUT/OPT, NSE NFO and BSE BFO. Documentation describes bid_px/bid_qty and ask_px/ask_qty levels1–5; no exchange order-ID/lifecycle fields. Classify documented derivatives ticks as MBP5/LTP, not MBO; bars stay bars, index spot is not a CM equity. '50-row samples' is a publisher claim, not actual counted rows. Underlying permissions remain unverified, therefore zero sample market rows downloaded and actual sessions/counts unknown. MIT code label and paid packages do not resolve this. No subscription/contact occurred.

[Upstox V3 documentation](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/) describes authenticated protobuf streams: full=5 price levels; full_d30=30. Normal limits:2 connections, full2000 individual/1500 combined keys; Plus table:5 connections and D30 individual50/combined1500. [Current Plus page](https://upstox.com/plus/) places API Depth30 under Plus, while API marketing says free: do not assume unconditional free D30 or target cash-equity eligibility. Retention and non-display/research rights remain unresolved. No credentials requested, no connection made.

Future collector design ONLY: after entitlement/permission review, map dated NSE_EQ instrument key/ISIN/symbol/series; store exchange event, last-trade, UTC receipt and monotonic local timestamps separately. Start from full snapshot; validate sorted bid/ask levels, quantities, spread and market phase. Record heartbeat, local sequence and connection IDs (never mislabel them exchange sequence); after reconnect mark a gap and await a fresh snapshot. Reset by official session/auction phase; never carry stale levels across sessions. If no exchange sequence exists, losslessness cannot be proved. Partition daily; write atomic hashed segments with rights/provenance receipts, expiry/deletion policy and token-free logs. Explicit approval required before recording or increasing storage. This design cannot recover actual exchange queue priority from MBP.

New synthetic tests cover classification and snapshot ordering, nonnegative finite levels, spread, timezone/session, monotonicity, session resets, reconnect and sequence gaps. No real depth feed was qualified. No unauthorized schema-row inspection was used to fill unknown fields.
"""
    bodies["ACADEMIC_ACCESS_OPTIONS"] = f"""# A3.5 — academic access follow-up

The enquiry was already sent by the user; no duplicate email/contact/application was sent here. Existing `NSE_ACADEMIC_DATA_REQUEST.md`, `NSE_RESEARCH_PROPOSAL.md`, `NSE_DATA_ACCESS_OPTIONS.md` and `NSE_MULTI_DAY_ACCEPTANCE_CRITERIA.md` remain byte-identical.

[NSE research page]({RESEARCH}) retains the Data Seeking Request route, Research Initiative2.0 and approval-based Data Room. These are not automatic free data entitlements. RI short/long proposals need institutional bona fide documents, credentials/CVs and an originality undertaking; NDR is time-bound and referee-approved. Any concession/grant is discretionary, not obtained.

[IIMA library](https://library.iima.ac.in/a-to-z-databases/N.html) explicitly lists restricted CM orders2019–2020 and CM/FAO trades2022. This verifies a holding, not the applicant's access, complete sessions, raw export rights or permissions to copy to this project. Its broader historical-trade product also lists sparse order-book snapshots, which are not full event history. Applicant institution is unknown; equivalent local library holdings remain unverified.

Faculty follow-up checklist:

1. Retain original enquiry/receipt and follow up in the same thread with a supervisor; do not duplicate submissions automatically.
2. Confirm 20–30 complete CM sessions/up to five EQ instruments, all streams/parts, order adds/modifies/cancels and executions, security masters, exact schemas, checksums and holidays/session boundaries.
3. Ask whether existing C++20 replay can run inside NDR and whether derived quality diagnostics may leave; request written users, workspace, retention/deletion and publication rules.
4. Ask the institution's librarian about licensed NSE order data, not just prices/terminal access. Confirm named-user eligibility before any file transfer.
5. Obtain written fee/concession and scope terms without committing to payment. Do not assume a public listing or approved proposal authorizes redistribution.

Stop these acquisition routes until faculty/institution/NSE approval. No grant, waiver, library login or historical order dataset was acquired.
"""
    bodies["SOURCE_LICENSE_MATRIX"] = f"""# A3.5 — source/licence matrix

This is conservative data governance, not legal advice. [NSE copyright](https://www.nseindia.com/static/nse-copyright) permits accurate, attributed personal/noncommercial/educational downloads, but does not grant general onward redistribution. [NSE market-data policy]({POLICY}) controls product/subscriber use through relevant agreements. Public downloadability alone proves neither completeness nor sublicensing rights.

""" + table(["Source", "Code/card label", "Market-data decision"], [
        ["NSE local originals", "NSE copyright; retain attribution", "Local inspection; prior exact reference scope only; no public raw republishing"],
        ["TejHQ", "MIT; publisher claims redistribution", "Underlying NSE/BSE authority not verified; metadata only"],
        ["Shabbir NSE-Data", "GPL-3.0", "Alice Blue/NSE recording and redistribution terms unverified; metadata only"],
        ["TickBytes", "MIT", "Exchange/broker permissions unverified; docs only, no sample download"],
        ["Upstox", "Authenticated API/Plus entitlement", "Retention, non-display, cash eligibility and sharing unresolved; no recording"],
        ["NSE production MBO", "Historical agreement/undertaking", "Paid/approved channel only; no purchase"],
        ["NSE academic / IIMA", "Approval/institutional terms", "No applicant entitlement inferred; no raw transfer"],
        ["Existing aswinv90 snapshot", "Noncommercial research/personal-use licence retained", "Existing exploratory gates only; not independent NSE return certification"],
        ["Other HF/Kaggle candidates", "HF MIT label / Kaggle unverified", "No upstream-rights proof; no downloads"],
    ]) + "\nNo source in this phase gained raw redistribution permission. Code/documentation snapshots retain original licence notices. Exact URLs, authentication, costs, source chains and blockers are in `source_registry.json`; use that versioned review before any further acquisition.\n"
    bodies["PROVENANCE_AND_RECONCILIATION"] = """# A3.5 — provenance and reconciliation

`file_manifest.json` binds original archive/member SHA256, actual header/session, price schema, IDs, origin proof, filesystem timestamps, unknown retrieval dates and downstream permissions. `price_reconciliation.csv` has exact OHLC/volume comparison and vendor-file hashes; `price_identity_action_review.csv` adds trade counts where available, raw-alias/adjusted-reference diagnostics, action metadata hashes and availability limitations. No price normalization or inverse corporate-action reconstruction was performed.

Four 2023 sessions × five EQ stocks =20 comparisons:12 match all OHLC within existing INR0.011 tolerance and volume exactly to <0.5 share;8 differ (HDFCBANK/RELIANCE). Original source numbers are retained; float32 vendor representation is not rounded into source prices. The2026 sample has five NO_QUALIFIED_VENDOR_ROW records, not failed price matches.

""" + table(["Session", "Symbol", "NSE close", "Vendor close", "Vendor / NSE OHLC scale", "Vendor / NSE volume"], [
        [r.date, r.symbol, f"{r.nse_close:.2f}", f"{r.vendor_close:.6f}", f"{r.vendor_price_ratio:.8f}", f"{r.vendor_volume_ratio:.8f}"]
        for r in rec.itertuples() if r.date in {"2023-06-14","2023-06-15","2023-06-16"}]) + """
For all20 comparable observations, vendor raw_OHLC aliases equal base OHLC. Thus HDFCBANK and RELIANCE 'raw' labels cannot mean authentic exchange-traded historical units at these dates. HDFCBANK price≈0.5 and volume≈2; RELIANCE price≈0.4615 and volume≈2.16685. This corroborates prior samples, not all years or return correctness.

Existing official evidence includes [HDFCBANK bonus circular](https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf), [RELIANCE bonus circular](https://nsearchives.nseindia.com/content/circulars/FAOP64621.pdf) and [20-Jul-2023 demerger communication](https://www.nseindia.com/static/resources/nse-corporate-adjustment-for-reliance-Industries-Ltd-in-nifty-indices). These support mechanisms, not the complete vendor numerical transformation chain. F&O effective dates must not be substituted for cash record/allotment dates. RELIANCE's residual factor is unresolved. Prior evidence references/hashes are retained in `action_evidence_pointer.json`.

Two adjacent June intervals provide ten potential stock return observations, but none is certified: new endpoints lack source-bound sidecars and all intervals lack complete independent action/identity review. The vendor master flags TCS INR24 dividend on15-Jun; [issuer dividend table](https://www.tcs.com/investor-relations/stock-information) supports the declared amount/record/payment facts but does not alone establish a complete ex-date chain. Never assume absence of an event from a vendor list proves no action.

Exchange unadjusted prices, split/bonus-adjusted price returns, dividend entitlement total returns and vendor-adjusted references remain separate. Certified bridge formula is (m×P1)/P0−1 for price returns, (m×P1+d)/P0−1 for entitlement returns; neither assumes reinvestment or paid cash. No unsupported numeric return was exported. Historical publication times are unknown; next-session-close delay is a conservative convention, not independently proven vintage availability. Retrospectively read2024/25 action facts are audit evidence, not2023 features.

Reuse `RecoveryStore` on this version: old accepted exact rows load, new unproven rows reject, every non-reference capability rejects. The new panel logically quarantines unaccepted rows using a false reference-verification flag. No old gate, manifest or dataset was edited.
"""
    bodies["DATA_COVERAGE_REPORT"] = """# A3.5 — actual coverage and missing evidence

Network-acquired market sessions/files:0/0. Previously unimported local2023 archives audited now:2 (June14/16), both structurally valid but provenance-pending. Existing archives rechecked:3 (January16, June15 and2026 UDiFF). Rejected local ZIP integrity/schema files:0. Newly certified reference or analytical-return observations:0. Prior accepted reference observations retained:10; structurally inspected five-stock rows:25.

Real local2023 coverage is four sessions, not a continuous2017–2023 dataset. Of the canonical1,731 sessions2017–2023,1,727 still lack local original bhavcopy archives in this intake. This does not count annual files advertised elsewhere as locally recovered. Three June sessions supply two adjacent endpoint pairs, still zero certified returns.

The16-session June8–30 verification pilot now has3 local archives (one accepted prior origin/two pending) and13 missing originals:

""" + table(["Session", "Archive", "Status"], [[r.session,r.filename,r.status] for r in plan.itertuples()]) + """
Exact candidate official URLs appear in `required_sessions.csv`; accessibility is not asserted. June28 is trading, June29 the revised holiday, supported by the existing [CMPT57296 review](https://nsearchives.nseindia.com/content/circulars/CMPT57296.pdf). Weekday-only date generation is not used.

The separate Stage2.5D16-date acquisition plan remains immutable; June14/16 were not selected in that old plan, so they do not close its14 missing selected dates. Broader acquisition is not authorized by this pilot. All16 June archives could produce at most15 returns/name, below the unchanged126-observation minimum and model-specific warm-up/availability needs. No historical forecast evaluation is unlocked.

Other sources:TejHQ86 Parquet files are metadata-confirmed, daily row coverage unverified; Shabbir/TickBytes actual row counts/sessions unknown because acquisition stopped for rights; Upstox has no recorded observations. Existing40-stock exploratory vendor data and NIFTY/VIX remain separate, lower-trust products. No newly verified free MBP, trade-print or intraday dataset was admitted. C++ remains at zero qualified order-event sessions.
"""
    bodies["FUTURE_HOLDOUT_PLAN"] = """# A3.5 — future holdout and exposure plan; not an evaluation

2024–2025 is already exposed and cannot be relabelled a fresh holdout. At minimum2026 exposure includes the vendor snapshot/source metadata,19-Oct-2026 bhavcopy and five prices inspected previously and here, plus any source previews read during discovery. The exact complete exposure history is not known; treat any unlogged historical2026 interval as potentially exposed, not pristine.

Before new evaluation, create an append-only exposure ledger with UTC timestamp, actor, exact source/hash, date/instrument coverage, price/label/metric viewed, purpose and contamination assessment. Inventory all earlier2026 reports and calendar anomalies; independently reconcile candidate prices, identities/actions and actual NSE holidays/special sessions. Reject invalid dates and resolve rights and publication vintages before modeling. New metadata discovery here is not an independent numerical holdout.

Freeze code/configuration/universe/estimators/feature timing/missingness rules/horizons/metrics, experiment-count/multiple-testing policy, minimum sample and stopping criteria with hashes BEFORE a prospective start is chosen. Use the first official session after a later completed freeze, not a retrospectively convenient2026 date. No future start is claimed frozen now.

Only after authorization, record forward signals and input hashes with trusted UTC receipts before outcome availability, never overwrite past signals, and separate collector/operator from a read-only evaluator. Evaluate once at predefined sample sizes; report gaps and all failures. No future evaluation or signal recording started in this phase. Daily price certification will still not authorize fills or performance claims; a separate executable-data gate remains necessary.
"""
    bodies["ACQUISITION_TEST_REPORT"] = f"""# A3.5 — actual validation results

Full Python suite: **400 passed,30 warnings**,22.56s; exit0. This includes37 new recovery tests, preserving all prior363. Warnings are existing hmmlearn/NumPy deprecations from synthetic regression tests; no historical/production model refit occurred. C++ Release build:exit0; CTest: **5/5 passed**, exit0. Commands/timestamps and hashed final logs: `validation_receipt_final.json`, `python_tests_final.log`, `cpp_build_final.log`, `cpp_tests_final.log`. The earlier399-test validation receipt is retained separately, not overwritten.

Protected preservation: **{val['preservation']['unchanged']} / {val['preservation']['protected_files']} files unchanged**, zero missing/changed. Inventory includes all old report/data/source files and user ZIPs, excludes build/cache/dependency directories. Two new phase-owned bootstrap files were present at snapshot capture and explicitly excluded from the prior-artifact count; no prior artifacts were excluded under that rule. Git status128 (no Git repository) is recorded. Final package seal rechecks preservation after reporting.

Tests cover source-host/protocol/credential safety, unknown permissions, known inaccessible routes, byte ceilings, dry-run/no network, whole-manifest validation before writes, per-source combined pilot scope, exclusive publication, exact-hash resume, duplicate conflicts, truncation/oversize/checksum interruption, and restarting stale .part bytes safely. Metadata cannot be used to relabel .csv/.parquet/.zip/.gz downloads. 'Resume' means validated complete-file reuse or restart-from-zero, NOT unvalidated HTTP Range append. Initial validation utility checks do not constitute an authorized live collector or production downloader security certification.

Depth synthetic tests cover MBP-not-MBO classification, trade/bar classes, real lifecycle candidate evidence, level sorting/finite positive prices/nonnegative quantities, spread, identity/timezones, monotonicity, reconnection/sequence gaps, session resets and rollback. Existing C++ tests cover actual matching and NSE lifecycle/reference/quantity reconstruction invariants. No real new feed was used for these synthetic tests.

Data adversaries cover old archive hashes, missing new source provenance, unsupported certification, adjusted raw-label discrepancies, EQ/ISIN and missing canonical sessions, June28/29 holiday exception, publication delay and atomic duplicate conflicts. All prior tests for archive traversal/corruption/schema/calendar/actions/gates remain in the full suite. Two additional real-loader smoke checks passed: old exact reference loads; new unproven row rejects (`loader_smoke_checks.json`).

Reproduce read-only: `.venv/bin/python -m pytest -q`; `cmake --build hft_engine/build-release -j2`; `ctest --test-dir hft_engine/build-release --output-on-failure`. Existing tests may fit synthetic fixture models; no market research runner is called. Verify all archived bytes using `package_completion_receipt.json` and `protected_before.json`. Offline audit can be regenerated only into a NEW directory via `local_audit(root, new_out)`; existing paths reject overwrite. Do not rerun old experiment/report generators. New acquisition CLI defaults to dry-run: `.venv/bin/python -m research.nse_data_recovery.runner --manifest outputs/nse_a3_5_data_recovery/v1/acquisition_plan.json --destination /path/to/reviewed/new-intake`. Current plan has zero authorized transfers. New requests require explicit reviewed public-use permissions, exact paths, quotas and, for market data, rights evidence plus pinned expected hashes. Requests over the built-in20MB/file100MB/batch caps fail; larger scope requires a separately reviewed implementation and user approval before1GB/source or3GB total. These stricter caps intentionally provide no override here.

No new report depended on a strategy/backtest run. An initial supplementary diagnostic script encountered an adjusted-column naming error before writing output; it was corrected to the existing adjusted_close schema and then executed successfully. No archived data was changed.
"""
    bodies["RECOVERY_GATE_DECISION"] = """# A3.5 — final recovery gate: STOP

Acquisition/readiness audit complete; no historical execution or certified analytical-return promotion.

""" + table(["Gate", "Decision"], [
        ["Source validity / rights", "PARTIAL: prior exact official attribution retained; new June sidecars absent; third-party/broker rights unresolved"],
        ["Archive integrity", "PASS for5 local archives and25 pilot rows; not a full-market price-quality certification"],
        ["Exact price provenance", "10 existing references retained;0 new certified rows;20 vendor comparisons"],
        ["Adjusted / total returns", "BLOCKED:0 independently certified;10 adjacent candidates still missing evidence"],
        ["Free full MBO", "NOT FOUND/QUALIFIED in bounded search;0 qualified sessions"],
        ["Fresh out-of-sample", "NOT ESTABLISHED; exposure ledger and prospective freeze required"],
        ["Execution / performance", "BLOCKED unchanged; no fills, backtests, P&L or portfolio permission"],
        ["Preservation / validation", "400 Python tests,5 C++ targets passed;925 protected files unchanged"],
    ]) + """
User actions needed, in priority order:

1. For `cm14JUN2023bhav.csv.zip` and `cm16JUN2023bhav.csv.zip`, supply truthful exact archive source URL, actual download date and downloader/unmodified-official-origin attestation bound to the recorded SHA256/trading session through the existing `.provenance.json` schema. Do not infer download time from file timestamps. A generic page/source assertion is retained but does not satisfy the unchanged gate.
2. Supply complete independent official action/identity interval evidence for all five names, including the TCS dividend effective/ex-date and entitlement. Both endpoint validity and absence/presence of relevant actions must be reviewed; stable ISIN alone is insufficient. Then only those exact supported pairs can be considered.
3. Acquire the13 missing June pilot archives via the documented ordinary browser route, if accessible and permitted. The16-session pilot still cannot meet126-observation model minimums.
4. Faculty should follow up the existing NSE enquiry and confirm licensed library/NDR eligibility and precise use/retention/export terms. Do not send a duplicate enquiry automatically.
5. Obtain an adequately documented underlying-data rights chain before TejHQ/Shabbir/TickBytes market downloads; confirm Upstox entitlement/retention before any future recording. Paid packages are not authorized.

No new free market files downloaded; two newly available local sessions inspected, not newly authenticated downloads. Lower-trust exploratory capability is unchanged, not an independent certification. No entire2017–2023 data series is certified by the four observed dates. Archived HMM negative findings and all simulation gates stand. Stop here; no covariance/HMM-MVO/website/live-broker work.
"""
    for stem, body in bodies.items():
        name = "A3_5_" + stem + ".md"
        write_new(ROOT/name, (body + footer).encode())
    print("Created", len(bodies), "new reports")


if __name__ == "__main__":
    main()
