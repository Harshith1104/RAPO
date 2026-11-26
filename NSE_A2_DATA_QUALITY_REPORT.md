# NSE Phase A2 — Data Quality Report

## Dataset

Official NSE CM sample, nominal session date 2024-04-10, downloaded 2026-10-20. The archive and schema provenance are documented in `NSE_A2_DATA_SOURCE_AND_LICENSE.md`.

The sample uses test-style instruments such as `b11NSETEST`; it is not presented as a historical observation for the initial research candidates.

## File-level validation

- ZIP successfully decompressed through the normal `unzip` utility.
- 300,000 order and 300,000 trade records parsed with exact fixed lengths.
- Order stream timestamp regressions: 0.
- Trade stream timestamp regressions: 0.
- Parsed schema: `nse-cm-full-pre-v1.13` (87/100 characters, excluding delimiter).
- No record truncation or numeric parsing failure occurred.
- Local SHA-256 hashes were recorded; no NSE companion trigger checksum was supplied with the public ZIP.

## Selected instrument: `b11NSETEST/EQ`

The selected reconstruction applied 234 events and reconciled 77 trades:

| Quality classification | Count |
|---|---:|
| Duplicate active order | 0 |
| Missing modification reference | 0 |
| Missing cancellation reference | 0 |
| Missing buy/sell trade reference | 0 |
| Execution exceeds remaining order | 0 |
| Side mismatch | 0 |
| Negative quantity | 0 |
| Crossed-book observation | 0 |
| Locked-book observation | 81 |
| Timestamp regression | 0 |
| Ambiguous exact-time interleave | 0 |

The lock count is event-observation based, not a count of distinct time intervals. It is retained as a warning. No official reference snapshots were available to establish whether those transient states reflect the sample generator, aggressive-order/trade separation, auction behavior, or a reconstruction limitation.

## Full-sample diagnostic replay

All 600,000 order/trade records were also applied across all sample instruments. This pass deliberately keeps anomalous events visible. Counts are event/reference observations and can repeat while a bad state persists:

| Quality classification | Count |
|---|---:|
| Duplicate active order | 180 |
| Missing modification reference | 0 |
| Missing cancellation reference | 0 |
| Missing buy order reference | 255,628 |
| Missing sell order reference | 255,011 |
| Execution exceeds recorded quantity | 469 |
| Crossed-book observation | 527,101 |
| Locked-book observation | 4,058 |
| Non-resting market order observed | 8,949 |
| Inferred disclosed refresh | 3,996 |
| Timestamp regression | 0 |
| Exact cross-source timestamp tie | 0 |

These results show that the public sample cannot support an exact all-instrument full-depth reconstruction under a simple passive merge. Inspection confirms that some trade order references do not appear in the supplied order sample. Crossed-state persistence also reflects aggressive/conditional order semantics and unavailable authoritative inter-file sequencing. The engine does not synthesize missing orders or silently delete the warnings.

The first 10,000 full-sample issue details are retained to bound memory; all issue counters continue beyond that cap. Outputs are in `hft_engine/results/nse_a2/sample_20240410_all_instruments/`.

## Internal consistency versus reference accuracy

Internal parser and invariant checks passed, and the selected test instrument has complete trade-reference reconciliation. This is not an external accuracy validation. NSE did not provide reference top-of-book snapshots, depth checksums, or an authoritative merged sequence with the sample. Therefore:

- no reconstruction accuracy percentage is reported;
- no full-depth exactness claim is made;
- locks/crosses are not automatically removed; and
- exported analytics carry uncertainty rather than being treated as pristine market truth.

## Recommended next data-validation step

Before Phase A3, obtain a subscribed full CM session with its trigger files and applicable security master, select one symbol/series with known tick rules, and compare reconstructed trade totals and periodic depth snapshots against an official or independently licensed reference. Preserve every split stream and trigger file from that session.
