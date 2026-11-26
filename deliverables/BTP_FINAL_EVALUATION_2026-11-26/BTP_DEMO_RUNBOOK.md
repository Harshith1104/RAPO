# Evaluation runbook

Use the repository workstation with its Python virtual environment and the shipped production build. The launch composition serves the React assets and FastAPI from one loopback origin. The disposable SQLite snapshots are taken from the current local files at startup. Upstox settings are disabled for this evaluation profile.

1. From the repository root, run `./deliverables/BTP_FINAL_EVALUATION_2026-11-26/START_DRISHTIQ.sh`.
2. Wait for “Application startup complete”. In a separate terminal run `curl --noproxy '*' -fsS http://127.0.0.1:8000/api/demo/health`. Expect `OFFLINE_EVALUATION`, `LOCAL_SNAPSHOT`, `provider_enabled=false` and `order_execution=false`.
3. Open [DRISHTIQ](http://127.0.0.1:8000/). The dashboard starts in Historical research mode. For the panel sequence open Strategy Lab, then Live Strategies. Use the sidebar links to move between sections.
4. Verify that the Strategy portfolio shows the intended **2 November 2026** session and the expiry notice. Check cash and APOLLOHOSP shares. The provider panel is disconnected by design and NAV is unavailable.
5. Rebalance preview → **Validate & preview**. Expect **Preview checked**, no qualified trade quantities and disabled execution.
6. Run the prepared seven-to-eight-minute script. Shut down by pressing **Ctrl+C in the terminal running the server**. Confirm the listener stopped using the health endpoint. Temporary SQLite files are process-local.

Keep the archived targets, HMM and RAMA-X panels visible for the evaluator. The original API factory still provides its ordinary workflow. The submission launcher is the verified credential-free profile for the evaluation. The working tree and referenced research artifacts are required for the live application. The PDFs remain standalone.
