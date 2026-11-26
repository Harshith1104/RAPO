# Open the integrated workspace

From the project root, run:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.live_markowitz_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open `http://127.0.0.1:8000/live-strategies`. This serves the additive production build of the actual QuantLab shell, preserving the existing application APIs. GET `/api/v2/live-markowitz` reads sealed qualification and a separate authorized-account snapshot; it does not collect history, rerun Ridge, compute a new portfolio or execute. Refresh reads evidence only. After the recorded2November09:15IST decision deadline, the view explicitly labels the signal as a dated snapshot.

The credential-free isolated validation factory is `research.rama_live_markowitz_qualification.v1.serve_validation:create_app` on the same host/port. It uses disabled provider settings and scratch account databases. All servers started by this mission were stopped; no unattended service was installed. Original frontend distribution files were preserved; the new built assets live under this output directory's `web/`.
