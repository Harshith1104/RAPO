#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/../.." && pwd -P)
frontend="$root/paper_trading/frontend"
bundle="$root/deliverables/BTP_FINAL_EVALUATION_2026-11-26"
destination="$frontend/dist/rapo-unified"
test_frontend=false
for flag in "$@"; do
    case "$flag" in
        --preview) destination="$frontend/dist/rapo-review" ;;
        --test) test_frontend=true ;;
        *) echo "Usage: $0 [--preview] [--test]" >&2; exit 2 ;;
    esac
done
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
stage="$scratch/paper_trading/frontend"
mkdir -p "$stage"
ln -s "$root/outputs" "$scratch/outputs"
cp -a "$frontend"/{src,tests,index.html,tsconfig.json,vite.config.ts,package.json,package-lock.json} "$stage/"
ln -s "$frontend/node_modules" "$stage/node_modules"
patch --batch --forward -d "$stage" -p3 < "$bundle/evidence/historical-mode.patch"
"$root/.venv/bin/python" -B "$bundle/evidence/frontend/stage_drishtiq.py" "$stage"
"$root/.venv/bin/python" -B "$root/ops/rapo/stage_frontend.py" "$stage"
cd "$stage"
if $test_frontend; then npm test; fi
npm run build -- --base /terminal-assets/ --outDir "$destination" --emptyOutDir
