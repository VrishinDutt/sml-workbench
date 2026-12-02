#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -s .local/java.pid ]]; then
  pid=$(cat .local/java.pid)
  cmd=$(ps -p "$pid" -o command= || true)
  if [[ -n "$cmd" ]]; then
    [[ "$cmd" == *"-Daat.release.root=$PWD"* && "$cmd" == *"-jar app/workbench.jar"* ]] || { echo 'PID identity mismatch; refusing to stop it.' >&2; exit 1; }
    kill -TERM "$pid"
    for _ in {1..40}; do kill -0 "$pid" 2>/dev/null || break; sleep 0.25; done
  fi
fi
PG="${AAT_PG_BIN:-/opt/homebrew/opt/postgresql@16/bin}"
if [[ -s .local/pgdata/postmaster.pid ]]; then
  "$PG/pg_ctl" -D "$PWD/.local/pgdata" -m fast stop
fi
echo 'Candidate stopped. Database and exports retained.'
