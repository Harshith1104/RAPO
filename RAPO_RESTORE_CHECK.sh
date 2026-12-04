#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
umask 077
exec .venv/bin/python -B -m paper_trading.rapo restore-check "$@"
