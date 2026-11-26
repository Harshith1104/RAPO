# Open the current HMMqualification view

From the project root:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.live_hmm_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open `http://127.0.0.1:8000/live-strategies`. This composes the existing Upstox-capable FastAPI/Reactapplication, reuses its original built dashboard assets and adds the read-only HMMmodule. No dashboard rebuild or old-file modification is required. The older saved blocked-Markowitz panel is hidden only in this new composition, while the new panel displays the later genuinely qualified S2receipt and current S3blockers. Existing navigation/APIs remain available.

GET `/api/v2/live-hmm` verifies sealed source/model/S2evidence and serves qualification facts; it does not infer, fit, collect or trade. Refresh only rereads those facts. After2November09:15IST the recorded session is explicitly a dated snapshot. No execution control was enabled.

Credential-free validation used `research.rama_live_hmm_qualification.v1.serve_validation:create_app` with disabled provider settings and isolated scratch accounts. All servers started by this mission are stopped; no unattended service was installed. Original QuantLab account workflows remain separate from shadow qualification.
