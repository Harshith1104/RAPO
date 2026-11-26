# AX1 — Existing systems and isolated reuse

| Component | Actual reusable interface | AX1 treatment |
| --- | --- | --- |
| `research/rama_rank/core.py` | Original 15 features, strict 20-session labels | Reused unchanged; AX1 adds declared 190-prior-close warmup and input qualification |
| Frozen Ridge JSON/runtime manifest | Coefficients, imputation, scales and empty indicator projection | Read-only numerical inference interface; no fit; no real-input inference executed |
| `research/nse_direct_a35/data.py` | Hash-bound `FreeSourceStore`, screened prices/actions | Reused for actual retrospective inventory; existing lower-trust capability preserved |
| `research/rama_x/model.py` | Residual experts and reliability design | Inspected; in-sample error calibration/penalized intercept are not reused in new reliability utility |
| `research/b4/pilot.py` | Training-cutoff HMM/scaler and causal filtering design | Reusable research reference; AX1 tests a small forward filter and no historical HMMfit |
| `src/hmm_model.py`,`src/phase6.py` | Original HMM, Markowitz/hybrid architecture | Preserved; generic fitted full-sequence state outputs are not automatically accepted as causal features |
| `research/nse_mvo_stability/optimizer.py` | Unit-checked constrained allocation | Preserved; not run on historical AX1 data before predictive gate |
| B49/5/6 recorders | Unapproved prospective machinery | No execution dependency; read controls and hashes only; no recorder calls |

New workspace is only `research/rama_x_ax1/`, one isolated test module and this output namespace. No second app, website, account service or replacement recorder was built. The useful delivered components are gates, feature blocks, training/OOF/error-proof helpers, filtering, paired statistics, cost arithmetic and measured data diagnostics. This is not a claim of a fully exercised historical training orchestration with qualified inputs. All market fits are blocked before estimator construction.
