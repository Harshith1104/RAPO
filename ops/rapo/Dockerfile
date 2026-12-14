FROM node:22-bookworm-slim AS frontend
WORKDIR /app
COPY paper_trading/frontend/package.json paper_trading/frontend/package-lock.json paper_trading/frontend/
RUN npm ci --prefix paper_trading/frontend
COPY paper_trading/frontend/src/ paper_trading/frontend/src/
COPY paper_trading/frontend/tsconfig.json paper_trading/frontend/rapo.html paper_trading/frontend/vite.rapo.config.ts paper_trading/frontend/
COPY ops/rapo/build_frontend.sh ops/rapo/
RUN bash ops/rapo/build_frontend.sh

FROM python:3.14-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RAPO_REQUIRE_POSTGRES=1
COPY ops/rapo/requirements.txt ops/rapo/
RUN pip install --no-cache-dir -r ops/rapo/requirements.txt
COPY paper_trading/__init__.py paper_trading/rapo*.py paper_trading/
COPY paper_trading/upstox_v3/ paper_trading/upstox_v3/
COPY paper_trading/migrations/rapo/ paper_trading/migrations/rapo/
COPY ops/rapo/study.toml ops/rapo/
COPY EQUITY_L.csv ./
COPY outputs/b4_9_1/v1/exchange_calendar_revision4.json outputs/b4_9_1/v1/
COPY outputs/nse_a3_5_direct/v2/free_source_manifest.json outputs/nse_a3_5_direct/v2/
COPY outputs/btp_strategy_demo/v1/strategy_bundle.json outputs/btp_strategy_demo/v1/strategy_bundle.json
COPY --from=frontend /app/paper_trading/frontend/dist/rapo-unified paper_trading/frontend/dist/rapo-unified
USER 10001
CMD ["sh", "-c", "exec uvicorn paper_trading.rapo_app:create_app --factory --host 0.0.0.0 --port ${PORT:-10000}"]
