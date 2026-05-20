#!/usr/bin/env sh
set -eu

DST="$(dirname "$0")/../observability/metrics_token"

: "${INTERNAL_SHARED_SECRET:?INTERNAL_SHARED_SECRET is required}"

# Write token for Prometheus bearer_token_file.
# NOTE: This file is generated locally. Do not commit.
(umask 077 && printf "%s" "$INTERNAL_SHARED_SECRET" > "$DST")

echo "[ok] Rendered: $DST"
