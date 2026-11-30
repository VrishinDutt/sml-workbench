#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export AAT_ROOT="$PWD"
export PORT="${PORT:-8081}"
if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "HTTP port $PORT is occupied. Reuse the running app or stop only this iteration's Java process before relaunching." >&2
  exit 1
fi
if [[ -n "${AAT_JAVA_HOME:-}" ]]; then
  export JAVA_HOME="$AAT_JAVA_HOME"
elif [[ -x /Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home/bin/java ]]; then
  export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
fi
[[ -z "${JAVA_HOME:-}" || -x "$JAVA_HOME/bin/java" ]] || { echo "Missing Java executable: $JAVA_HOME/bin/java" >&2; exit 1; }
[[ -z "${JAVA_HOME:-}" ]] || export PATH="$JAVA_HOME/bin:$PATH"
command -v java >/dev/null || { echo 'Missing Java: install Java 21 or set JAVA_HOME.' >&2; exit 1; }
export AAT_PYTHON="${AAT_PYTHON:-$PWD/.venv/bin/python}"
[[ -x "$AAT_PYTHON" ]] || { echo "Missing Python environment: $AAT_PYTHON. Set AAT_PYTHON to a provisioned interpreter with requirements.txt installed." >&2; exit 1; }
"$AAT_PYTHON" - <<'PY'
import importlib, importlib.metadata, pathlib, sys
for line in pathlib.Path('requirements.txt').read_text().splitlines():
    name, version = line.split('==')
    try:
        installed = importlib.metadata.version(name)
        if installed != version:
            raise RuntimeError(f'{name}=={version} required; found {installed}')
        importlib.import_module('sklearn' if name == 'scikit-learn' else name)
    except importlib.metadata.PackageNotFoundError:
        sys.exit(f'Python dependency error in {sys.executable}: {name}=={version} is not installed. Use an environment matching requirements.txt.')
    except Exception as error:
        sys.exit(f'Python dependency error in {sys.executable}: {error}. Use an environment matching requirements.txt.')
PY
if [[ -z "${AAT_DB_URL:-}" ]]; then
  if [[ -d .local/pgdata-native && -s .local/pg-native-password ]]; then
    PG="${AAT_PG_BIN:-/opt/homebrew/opt/postgresql@16/bin}"
    [[ -x "$PG/pg_ctl" ]] || { echo "Missing PostgreSQL tools: $PG/pg_ctl. Set AAT_PG_BIN." >&2; exit 1; }
    export PGPASSWORD="$(cat .local/pg-native-password)"
    if ! "$PG/pg_isready" -h 127.0.0.1 -p 55433 >/dev/null 2>&1; then
      "$PG/pg_ctl" -D "$PWD/.local/pgdata-native" -l "$PWD/.local/postgres-native.log" \
        -o '-h 127.0.0.1 -p 55433 -c unix_socket_directories=' start
    fi
    # Refuse to attach to an unrelated service that happens to use the port.
    actual_data_dir=$("$PG/psql" -h 127.0.0.1 -p 55433 -U aat -d postgres -Atc 'show data_directory')
    [[ "$actual_data_dir" == "$PWD/.local/pgdata-native" ]] || { echo 'Port 55433 is not this iteration PostgreSQL cluster.' >&2; exit 1; }
    export AAT_DB_URL=jdbc:postgresql://127.0.0.1:55433/postgres AAT_DB_USER=aat AAT_DB_PASSWORD="$PGPASSWORD"
    unset PGPASSWORD
  else
    command -v docker >/dev/null || { echo 'Start Docker Desktop or configure AAT_DB_URL for an existing PostgreSQL database.' >&2; exit 1; }
    mkdir -p .local
    if [[ ! -s .local/db-password ]]; then (umask 077 && openssl rand -hex 24 > .local/db-password); fi
    export AAT_DB_PASSWORD="$(cat .local/db-password)"
    export AAT_DB_PORT="${AAT_DB_PORT:-55433}"
    docker compose -p sml_workbench_iteration up -d --wait db
    export AAT_DB_URL=jdbc:postgresql://127.0.0.1:${AAT_DB_PORT}/sml_aat AAT_DB_USER=aat
  fi
fi
exec java -jar app/workbench.jar
