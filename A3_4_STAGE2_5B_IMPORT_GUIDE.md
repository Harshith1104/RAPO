# Offline manual import interface v1

Place original unopened/unmodified archives in `research_data/manual_nse_bhavcopy/` or the project root. Only legacy `cmDDMONYYYYbhav.csv.zip` and final `BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip` names are considered. Do not copy old outputs or source files into a fake official archive.

Alongside each ZIP, supply `<filename>.provenance.json` with truthful values:

```json
{
  "source_url": "https://nsearchives.nseindia.com/content/cm/<exact archive filename>",
  "download_date": "YYYY-MM-DD",
  "trading_session": "YYYY-MM-DD",
  "sha256": "<SHA256 of original ZIP>",
  "attestation": "downloaded_unmodified_from_official_nse",
  "attested_by": "<downloader>"
}
```

This is an EXAMPLE CONTRACT, not completed historical evidence. No sidecar is auto-generated with guessed provenance. A landing page alone is retained as user-stated origin but does not fill missing download fields. The importer is entirely offline; specification inspection is separate and bounded. Current versioned run is immutable after completion; new real evidence needs a new explicitly versioned run, not overwriting old results. CLI: `.venv/bin/python run_nse_manual_bhavcopy.py`. Completed runs only read existing state.

`ManualEvidenceStore(root, run_dir).load(symbol, session, 'official_daily_price_record')` revalidates file and metadata hashes and original CSV, then recalculates capability; no verified boolean bypass. Simulation/total-return/analytical-chain requests always fail. This run grants no capabilities. Missing source file, altered ZIP/sidecar or unsupported evidence fails closed. This is not security against an attacker replacing the whole local receipt/evidence store.

For the older pilot supply actual 2017–2023 bhavcopies, especially pre/post split and bonus sessions listed in Stage 2.5. More recent sessions can be inspected independently but cannot certify older prices. Never fabricate a missing row, adjust quantities based on price similarity, or infer eligibility/fillability from a daily OHLC.
