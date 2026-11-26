"""DRISHTIQ offline evaluation entrypoint."""
from contextlib import closing
import sqlite3
import tempfile
from pathlib import Path

from fastapi.responses import HTMLResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from paper_trading import strategy_terminal_api
from paper_trading.b3_config import Settings

BUNDLE = Path(__file__).resolve().parent
ROOT = BUNDLE.parents[1]
PREVIEW = "/api/v2/strategy-readiness/preview"

class OfflineWebSocketBoundary:
    """Keep the evaluation process from serving any quote stream."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket":
            await receive()
            await send({"type": "websocket.close", "code": 1008})
            return
        await self.app(scope, receive, send)


def create_app():
    scratch = tempfile.TemporaryDirectory(prefix="quantlab-evaluation-")
    try:
        for name in ("b0.sqlite3", "b0-authorized.sqlite3", "b0-ui.sqlite3"):
            original = ROOT / "paper_trading/runtime" / name
            if not original.is_file() or any(original.with_name(name + suffix).exists()
                                             for suffix in ("-wal", "-shm", "-journal")):
                raise RuntimeError(f"Account snapshot requires a clean source: {name}")
            with closing(sqlite3.connect(original.as_uri() + "?mode=ro&immutable=1", uri=True)) as source:
                with closing(sqlite3.connect(Path(scratch.name) / name)) as destination:
                    source.backup(destination)
        strategy_terminal_api.WEB = BUNDLE / "web"
        app = strategy_terminal_api.create_app(
            db_path=Path(scratch.name) / "b0.sqlite3", provider_settings=Settings()
        )
    except BaseException:
        scratch.cleanup()
        raise
    app.state.demo_scratch = scratch
    app.title = "DRISHTIQ — NSE Quantitative Research & Virtual Portfolio Platform"

    page = (BUNDLE / "web/index.html").read_text()
    # Select the application's existing archive mode before its React entrypoint.
    page = page.replace("<head>", "<head><script>localStorage.setItem('qlab-mode','HISTORICAL_RESEARCH')</script>", 1)
    page_paths = {"/", "/live-strategies", "/markets", "/watchlist", "/portfolio",
                  "/orders", "/quant", "/strategy", "/settings"}

    @app.middleware("http")
    async def demo_boundary(request, call_next):
        if request.client is None or request.client.host not in {"127.0.0.1", "::1", "testclient"}:
            return JSONResponse({"error": {"code": "LOCAL_ONLY"}}, 403)
        if request.method not in {"GET", "HEAD", "OPTIONS"} and (
            request.method != "POST" or request.url.path != PREVIEW
        ):
            message = "Offline evaluation uses stored research and a read-only account snapshot."
            return JSONResponse({"error": {"code": "OFFLINE_EVALUATION_READ_ONLY", "message": message}}, 403)
        if request.method == "GET" and request.url.path == "/api/demo/health":
            return JSONResponse({"mode": "OFFLINE_EVALUATION", "account_source": "LOCAL_SNAPSHOT",
                                 "provider_enabled": False, "order_execution": False})
        if request.method == "GET" and (request.url.path in page_paths or request.url.path.startswith("/stocks/")):
            response = HTMLResponse(page)
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            return response
        return await call_next(request)

    app.add_middleware(OfflineWebSocketBoundary)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
    return app
