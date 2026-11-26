#!/usr/bin/env bash
set -euo pipefail
bundle="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec "$bundle/START_BTP_QUANTLAB.sh" "$@"
