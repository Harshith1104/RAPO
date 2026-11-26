#!/usr/bin/env bash
set -euo pipefail
bundle="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd -- "$bundle/../.." && pwd)"
cd "$root"
if [[ ! -s "$bundle/web/index.html" ]]; then
  echo 'The DRISHTIQ production bundle is missing. See BTP_DEMO_TROUBLESHOOTING.md.' >&2
  exit 1
fi
export PYTHONPATH="$bundle:$root" PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -B -m uvicorn demo_app:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
