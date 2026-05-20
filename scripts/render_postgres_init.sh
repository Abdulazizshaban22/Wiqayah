#!/usr/bin/env sh
set -eu

SRC="$(dirname "$0")/../infra/postgres/initdb/01-create-dbs.sql"
DST="$(dirname "$0")/../infra/postgres/initdb/01-create-dbs.rendered.sql"

: "${APP_DB:?APP_DB is required}"
: "${APP_DB_USER:?APP_DB_USER is required}"
: "${APP_DB_PASS:?APP_DB_PASS is required}"

esc() { printf '%s' "$1" | sed -e 's/[\\/&|]/\\&/g'; }

APP_DB_ESC="$(esc "$APP_DB")"
APP_DB_USER_ESC="$(esc "$APP_DB_USER")"
APP_DB_PASS_ESC="$(esc "$APP_DB_PASS")"

# Render by substituting placeholder passwords.
# NOTE: This file is generated locally before first up. Do not commit.
cat "$SRC" \
  | sed "s|CHANGE_ME_APP_DB_NAME|${APP_DB_ESC}|g" \
  | sed "s|CHANGE_ME_APP_DB_USER|${APP_DB_USER_ESC}|g" \
  | sed "s|CHANGE_ME_APP_DB_PASSWORD|${APP_DB_PASS_ESC}|g" \
  > "$DST"

echo "[ok] Rendered: $DST"
