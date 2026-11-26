# B4.4 — forensic audit: mixed findings, not a global rejection

**Verdict F: MIXED FINDINGS**, predominantly underpowered/incomplete predictive evidence (C), with one confirmed reporting denominator defect. No material rank/label/model-reload defect overturned prior findings. Positive statistics, engineering tests, portfolio evidence and deployment permission are different claims.

| Question | Audited outcome |
|---|---|
| Engineering correctness | PARTIALLY VERIFIED: IC, labels, saved preprocessing/predictions, HMM filtering/mixtures and target risk reproduce; one reporting count corrected in a new projection; publication vintage unverified |
| Predictive usefulness | WEAK/EXPLORATORY: Ridge positive on average and above XGB, but not consistently above zero across years |
| Statistical credibility | Dependent short development sample; Ridge absolute HAC p=.07786, Ridge−XGB p=.05958; neither establishes confirmatory usefulness |
| Financial implementability | NOT ESTIMABLE under existing action/unit/identity qualifications |
| Trading eligibility | RESEARCH ONLY; no current qualified inference/freeze chain, no activation |

The independent auditor is [audit.py](research/forensic_b44/audit.py). It never calls production rank-IC code and never fits a historical alpha model. It verifies all122 B4.3 sealed artifacts before work, reloads saved XGB models, reconstructs saved Ridge inference directly from coefficient/imputation/scaling arrays, and independently multiplies20 future daily intervals. [Inputs/provenance](outputs/b4_4/v1/before.json), [protocol](outputs/b4_4/v1/audit_protocol.json), [independent metrics](outputs/b4_4/v1/independent_ic.csv).

XGB IC=.0157487456627259 and Ridge=.0495663359691228 reproduce. Maximum date-level discrepancy2.23e−16; label discrepancy1.06e−15. RAMA-X per-date saved errors reproduce no-HMM MSE.000212511829055966 versus full HMM.000212512142360927. That last check is aggregation of saved date errors, not independent reconstruction of every RAMA-X stock forecast.

Confirmed defect: `research/rama_rank/risk.py:main` attaches `len(common)` to every summary row even though uncertainty-sensitivity success dates are a strict subset. Reported22 versus actual13 within the22-date common set. [Before/after](outputs/b4_4/v1/confirmed_defects.json), [corrected projection](outputs/b4_4/v1/allocation_summary_corrected.csv). Saved weights, IC, covariance losses and gate decisions do not change. A minimal regression genuinely fails with the old algorithm and passes with `governance.corrected_counts`; original archives remain intact. The archived producer and old UI still contain the old count; the audit correction is versioned, not silently substituted into that sealed evidence.

No token read/print, account modification, broker order, new historical fit, HMM architecture, strategy optimization or P&L. Six audit unit cases were added. Full regression:685 Python passed, one unchanged `.gitignore` preservation failure;75 frontend passed; build and5 C++ Release targets passed. Real Firefox research/date/sort, synthetic BUY/SELL/expiry and ledger checks are rerun through the unchanged acceptance harness with isolated B4.4 destinations. See [regression receipt](outputs/b4_4/v1/regression_receipt.json) and [browser evidence](outputs/b4_4/v1/browser-v1/acceptance.json).

Reproduce in an unused reviewed audit version: run `python -m research.forensic_b44.audit`, then `.controls`, `.governance`, `.supplement`, `.verify` in the existing virtual environment. Outputs are exclusive-create: do not rerun into completed v1 or delete evidence to make it rerunnable. Verification needs free localhost5174/8010/9232 and Firefox. No source/UI redesign is required.
