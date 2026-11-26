# Version 2 correctness engine — A3.4.1

This version repairs mechanics without migrating the A3.3 archive or executing
new historical research. Use this package for future inference/accounting;
`research/nse_alpha` remains the legacy forensic implementation.

```bash
.venv/bin/python run_nse_a3_4_1.py audit-provenance
.venv/bin/python run_nse_a3_4_1.py report-legacy
.venv/bin/python run_nse_a3_4_1.py verify
.venv/bin/python -m research.nse_alpha_repair.validation
```

`filtering.py` requires an explicit admitted session clock, marginalizes partial
Gaussian emissions, and replays historical observations under a newly fitted
model before crossing a refit boundary. Training fits reject missing rows
instead of silently compressing time.

`valuation.py` tracks shares, cash, dividend receivables, actions, and explicit
valuation states. Unknown marks invalidate NAV by default. Executions require
matching verified price evidence. The existing NSE price source has not passed
that provenance gate; realistic historical executions remain blocked.

`reporting.py` records immutable evaluation receipts and creates stable reports
only from saved artifacts. No evaluator is called by a reporting command.
`checkpoint.py` and `validation.py` preserve and verify the old evidence.

See the eight `A3_4_1_*.md` reports for policies, test results, and remaining data
restrictions. Stage 1 alpha research has not started.
