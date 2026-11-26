# NSE Multi-Day Order/Trade Acceptance Criteria

These are precommitted import and research gates for any approved NSE CM files.
They reuse the existing A3.2 manifest/catalogue, checksum, reconstruction,
quarantine and execution-permission pipeline. They do not alter C++ matching or
historical replay behavior.

## Existing readiness baseline

The A2/A3.1/A3.2 review confirms that no new parser or matching-engine rewrite is
needed for acquisition. The current C++ pipeline already supports effective-date
schema selection, full/trimmed fixed-width layouts, plain/gzip streaming,
official-style MD5/size sidecars, SHA-256 provenance, deterministic stream merge,
fresh per-session books, durable checkpoints, non-destructive quarantine,
per-instrument anomaly counts and execution-permission filtering.

The only official file presently validated is NSE's one-day 2024-04-10 sample:
300,000 order and 300,000 trade records over 625 instrument-series. A3.2 classified
zero entries Qualified, 74 Partial and 551 Rejected. The all-instrument pass found
510,639 missing buy/sell trade references, 469 execution-quantity overruns and
527,101 crossed-book observations. The cleanest illustrative instrument had no
missing references but 81 locked observations and unknown session completeness.
This establishes parser/replay functionality, not multi-day research readiness,
and motivates the fail-closed criteria below.

## 1. Import checklist

### Authorization and isolation

- [ ] Written NSE/institutional approval identifies product, dates, segment,
  permitted users, processing location, output/export rules and retention.
- [ ] Agreement, undertaking and confidentiality terms are recorded outside the
  public repository; credentials are stored in an approved secret mechanism.
- [ ] Raw data is placed only in the ignored `hft_engine/data/raw/` hierarchy;
  the public sample and OHLCV `research_data/` remain separate.
- [ ] No file is emailed, mirrored, committed or redistributed outside the licence.

### Delivery inventory and integrity

- [ ] Expected 25-session calendar is confirmed against NSE, including holidays,
  auctions and special sessions.
- [ ] Every session has all order, trade and required index/master stream parts;
  numbered parts are contiguous and order/trade dates agree.
- [ ] Original filenames, paths, delivery timestamps, byte sizes, source and
  licence reference are recorded in the versioned A3.2 manifest.
- [ ] Official trigger/checksum and size metadata are verified before parsing.
- [ ] SHA-256 is computed for every immutable raw file; repeated content and
  changed files are detected across deliveries/sessions.
- [ ] Gzip integrity and decompression succeed; empty/truncated/unreadable files
  are quarantined non-destructively.

### Schema and reference data

- [ ] Schema is selected by effective date and record length and agrees with the
  applicable NSE specification; no fallback silently accepts unknown layouts.
- [ ] Symbol, series, ISIN, tick size, lot size, status, market phases and session
  times are available or explicitly marked unknown.
- [ ] All source timestamps, raw records, source file/stream and record numbers
  remain available for audit.

## 2. File/session hard gates

A session is **Rejected** if any condition holds:

- missing or extra unaccounted file part, checksum/size failure, parse failure,
  unknown schema, wrong date pairing, duplicate file content or unreadable data;
- timestamps outside the declared session without documented auction/special
  phase, or timestamp regression within a source stream;
- absence of opening-to-closing coverage where complete-session delivery was
  promised; or
- missing required master/reference data that makes price/quantity interpretation
  ambiguous.

Completeness must be evidenced by delivery inventory/control metadata and event
coverage—not inferred merely because a file exists. The current A3.2
`YYYYMMDD.complete` marker is permitted only after these checks pass.

## 3. Event-ordering checks

- Source-file order must be monotonic by raw exchange timestamp, allowing only
  documented equal-time records.
- The cross-stream merge remains deterministic and preserves file order.
- Every exact-time order/trade interleave is counted and marked ambiguous unless
  NSE supplies an authoritative common sequence.
- Any instrument-level timestamp regression is a hard failure.
- Market phase transitions must be legal and session dates must not leak state
  across days; each session starts from a fresh book.

**Qualification rule:** zero timestamp regressions. Ambiguous ties do not get
silently repaired; an instrument-session with any ambiguity is ineligible for
execution evaluation unless an authoritative sequencing rule resolves it.

## 4. Order/trade reconciliation

For each instrument-session, independently count source and applied events:

- adds, modifications, cancellations and trades;
- original, disclosed, remaining and executed quantities;
- referenced buy and sell order IDs;
- source versus reconstructed trade count, volume and notional/VWAP; and
- residual active orders at close.

Hard integrity requirements for **Qualified** status:

- duplicate active order IDs: **0**;
- missing modification references: **0**;
- missing cancellation references: **0**;
- missing buy trade references: **0**;
- missing sell trade references: **0**;
- side/instrument reference mismatches: **0**;
- executions exceeding recorded remainder: **0**;
- negative quantities: **0**;
- source/applied trade-count and executed-quantity difference: **0**.

Missing-reference rate is reported as both count and rate:

`missing referenced lifecycle operations / all referenced lifecycle operations`.

The qualification threshold is exactly **0%**. A nonzero rate is never imputed;
the affected instrument-session is Rejected for reconstruction and execution.

## 5. Book-state integrity

- No negative visible or total remaining quantity.
- Aggregate price-level quantity equals the sum of active constituent orders.
- Best bid/ask agrees with the reconstructed levels after every event.
- Tick and lot rules are effective-dated; violations are counted and investigated.
- Disclosed-quantity refreshes are explicitly inferred and flagged, never hidden.
- Non-resting market/conditional orders are retained for reconciliation but not
  treated as resting displayed liquidity.
- Locked and crossed states are reported by event and duration.

**Qualified descriptive research:** zero hard state-invariant failures. Locks or
crosses are not automatically corruption, but the session must document their
phase, duration and reconciliation. Persistent unexplained crossed state causes
rejection; any locked/crossed interval is excluded from clean-book metrics.

## 6. Multi-day consistency

- Exactly one fresh reconstruction per instrument-session; no overnight order
  state is carried unless NSE documentation explicitly requires it.
- All requested session dates appear; missing sessions remain explicit gaps.
- Symbol/series/ISIN changes and corporate/security-master changes are effective
  dated, not backfilled.
- Event counts, volume, prices, spreads and anomaly rates are compared across days
  to expose truncated or duplicated sessions; outliers are flagged, not deleted.
- At least **20 accepted sessions per requested instrument** are required before
  the panel is called multi-day research-ready. Fewer may validate engineering
  but cannot qualify the requested research panel.

## 7. Classification and execution eligibility

| Class | Meaning | Permitted use |
|---|---|---|
| Qualified | File hard gates pass; complete session; zero missing references/reconciliation failures; zero state invariant failures; uncertainty documented | Descriptive microstructure; execution evaluation only through the existing conservative gate |
| Partial | Parsable, bounded interval exists, but completeness or nonfatal book uncertainty remains | Diagnostics and clearly labelled descriptive examples only |
| Rejected | Integrity, completeness, schema, reference or reconciliation hard gate fails | Audit/catalogue only |

Execution-model eligibility is stricter than session qualification. The existing
A3.1 gate must additionally block non-regular phases, ambiguous interleaving,
empty one-sided books, locked/crossed books, insufficient visible depth and any
previously contaminated interval. A touch is not a fill; only observed eligible
trade flow may advance the conservative queue. No execution result may be called
realistic until at least 20 sessions for that symbol pass these gates.

## 8. Required acceptance outputs

- Versioned dataset manifest with source/licence reference and per-file hashes.
- Session/instrument catalogue with all requested metrics and classification.
- Missing/duplicate session and file-part report.
- Parse/schema/timestamp report.
- Order-lifecycle and trade-reconciliation report.
- Locked/crossed state and market-phase report.
- Qualified-universe table and explicit execution-permission field.
- Quarantine markers for every rejected file/session.
- Deterministic replay test showing identical catalogue counts and terminal book
  hash on a second run.

Only after these outputs pass may the data be considered acquired and qualified.
