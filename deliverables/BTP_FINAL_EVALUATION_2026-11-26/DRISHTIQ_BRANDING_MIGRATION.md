# DRISHTIQ branding migration

**DRISHTIQ** is the public identity for the **NSE Quantitative Research & Virtual Portfolio Platform**. Drishti represents insight and perspective. Q represents quantitative research.

| Surface | Prior identity or behavior | Evaluation release |
| --- | --- | --- |
| HTML title, metadata and identity | NSE QuantLab | DRISHTIQ title, full subtitle, navy and teal favicon |
| Terminal header, navigation and welcome copy | QuantLab labels | DRISHTIQ wordmark, accessible home link and welcome text in Midnight Glass |
| Strategy Terminal and Strategy Lab | Earlier product labels | DRISHTIQ shell, source labels, footer and offline banner |
| FastAPI documentation and launcher text | NSE QuantLab evaluation | DRISHTIQ evaluation |
| Report, deck, readme, viva and demo | Earlier product name | DRISHTIQ cover, user guidance and genuine screenshots |
| Archived artifacts | Names tied to existing reports and checksums | Original text and hashes retained |
| Compatibility surface | Existing module names, launch paths and status contract | Existing names retained. START_DRISHTIQ.sh delegates to START_BTP_QUANTLAB.sh |

The staged build applies explicit preimage-bound changes in a temporary source tree. `evidence/frontend/stage_drishtiq.py` holds the migration. Research code, model identifiers, imports, routes, database schemas, environment variable names and Upstox integration keep their existing identities. No financial calculation or authorization contract changed.

The offline evaluation profile disables browser streaming and synthetic mode controls. The historical rank-IC display reads the existing research response and shows the archived interval with its zero reference. Preview behavior and risk data use the existing APIs.

The clean build passed 110 frontend tests, TypeScript and Vite. Both launch paths served the same staged evaluation entry point. The 36 Firefox checks verified branding, exact loaded files, historical navigation and responsive layout. [Build log](evidence/frontend/build.log) · [Served assets](evidence/browser/served_assets.json) · [Browser checks](evidence/browser/browser-rehearsal.json).

[Desktop dashboard](figures/dashboard.png) · [Mobile dashboard](figures/drishtiq-mobile.png) · [Strategy Lab](figures/strategy-lab.png) · [Archived rank IC](figures/historical-ranking.png) · [Fail-closed preview](figures/rebalance-preview.png).
