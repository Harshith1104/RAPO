# QuantLab Research / Strategies — faculty demo

Prepared for Friday, **6 November 2026**, Asia/Kolkata. The working demonstrator is read-only and uses local archived 2021–2023 research. It needs no Upstox login, credentials, market connection, account initialization or genuine recorder.

## Start the prepared demo

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.strategy_demo_api:create_app --factory --host 127.0.0.1 --port 8036 --no-proxy-headers
```

Open **http://127.0.0.1:8036/research/strategies**. This factory serves the prepared QuantLab React build and GET-only research endpoints. It does not start the original trading application or read `.env`. Stop it with Ctrl-C when finished. No scheduler is installed.

If the frontend needs rebuilding, run from `paper_trading/frontend`:

```bash
./node_modules/.bin/tsc --noEmit
./node_modules/.bin/vite build --config vite.strategy-demo.config.ts
```

Builds go only into `outputs/btp_strategy_demo/v1/web`, leaving the original frontend distribution and sealed entries untouched. Rebuilding after the completion seal requires a new review/version or re-verification of the exact bytes; do not silently replace sealed evidence.

## Suggested six-minute walkthrough

1. **Strategy comparison:** leave the default Rank date at 2023-11-01. Explain the common signal→risk→allocation interface. S1 is the saved Ridge Top10, S2 the Ridge-calibrated numerical MVO preview, S3 the same means with HMM covariance, S4 the archived RAMA-X X4 combined target. S4's actual preceding archive date is shown explicitly. Its universe/target/cadence differ, so there is no combined performance leaderboard.
2. **RAMA-Rank:** inspect the complete score table, sort Ridge scores, and change the historical date. Scores replay serialized imputer/scaler/Ridge parameters without fitting. Selection explanations distinguish the common risk-qualified Top10 from missing/risk-ineligible names. Historical mean IC and block intervals are stored analytical evidence; they are not genuine prospective alpha.
3. **HMM regimes:** show filtered probabilities and the next-session transition distribution. Observation features are market mean return, log rolling20 volatility and dispersion. States are lower/higher *training variance*, not bull/bear labels. Training-only realized state statistics are descriptive. Fit cutoffs and the last actual training observation prevent weekend-year-end dates from being mistaken for future observations. Prior corrected HMM contribution tests did not establish improvement.
4. **Markowitz:** compare S2, S3, equal weight and minimum variance. Show 90% equities/10% cash, long-only weights, 10% stock cap, conditioned covariance, expected daily risk and the common plain-risk diagnostic. Target distance is hypothetical; the new previews explicitly start from all cash. Cost rates are illustrative arithmetic, with no separate fee charged on cash movement. Lower expected variance is not evidence of higher realized performance.
5. **RAMA-X:** show archived momentum/reversal and HMM-reliability forecast comparisons, the combined target and no-HMM/no-MVO/conventional controls. Explain the negative V1 volume result and blocked strict AX2 gate. The newer five-session design is proposed/inactive, with no genuine market forecast or result.
6. **Honest refusal:** turn on “Require qualified historical PIT evidence.” The UI must show **NOT_ESTIMABLE**, with no synthetic/current-data substitute. Turn it off to return to clearly labeled exploratory evidence. Expand source labels/hashes and open this guide.

## What was corrected in this demonstrator

- One dated interface now joins supported projections without merging incompatible source panels.
- Existing stored XGBoost MVO targets are not relabeled Ridge allocations; the new Ridge numerical preview is computed explicitly with existing held-out calibration and optimizer.
- HMM training replay rows and future information are excluded from the earlier evaluation timeline.
- Actual S4 dates, label units and separate comparison family remain visible.
- Missing performance/qualification is explicit; no Sharpe, return curve, current forecast or successful trade is invented.

## What the research actually supports

Archived ranking prediction statistics, filtered HMM probabilities, constrained theoretical allocations and numerical sensitivity can be demonstrated. Existing HMM and volume tests do not establish incremental improvement. Net portfolio returns, CAGR, Sharpe, measured execution costs, qualified historical dynamic membership and genuine prospective alpha remain unavailable. Recorder OFF, candidate9 inactive and every approval gate remain unchanged.

The authoritative test counts and preservation result are in `VALIDATION_RESULTS.md` and `PRESERVATION_RECEIPT.md`. The starting audit records pre-existing mapping/cache/old-distribution drift; this demo neither repairs those artifacts nor claims all older distribution seals were valid at entry.
