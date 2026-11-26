#!/usr/bin/env bash
# Build the evaluation-only UI fix without modifying historical source pins.
set -euo pipefail
bundle="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd -- "$bundle/../.." && pwd)"
frontend="$root/paper_trading/frontend"
scratch="$(mktemp -d /tmp/quantlab-frontend.XXXXXX)"
trap 'rm -rf -- "$scratch"' EXIT
stage="$scratch/paper_trading/frontend"
mkdir -p "$stage"
test -d "$frontend/node_modules"
# Some Vite tests open immutable archived research from the project root.
ln -s -- "$root/outputs" "$scratch/outputs"
cmp "$frontend/src/QuantTerminal.tsx" "$bundle/evidence/QuantTerminal.before.tsx.txt"
cp -a -- "$frontend/src" "$frontend/tests" "$frontend/index.html" "$frontend/tsconfig.json" \
    "$frontend/vite.config.ts" "$frontend/package.json" "$frontend/package-lock.json" "$stage/"
ln -s -- "$frontend/node_modules" "$stage/node_modules"
patch --batch --forward -d "$stage" -p3 < "$bundle/evidence/historical-mode.patch"
"$root/.venv/bin/python" -B "$bundle/evidence/frontend/stage_drishtiq.py" "$stage"
if [[ "${1:-}" == --test ]]; then
    (cd "$stage" && npm test)
fi
destination="${BTP_EVALUATION_WEB_OUT:-$bundle/web}"
if [[ -n "${BTP_EVALUATION_WEB_OUT:-}" && -e "$destination" ]]; then
    echo 'Custom output must be a new directory.' >&2
    exit 1
fi
(cd "$stage" && npm run build -- --base /terminal-assets/ --outDir "$destination" --emptyOutDir)
