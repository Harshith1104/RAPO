# RAPO

Regime-Adaptive Portfolio Optimization

Build and start the unified terminal from this checkout:

```bash
ops/rapo/build_frontend.sh --test
./START_RAPO.sh
./RAPO_HEALTH_CHECK.sh
```

Open http://127.0.0.1:8074/. Use **Portfolio** for the saved paper account and **RAPO Portfolios** for the three independent study ledgers. The local service runs in paper-only preview mode.

Set optional `S1`, `S2`, and `S3` capital proposals under `[capital_inr]` in `ops/rapo/study.toml`. The proposals appear in the study panel and leave the ledgers unfunded. Forward study activation requires qualified evidence, fresh market inputs, an effective cost and risk policy, and separate approval.

Use `./RAPO_HEALTH_CHECK.sh` for the running HTTP service, `./RAPO_STATUS.sh` for disk-backed portfolio state and `./STOP_RAPO.sh` to shut down. The credentials and accounts for the archived application remain separate.

[Study report](outputs/rapo_six_month_deployment/FINAL_DEPLOYMENT_REPORT.md) · [Runbook](outputs/rapo_six_month_deployment/DEPLOYMENT_RUNBOOK.md) · [Archived BTP submission](deliverables/BTP_FINAL_EVALUATION_2026-11-26/)


## Terminal preview

Run `ops/rapo/build_frontend.sh --preview` and `ops/rapo/preview.sh`. Open http://127.0.0.1:8075/ for the review build. The preview uses scratch copies of the saved account and study reports. It runs independently of the normal service on port 8074.
