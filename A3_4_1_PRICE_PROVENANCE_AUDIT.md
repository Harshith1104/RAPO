# A3.4.1 executable-price provenance audit

Decision: **realistic historical execution BLOCKED**.

The qualified manifest and unchanged normalization pipeline were inspected.
`research_pipeline/adapters.py` copies supplier values into `raw_open`,
`raw_close`, and related fields. That preserves upstream values; it does not
establish that the upstream series contains contemporaneous exchange quotes.
The old A3.3 panel then mapped supplier OHLC to raw execution fields.

The audit classifies 168 OHLC series for all 42 instruments, using only the
qualified 2017-01-02 through 2025-12-31 interval. Sixteen instruments have
split-adjustment evidence; 26 remain unknown or mixed. Of 24 split metadata
events, 22 show price continuity supporting already adjusted OHLC. The other
events do not establish a verified raw-price convention. These are evidence
classifications, not an independent certification of every observation.

Known examples include TATASTEEL's 10:1 split in July 2022, NESTLEIND's 10:1
split in January 2024, and WIPRO's 2:1 event in December 2024. Continuity across
these events contradicts interpreting the entire supplier OHLC series as
unadjusted historical share prices without further evidence.

For each OHLC field the export records source ID, upstream catalogue checksum,
current normalized-file checksum, transformation evidence, date range, and
unresolved volume-unit convention. Vendor adjusted close remains a separately
identified adjusted return series; its precise dividend/total-return convention
has not been independently verified. Original upstream values, catalogue,
quality flags, and Parquet files remain unchanged.

No corporate-action factors were inverted. No price was reconstructed without
trusted historical quote evidence. No realistic execution ledger was generated.
`PriceEvidence.require_execution` accepts only verified exchange-traded prices
with matching dataset hash, symbol, effective session range, and session-share
units. Split-adjusted, dividend-adjusted, total-return, or unknown conventions
fail that gate. Synthetic prices require an explicit synthetic fixture flag.

Exports:

- `outputs/nse_a3_4_1/provenance/price_series_classification.csv`
- `outputs/nse_a3_4_1/provenance/split_evidence.csv`
- `outputs/nse_a3_4_1/provenance/execution_gate.json`

To unblock realistic historical simulation, obtain independently verified
historical OHLC/volume units and per-event corporate-action terms, then bind
that evidence to the exact dataset version and dates. No acquisition or
independent quote verification is claimed in this repair.
