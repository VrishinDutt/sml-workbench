# Canonical SML application candidate

This candidate converges the accepted source at `0f45a1a5e0cb3702bf50146fbbb3dea66012c974`. The statistical engine, dataset, saved evidence and Java implementation are unchanged. SML-P01 adds concise statistical explanations and restrained styling in React; the shipped JAR contains the freshly built polished interface. `start.sh` delegates to the candidate launcher so both entry points use the same isolated lifecycle. `README.upstream.md` preserves earlier operational history. The source README's old sibling-relative submission links and dated PIDs are historical, not candidate launch instructions.

On the prepared workspace, from `SML_Final`: `bash 02_Demonstration/launch.sh`. Open http://127.0.0.1:8083. Stop with `bash 03_Application/repository/stop-candidate.sh`. Candidate PostgreSQL uses 55435 and `.local/pgdata`; its password and run history never enter Git. The original databases are never attached automatically.

`SHA256.json`, `AUDIT.md`, `DOCKER_ACCEPTANCE.md`, `README.upstream.md` and `compose.yaml` retain their original historical scope. The old SHA256 file describes the original baseline, not this candidate. Use `../../05_Release_Manifest/SML-P01/SHA256SUMS` for final release identities and `compose.workbench.yaml` for the full container app.

## Fresh machine / clean-folder procedure

Required runtime: Java **21**; PostgreSQL **16**; Python **3.12 or 3.13**, with NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and scikit-learn 1.8.0. Python 3.13.18 and Java 21.0.13.1 were verified here; the historical container used Python 3.12.3 and Java 21.0.13. PostgreSQL 16.16 is installed here. Bash and `lsof` are launcher prerequisites.

From this repository, provision only if needed:

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
AAT_PG_BIN=/path/to/postgresql16/bin AAT_JAVA_HOME=/path/to/java21 bash launch-candidate.sh
```

Use real installed tool paths for overrides. Without overrides, the Mac launcher uses the installed Temurin 21 and `/opt/homebrew/opt/postgresql@16/bin`. An explicitly configured `AAT_DB_URL`, `AAT_DB_USER`, `AAT_DB_PASSWORD` must identify a dedicated database. Startup marks incomplete RUNNING rows FAILED, so never point two app instances at one database. Default ports are 8083 and 55435. Set `PORT` and `AAT_CANDIDATE_PG_PORT` for another isolated copy. `AAT_PYTHON` overrides the provisioned interpreter. A clean-folder copy started successfully with an empty database, but reused the installed interpreter/toolchains; offline dependency installation on a new machine is NOT TESTED.

The end-user release includes the accepted prebuilt `app/workbench.jar`, excluded from Git. Its SHA-256 is in the release manifest. A source checkout instead needs a source build or Docker. Rebuild prerequisites: Node 22 (Docker), npm lockfile, Maven 3.9.9, Java 21. Existing local Node 26.13.1 was observed, but no fresh build on Node 26 is claimed.

```sh
cd frontend
npm ci --no-audit --no-fund
cd ..
AAT_MAVEN=/path/to/apache-maven-3.9.9/bin/mvn bash build-workbench.sh
```

`build-workbench.sh` type-checks/builds React, then runs Maven offline. Provision the Maven cache with `mvn -f backend/pom.xml package` only if absent. Node/Maven are build tools, not app runtime prerequisites. `report/build.py` is the retained historical document generator and has separate optional matplotlib/reportlab/python-pptx/font requirements. It is not part of application startup or experiment execution; use the accepted submitted documents instead of regenerating them.

## Experiment and read-only audit

```sh
python3 tests/audit.py
AAT_PYTHON=.venv/bin/python
"$AAT_PYTHON" tests/timing.py
```

A requested standalone repeat of the accepted protocol uses a NEW output directory:

```sh
.venv/bin/python engine/study.py --mode history --out runs/manual-history-$(date -u +%Y%m%dT%H%M%SZ)
```

Standalone output does not create a database run record. The canonical application workflow is the UI/API. `tests/review_audit.py` is a mutating integration audit: it creates one real history-mode run. `tests/forecast_audit.py` also creates a run and temporarily withholds only that run's CSV. Do not rerun either merely to browse saved evidence. The release-level `05_Release_Manifest/verify_live.py` is read-only.

## Container alternative

Docker Desktop/Engine plus Compose are required. This candidate uses project `sml_final_candidate`, loopback 8083, volumes `sml_final_candidate_db_data` and `sml_final_candidate_runs`. It will not attach the old project's volumes. Create `.local/container.env` once for a FRESH candidate database:

```sh
mkdir -p .local
python3 -c 'import os,secrets; fd=os.open(".local/container.env",os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600); os.write(fd,("AAT_CONTAINER_DB_PASSWORD="+secrets.token_hex(32)+"\n").encode()); os.close(fd)'
docker compose --env-file .local/container.env -f compose.workbench.yaml up -d --build --wait
```

Preserve the password with its database. Stop using the same Compose command ending in `stop`. No `down --volumes`. SML-P01 fresh Docker build, service startup and app-only recreation passed. The same completed run, review, 168-point forecast and nine export hashes survived; the database container and historical project stayed unchanged. See ../../05_Release_Manifest/SML-P01/evidence/docker_acceptance.json. Docker base tags and transitive OS packages are not digest-pinned, so byte-identical future image rebuilds are not claimed.

## Runtime and limits

React is embedded in the Java JAR. Spring Boot 3.5.7 invokes Python through `AAT_PYTHON`; PostgreSQL stores UUID, mode, state, timestamp, result and failure reason. CSV/JSON exports belong to `runs/<uuid>`. Same-ID/same-mode retries reopen the run; conflicting mode returns 409. Incomplete rows recover as FAILED on restart. There is no authentication, queue, public deployment or independent `/health`/`ready` endpoint. `/api/runs` tests database readiness; `/api/reference` plus a forecast request checks stored evidence. Worker readiness is established by the small integration run, not the health probe alone. Keep access on loopback unless an explicitly approved hosting boundary is added externally.

## Current acceptance and maintenance

Use the SML-P01 final execution report and manifest for current status. Prior receipts keep their original scope. Routine verification is `python3 tests/audit.py` plus read-only reference retrieval; do not run fitting audits unnecessarily. Installed Google Chrome automation is prohibited by the user after macOS crash diagnostics. The completed earlier desktop/mobile receipt is retained; no new browser installation or profile modification is permitted. Only use an already available functional Playwright-managed headless runtime, with one worker and normal sandboxing, if a later change requires browser acceptance. Otherwise defer it.
