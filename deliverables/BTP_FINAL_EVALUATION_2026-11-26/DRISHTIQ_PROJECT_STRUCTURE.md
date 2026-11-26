# DRISHTIQ project structure after cleanup

The established paths remain in place so scripts, research receipts and the offline evaluation app resolve their inputs consistently.

| Directory | Purpose |
| --- | --- |
| `paper_trading/` | FastAPI, market data, account, frontend and operational guards |
| `paper_trading/frontend/src/` | React and TypeScript source |
| `paper_trading/frontend/node_modules/` | Installed frontend packages for offline builds |
| `research/` | Research code, safety implementations and qualification tests |
| `research_data/` | Historical source observations and recovery evidence |
| `outputs/` | Versioned experiment reports, models, manifests and seals |
| `hft_engine/` | C++ sources and historically referenced build targets |
| `tests/` | Python acceptance and regression tests |
| `src/`, `research_pipeline/`, `scripts/` | Shared project code and utilities |
| `.venv/` | Preserved runnable Python environment |
| `paper_trading/runtime/` | Protected account databases and genuine event ledger |
| `deliverables/BTP_FINAL_EVALUATION_2026-11-26/` | Final report, presentation, app bundle, evidence and cleanup receipts |

The active DRISHTIQ launcher lives in the final deliverables directory. Its compatible original launcher and build script remain there. Cache directories were removed from the source tree and installed environment. They regenerate if Python is run without bytecode suppression.
