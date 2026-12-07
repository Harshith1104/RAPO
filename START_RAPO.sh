
#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")"
root=$(pwd -P)

if [[ ! -s paper_trading/frontend/dist/rapo-unified/index.html ]]; then
    ops/rapo/build_frontend.sh
fi

# Avoid duplicate transient service instances.
systemctl --user stop rapo-observatory.service 2>/dev/null || true

args=(
    --user
    --unit=rapo-observatory
    --working-directory="$root"
    --property=Restart=on-failure
    --property=RestartSec=5
    --property=UMask=0077
    --setenv=PYTHONDONTWRITEBYTECODE=1
)

for key in RAPO_RUNTIME_DIR RAPO_INITIAL_CAPITAL_INR RAPO_SAVED_ACCOUNT_PATH; do
    if [[ -v $key ]]; then
        args+=(--setenv="$key")
    fi
done

systemd-run "${args[@]}" \
    "$root/.venv/bin/python" -B -m uvicorn \
    paper_trading.rapo:create_app \
    --factory \
    --host 127.0.0.1 \
    --port 8074 \
    --no-proxy-headers

# Wait until the API is genuinely ready.
for attempt in {1..30}; do
    if curl --noproxy '*' -fsS --max-time 2 \
        http://127.0.0.1:8074/api/rapo/portfolios \
        >/dev/null; then
        echo "RAPO is ready at http://127.0.0.1:8074/"
        exit 0
    fi
    sleep 1
done

echo "RAPO failed to become ready." >&2
journalctl --user -u rapo-observatory.service \
    -n 60 --no-pager >&2 || true
exit 1
