# Demo troubleshooting

| Symptom | Diagnostic and recovery |
| --- | --- |
| Port 8000 is already in use | Run `ss -ltnp 'sport = :8000'`. Use the shell hosting your own existing DRISHTIQ process to shut it down. Recheck the health endpoint before opening the browser |
| Production bundle missing | Install the declared dependencies with `npm ci` inside paper_trading/frontend if needed. From the repo root run `./deliverables/BTP_FINAL_EVALUATION_2026-11-26/BUILD_BTP_QUANTLAB.sh --test`, then restart the evaluation server |
| Python dependency missing | Use the repository virtual environment. Inspect `paper_trading/requirements.txt`, `requirements_research_alpha.txt` and `requirements_research_data.txt` and the interpreter versions in the verification guide |
| Account snapshot reports a live sidecar | Close your normal local application cleanly so SQLite can finish its transaction. Preserve the databases and sidecars. Then restart the evaluation profile |
| No account NAV, provider disconnected | Expected offline status. Show the cash, 50-share position, exact quote gate and portfolio preview refusal |
| Old or unavailable assets in a tab | Confirm the same local origin, load the page again and check browser network responses. Then restart the launch script if the bundle was rebuilt while the server was running |
| Evidence error or unsupported source path | Keep the repo at its existing path or restore its required original artifacts from a legitimate backup. Use the report and slides if pinned inputs are missing |
| Demo workstation unavailable | Open the presentation PDF. Use the verified screen captures for archived allocations, held position, preview and research charts |

Use Historical research on the dashboard and Strategy Lab. Select Account portfolio from the Live Strategies overview when displaying the authorized account in the portfolio page. The authorizations and environment needed for a current provider check are outside this offline demo. The presentation contains the evidence needed during exchange closure.
