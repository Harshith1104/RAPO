# Separate exploratory capability policy v1

PROVISIONAL_VENDOR_HISTORICAL_PREDICTIVE_RESEARCH_NOT_INDEPENDENTLY_VERIFIED. No independently certified returns, trading fills, allocations, portfolio performance or alpha claims.

Capability name: `VENDOR_QUALIFIED_EXPLORATORY_RETURN`. Granted only because the frozen audit passed: True. This is not an alias or fallback for VERIFIED_ANALYTICAL_RETURN. No existing ingress, gate or certification manifest is edited.

ExploratoryStore loads only the new screened vendor return product. It checks the audit/output receipt, dataset/input-source hashes and end-date scope. Requests for independent return certification, execution_price, simulated_fill, certified_performance or portfolio_allocation are rejected. A changed source/receipt/dataset fails closed; local whole-store malicious replacement remains outside cryptographic authenticity claims. No synthetic or official-price rows are substituted into this return matrix.

Publication convention: after decision-close d use return/features through previous NSE session d−1; forecast one-session return at d+1. Earlier data are available for trailing 252-session calibration, with minimum 126 actual observations/completed labels. Missing latest signal stays missing. Precise historical daily publication/revision vintages remain UNVERIFIED: one-session delay is conservative research convention, not verified live receipt. Retrospective source-quality screening is a research conditioning assumption, not a deployable real-time integrity filter.

All forecasts, errors and IC results rely on VENDOR data and carry PROVISIONAL labels/capability/version. Independently verified adjusted-return observations remain ZERO. Official two-date price audits are referenced only for known unit issues. No executable price/fill/CAGR/net-Sharpe/backtest profit/certified alpha, no portfolio permissions and no HMM promotion. Stage2 Gate E FAIL remains unchanged.

Reproduction: `.venv/bin/python run_nse_exploratory.py --audit-only`; `.venv/bin/python run_nse_exploratory.py`. Completed studies return existing status, not rerun trials. Registry blocks partial-trial silent restarts. New data/policy/thresholds need a new output version, not edits to frozen results. Changes to the independent track would require separate evidence-based authorization; this capability cannot do so.
