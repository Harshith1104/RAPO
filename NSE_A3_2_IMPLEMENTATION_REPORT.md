# NSE A3.2 Implementation Report

Date: 2026-10-20  
Status: implemented; no data acquired or purchased

## Delivered system

`dataset/catalogue.*` adds a streaming, deterministic multi-session data
foundation without rewriting the A2 fixed-width parser.

- Recursive discovery of plain or gzip CM order/trade files.
- YYYYMMDD and DDMMYYYY filename-date recognition, with an explicit default date
  only for official placeholder sample names.
- Effective-date and first-record-length schema detection across full and
  trimmed layouts.
- Deterministic order/trade pairing and split-stream ordering.
- SHA-256 provenance plus optional MD5/SHA-256 sidecar verification.
- Duplicate-content detection within and across sessions.
- Durable path-plus-digest checkpoints, interruption recovery, repeat-run skip
  status, and changed-file incremental revalidation.
- Non-destructive quarantine JSON markers with retained errors and file
  provenance.
- Per-instrument/session reconstruction, A3.1 gate counts, qualification, and
  CSV/JSON/Markdown catalogue generation.
- Filters for symbol, series, date range, schema, and quality status.
- `QualifiedReplayPipeline`, which always forces execution permission and creates
  a fresh historical book per session. It supports one/many symbols and one/many
  dates and can feed the existing immutable observation interface.
- `nse_dataset_catalogue`, an Arch Linux CLI for ingestion, export, and optional
  qualified replay selection.

The runtime creates:

```text
hft_engine/data/
  raw/          # external authorized placement only; no automatic copy
  manifests/    # JSON manifest and durable checkpoint
  normalized/   # reserved; A2 normalization remains streaming
  quality/      # CSV, JSON, and Markdown catalogue
  quarantine/   # non-destructive audit markers
```

The entire `hft_engine/data/` tree was already Git-ignored. The system does not
copy or redistribute licensed raw files. `normalized/` is deliberately empty in
A3.2 because normalized events are streamed into reconstruction; creating a
second persistent copy could violate storage/licensing expectations.

## Manifest behavior

The versioned JSON manifest contains provider, exact product label, optional
licence ID, optional provenance, date, segment, optional symbol/series, schema,
paths, sizes, expected checksum or `null`, actual checksum, record counts,
processing status, quality status, optional completeness, and error/status
detail. Unavailable licence, expected-checksum, symbol, series, and completeness
metadata are not invented.

## Qualification and replay boundary

Qualification is independent of parsing. The replay loader takes catalogue
entries only when `execution_evaluation_permitted=true`, even if the caller asks
for a broader filter. Partial datasets can remain available to separate
descriptive tooling but cannot silently enter A3.1 execution simulation through
this pipeline.

Historical event files remain immutable. Each selected instrument-session is
reconstructed in a fresh `HistoricalMarketBook`; hypothetical strategies still
receive only const events and snapshots through the A3.1 interface.

## Real-data validation

The one official sample produced one manifest, 625 catalogue entries, 74 Partial
and 551 Rejected entries, and zero Qualified entries. No real multi-day file was
available. Multi-day behavior was validated only with clearly labeled synthetic
fixtures; this is not represented as historical NSE validation.

## Known limitations

- Session completeness requires explicit metadata (`YYYYMMDD.complete` marker in
  the CLI workflow); it is not guessed from the first/last event.
- Missing-session detection uses only caller-supplied `--expected-date` values;
  no exchange holiday calendar is fabricated.
- Effective tick/lot validation requires instrument rules not present in the
  sample.
- The filename convention/default date must be supplied for files whose provider
  names contain no date.
- The catalogue does not grant data rights; licence review remains external.
- Provider-specific containers beyond plain/gzip fixed-width CM files require a
  future adapter, not changes to the validated parser.

No alpha model, intraday HMM, strategy optimization, broker connectivity, live
trading, or website work was added.
