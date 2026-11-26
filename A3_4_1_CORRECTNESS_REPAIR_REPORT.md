# A3.4.1 forensic correctness repair

Date: 2026-10-21. Engine: `nse-correctness-v2.0.0`.

## Outcome

The four original mechanical regressions now pass as ordinary tests. The full
Python suite passed **133 tests**, with **zero failures, skips, or expected
failures**. All five C++ Release preservation targets passed. No historical
strategy evaluation, model selection, or historical HMM fit was performed.

Historical executable-price provenance could not be established from the
available source. Version 2 therefore blocks realistic historical execution
for the affected data. This is an enforced restriction, not a claimed price
reconstruction. Stage 1 alpha research has not started.

## Failure-first evidence

Before repairs, the four Stage 0 tests were executed with `--runxfail`; all four
failed against the vulnerable implementation. Their original source is retained
inside `outputs/nse_a3_4_1/checkpoint/legacy_code_checkpoint.zip`. Exact failure
output is `checkpoint/original_failing_regressions.log`.

The original test names and behavioral requirements remain in the active suite.
They now exercise version 2's explicit session clock, terminal posterior,
read-only reporter, and missing-held-price policy. Their expected-failure
decorators were removed. Additional tests check the mechanisms in detail.

## Repairs

| Defect | Root cause | Version 2 behavior |
|---|---|---|
| Missing HMM observations | Transition inside the full-observation branch | Every admitted session consumes one transition after the first training observation; missing emissions propagate; partial observations use Gaussian marginal likelihoods |
| Refit initialization | Annual filter restarts at `startprob_` | Replay training observations under newly fitted parameters, obtain the terminal filtered posterior, then advance into evaluation without reusing the terminal observation |
| Report refresh | Reporting invoked the evaluation pipeline | Reporting reads saved artifacts and verifies checksums; missing artifacts fail; no model, signal, optimizer, or backtest calls |
| Execution-price provenance | Supplier-original values were called raw executable prices | Preserve values; classify transformation evidence; require dataset/session/unit-bound verification before execution |
| Missing held marks | Missing returns replaced with zero | Invalid/unavailable NAV fails by default; bounded stale marking is explicitly flagged; unsupported executions fail |

## Files

New implementation: `research/nse_alpha_repair/{filtering,reporting,provenance,
valuation,checkpoint,validation}.py`, its tests, and `run_nse_a3_4_1.py`.
Existing files intentionally changed: `run_nse_a3_3.py` and
`research/nse_alpha_lab/tests/test_stage0.py` only.

The normal A3.3 reporting CLI now routes to the corrected reporter. Its default
evaluation route is disabled. The original A3.3 library remains archived for
forensic reproduction and must not be used as the corrected engine.

## Immutability and validation

There was no Git repository. A versioned filesystem checkpoint was created
before existing-file changes: 361 files inventoried, source/report/config ZIP
recorded, prior failures saved. Post-validation checks found no unexpected
changes. All 69 files in the earlier A3.3 integrity inventory retain their
hashes. Phase 5/6 outputs, old configurations/results/reports, and C++ source,
fixtures, and non-build replay artifacts remain unchanged. Existing C++ build
products were not rebuilt; CTest's temporary execution logs are not historical
research evidence.

Machine-readable receipt:
`outputs/nse_a3_4_1/validation_summary.json`. Per-command logs and JUnit XML are
under its immutable validation-run directory. No performance improvement is
claimed. The 2024–2025 data remains previously exposed historical data.
