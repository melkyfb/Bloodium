#!/usr/bin/env bash
# The experimental Linux shell owns navigation; do not enable remote scripts.
set -euo pipefail
root=$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")
exec "$root/bin/hemato-browser" --responsive-web-ui "$root/bin/hemato-session-renderer" "$root/bin/hemato-network"
