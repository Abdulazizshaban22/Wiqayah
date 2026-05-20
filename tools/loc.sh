#!/usr/bin/env bash
set -euo pipefail
ROOT="${1:-.}"
FILES=$(find "$ROOT" -type f \( -name '*.py' -o -name '*.ts' -o -name '*.tsx' -o -name '*.js' -o -name '*.sql' -o -name '*.yml' -o -name '*.yaml' \) \
  -not -path '*/node_modules/*' -not -path '*/.next/*' -not -path '*/dist/*' -not -path '*/build/*')
TOTAL=$(echo "$FILES" | xargs wc -l | tail -n 1 | awk '{print $1}')
PY=$(echo "$FILES" | tr ' ' '\n' | grep -E '\.py$' | xargs wc -l 2>/dev/null | tail -n 1 | awk '{print $1}' || echo 0)
TS=$(echo "$FILES" | tr ' ' '\n' | grep -E '\.(ts|tsx)$' | xargs wc -l 2>/dev/null | tail -n 1 | awk '{print $1}' || echo 0)
JS=$(echo "$FILES" | tr ' ' '\n' | grep -E '\.js$' | xargs wc -l 2>/dev/null | tail -n 1 | awk '{print $1}' || echo 0)
YAML=$(echo "$FILES" | tr ' ' '\n' | grep -E '\.(yml|yaml)$' | xargs wc -l 2>/dev/null | tail -n 1 | awk '{print $1}' || echo 0)
SQL=$(echo "$FILES" | tr ' ' '\n' | grep -E '\.sql$' | xargs wc -l 2>/dev/null | tail -n 1 | awk '{print $1}' || echo 0)

echo "total_loc=$TOTAL"
echo "python_loc=${PY:-0}"
echo "typescript_loc=${TS:-0}"
echo "javascript_loc=${JS:-0}"
echo "yaml_loc=${YAML:-0}"
echo "sql_loc=${SQL:-0}"
