#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/../../paper_trading/frontend"
destination=dist/rapo-unified
test_frontend=false
for flag in "$@"; do
    case "$flag" in
        --preview) destination=dist/rapo-review ;;
        --test) test_frontend=true ;;
        *) echo "Usage: $0 [--preview] [--test]" >&2; exit 2 ;;
    esac
done
if $test_frontend; then npm test; fi
npm run build -- --config vite.rapo.config.ts --outDir "$destination"
mv -- "$destination/rapo.html" "$destination/index.html"
