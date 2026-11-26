#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
bundle="$here/../../.."
root="$(cd -- "$bundle/../.." && pwd)"
cd "$root"
launcher="$1"
tag="$2"
mode="$3"
if curl -fsS --max-time 1 http://127.0.0.1:8000/api/demo/health >/dev/null 2>&1; then
    echo 'Existing evaluation process is using the port.' >&2; exit 1
fi
"$bundle/$launcher" > "$here/$tag.server.log" 2>&1 &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for i in {1..120}; do
    if curl -fsS --max-time 1 http://127.0.0.1:8000/api/demo/health > "$here/$tag.health.json" 2>/dev/null; then break; fi
    kill -0 "$pid"
    sleep .25
done
curl -fsS http://127.0.0.1:8000/ | python -c 'import sys; assert "<title>DRISHTIQ" in sys.stdin.read()'
if [[ "$mode" == full ]]; then
    PYTHONPATH=. .venv/bin/python -B "$here/smoke.py" > "$here/$tag.checks.log" 2>&1
fi
kill -TERM "$pid"
wait "$pid" || test "$?" = 143
trap - EXIT
if curl -fsS --max-time 1 http://127.0.0.1:8000/api/demo/health >/dev/null 2>&1; then exit 1; fi
printf '0\n' > "$here/$tag.exit"
