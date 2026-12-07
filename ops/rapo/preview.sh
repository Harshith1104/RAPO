#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
if [[ ! -s paper_trading/frontend/dist/rapo-review/index.html ]]; then
    ops/rapo/build_frontend.sh --preview
fi
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export RAPO_RUNTIME_DIR="$scratch/runtime"
.venv/bin/python -B - <<'PY'
from pathlib import Path
from shutil import copyfile

import uvicorn

port = 8075

from paper_trading.rapo import ROOT, create_app, runtime

target = runtime()
source = ROOT / 'rapo_runtime'
# Seed the review with existing closing references and standby reports.
close = source / 'manifests' / 'exchange_closes.json'
if close.is_file():
    copyfile(close, target / 'manifests' / close.name)
for report in sorted((source / 'manifests').glob('exchange-close-????-??-??.json'))[-1733:]:
    if report.is_file():
        copyfile(report, target / 'manifests' / report.name)
for report in sorted((source / 'daily_reports').glob('????-??-??-standby.json'))[-186:]:
    if report.is_file():
        copyfile(report, target / 'daily_reports' / report.name)
frontend = ROOT / 'paper_trading/frontend/dist/rapo-review'
uvicorn.run(create_app(frontend, port=port), host='127.0.0.1', port=port, proxy_headers=False)
PY
