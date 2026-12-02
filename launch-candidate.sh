#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export AAT_ROOT="$PWD" PORT="${PORT:-8083}"
PG="${AAT_PG_BIN:-/opt/homebrew/opt/postgresql@16/bin}"
PGPORT="${AAT_CANDIDATE_PG_PORT:-55435}"
export AAT_PYTHON="${AAT_PYTHON:-$PWD/.venv/bin/python}"
if [[ -n "${AAT_JAVA_HOME:-}" ]]; then
  JAVA="$AAT_JAVA_HOME/bin/java"
elif [[ -x /Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home/bin/java ]]; then
  JAVA=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home/bin/java
else JAVA=java; fi
[[ -x "$AAT_PYTHON" ]] || { echo 'Set AAT_PYTHON to a provisioned Python 3.12/3.13 environment matching requirements.txt.' >&2; exit 1; }
"$AAT_PYTHON" - <<'PY'
from importlib.metadata import version
from pathlib import Path
for line in Path('requirements.txt').read_text().splitlines():
    name, wanted = line.split('==')
    assert version(name) == wanted, f'{name}=={wanted} required'
import numpy, pandas, scipy, sklearn
PY
"$JAVA" -version 2>&1 | head -n 1 | grep -Eq 'version "21\.' || { echo 'Java 21 required. Set AAT_JAVA_HOME.' >&2; exit 1; }
[[ -f app/workbench.jar ]] || { echo 'Missing prebuilt JAR. See README.md for the source build.' >&2; exit 1; }
if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then echo "HTTP port $PORT occupied." >&2; exit 1; fi
mkdir -p .local runs
if [[ -z "${AAT_DB_URL:-}" ]]; then
  [[ -x "$PG/initdb" && -x "$PG/pg_ctl" ]] || { echo 'PostgreSQL 16 tools required. Set AAT_PG_BIN.' >&2; exit 1; }
  if [[ ! -s .local/pgdata/PG_VERSION ]]; then
    if "$PG/pg_isready" -h 127.0.0.1 -p "$PGPORT" >/dev/null 2>&1; then echo "Database port $PGPORT occupied. Refusing an unrelated database." >&2; exit 1; fi
    if [[ ! -s .local/pg-password ]]; then
      (umask 077; "$AAT_PYTHON" -c 'import secrets; from pathlib import Path; p=Path(".local/pg-password"); p.open("x").write(secrets.token_hex(32)+"\n")')
    fi
    "$PG/initdb" -D "$PWD/.local/pgdata" -U aat --pwfile="$PWD/.local/pg-password" --auth=scram-sha-256 --encoding=UTF8 --locale=C > .local/initdb.log
  fi
  [[ "$(cat .local/pgdata/PG_VERSION)" == 16 ]] || { echo 'Use PostgreSQL 16 for this cluster.' >&2; exit 1; }
  if ! "$PG/pg_isready" -h 127.0.0.1 -p "$PGPORT" >/dev/null 2>&1; then
    "$PG/pg_ctl" -D "$PWD/.local/pgdata" -l "$PWD/.local/postgres.log" -o "-h 127.0.0.1 -p $PGPORT -c unix_socket_directories=" start
  fi
  export PGPASSWORD="$(cat .local/pg-password)"
  actual_dir=$("$PG/psql" -h 127.0.0.1 -p "$PGPORT" -U aat -d postgres -Atc 'show data_directory')
  [[ "$actual_dir" == "$PWD/.local/pgdata" ]] || { echo 'Refusing an unrelated PostgreSQL cluster.' >&2; exit 1; }
  export AAT_DB_URL="jdbc:postgresql://127.0.0.1:$PGPORT/postgres" AAT_DB_USER=aat AAT_DB_PASSWORD="$PGPASSWORD"
  unset PGPASSWORD
fi
# An external override must be a dedicated database: startup marks interrupted runs FAILED.
printf '%s\n' "$$" > .local/java.pid
exec "$JAVA" "-Daat.release.root=$PWD" -jar app/workbench.jar
