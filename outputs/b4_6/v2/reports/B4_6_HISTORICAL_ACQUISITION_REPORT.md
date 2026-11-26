# B4.6 — acquisition retained, qualification completed

Continuation version2. Reused all80 successful daily responses for40 stocks:7,920 distinct instrument/date bars,198 per stock,2026-01-02 through2026-10-22. Requested October23 remains missing for every stock. Both snapshots agree for all40 instruments; no source revision was detected. All7,920 records pass structural OHLC/volume checks and the existing two-observation completion policy.

**No market-data requests were repeated in this continuation.** The original private payloads, receipts and content-addressed manifests under `outputs/b4_6/v1` remain untouched. The old10-calendar-day B4.5 pilot was not a provider history limit. No data subscription, credential change or broker operation occurred.

New code reuses the existing importer/normalizer and frozen feature processor rather than creating another model or collector. New artifacts live under `outputs/b4_6/v2`. `qualified_evidence.json` and `qualified_manifest.json` are the final public projection/hash; earlier `public_evidence.json` is an initial audit projection, not the final interval-count projection.

The two requested special calendar facts and annual holiday circular were inspected directly in official PDFs through the web reader. Direct raw-PDF HTTP attempts timed out. Official receipts explicitly record **null PDF hashes**, reviewed structured facts and their own hashes. No downloaded PDF or original-publication-access timestamp was fabricated. See [calendar report](B4_6_CALENDAR_AND_SESSION_COVERAGE.md).

Read-only operation from project root:

```bash
.venv/bin/python -m research.qualification_b46 status
.venv/bin/python -m research.qualification_b46 verify
.venv/bin/python -m research.qualification_b46 instruments --symbol HDFCBANK
.venv/bin/python -m research.qualification_b46 preview
```

The acquisition CLI remains the earlier bounded operator job; do not rerun it merely to erase evidence failures. Audit generation uses exclusive outputs and intentionally refuses overwrite. Reproducing the audit requires a fresh versioned output destination, not deletion of previous receipts. Evidence retention is private research use; API access is not a redistribution license.
