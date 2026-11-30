# Dairy demand workbench — iteration

This is the development iteration. The sibling `SML_Workbench` remains the submission baseline. The submitted report, slides, saved benchmark evidence, Python forecasting and February model selection are preserved. All evaluation uses the admitted January–March extract; April–May remains held.

## Launch locally

### Docker Desktop on this Mac

The container setup uses `Dockerfile.workbench` and `compose.workbench.yaml`,
with Compose project `sml_workbench_container`. Docker Desktop must be running.
The existing local credential is in `.local/container.env` (mode 0600, ignored
by Git); keep it with the persistent database. Do not replace that password
when reusing the database volume.

```sh
docker info
docker compose version
docker compose --env-file .local/container.env -f compose.workbench.yaml up -d --build --wait
docker compose --env-file .local/container.env -f compose.workbench.yaml exec -T app /opt/venv/bin/python tests/audit.py
docker compose --env-file .local/container.env -f compose.workbench.yaml exec -T app /opt/venv/bin/python tests/review_audit.py
```

Open **http://127.0.0.1:8082**. The React build is embedded in Java 21;
the Python worker uses the exact versions in `requirements.txt`. PostgreSQL 16
has no published host port. Named volumes `sml_workbench_container_db_data`
and `sml_workbench_container_runs` retain history and CSV exports across app
recreation. This setup is independent of the native app on 8081.

For a fresh database only, create the ignored credential before the first launch:

```sh
mkdir -p .local
python3 -c 'import os,secrets; fd=os.open(".local/container.env",os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600); os.write(fd,("AAT_CONTAINER_DB_PASSWORD="+secrets.token_hex(32)+"\n").encode()); os.close(fd)'
```

To recreate only the app, keeping the database and both volumes:

```sh
docker compose --env-file .local/container.env -f compose.workbench.yaml up -d --no-deps --force-recreate --wait app
```

To stop the container setup:

```sh
docker compose --env-file .local/container.env -f compose.workbench.yaml stop
```

Avoid `down --volumes` unless intentionally
deleting container history and exports. See `DOCKER_ACCEPTANCE.md` for the
verified run and persistence results. Local submission PDFs, slides and other
binaries remain on disk and are excluded from the source commit.

### Native workbench on 8081

From this iteration folder, run:
```sh
bash start.sh
```
Open **http://localhost:8081**. If already running, open that address; the launcher refuses an occupied port. Ctrl+C stops a foreground launch. For the current background launch, inspect `.local/workbench.pid` and confirm that PID belongs to this iteration before stopping it.

The launcher reuses the provisioned `.venv` and checks every pinned requirement without reinstalling packages. This iteration was verified with Python 3.13.18, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and scikit-learn 1.8.0. It selects the installed Temurin 21 on this Mac (override with `AAT_JAVA_HOME`), and uses the dedicated native PostgreSQL 16 cluster `.local/pgdata-native` at port **55433**, database **postgres**, role **aat**. That is the already provisioned iteration database, despite its generic database name. It checks the server's data-directory identity before attaching. Existing run history is retained. Keep this folder, database and `runs/` together; use one application instance for this database.

`AAT_PYTHON` can select another provisioned compatible interpreter. Missing or incompatible packages produce the exact interpreter/package error. `AAT_PG_BIN` overrides native PostgreSQL tools. An explicitly configured dedicated database can instead use `AAT_DB_URL`, `AAT_DB_USER` and `AAT_DB_PASSWORD`. Without the native cluster or database override, the native launcher's separate database-only Docker fallback uses Compose project `sml_workbench_iteration` and port 55433; that fallback remains **untested**. Use the full container setup above for the verified Docker route. No database or package download is needed for the verified native route.

## Explore a saved forecast

The home view opens the archived submission reference. February selects **Tree / calendar**; the exploratory March leader is **Tree / history**. The two results remain distinct. The score table switches between February/March and MAE/RMSE/R².

In **March forecast explorer**, choose any model and one of five explicit March blocks (1–7, 8–14, 15–21, 22–28, 29–31). Observed and predicted demand share one kW scale. Tab to **Inspect an hour**; Arrow keys move between stored hours and Home/End select the first/last. The exact listed timestamp, signed residual (observed − predicted) and absolute error are displayed in kW and exposed to assistive technology. Positive residual means underprediction.

Each full export contains **722** hourly March predictions per model, ending at **2024-03-31 01:00:00**. The last block contains 50/72 hours: the missing March 31 02:00 label breaks the next 21 observed targets' 24-hour history windows. Blank plot intervals remain blank. Timestamps are the source's **timezone-naive listed clock labels**, with no timezone conversion or DST correction.

If an older saved run has only its summary, the selected model's first **48** March labels remain viewable in March 1–7. Coverage is explicitly labelled **Older summary preview only**. Other models/later weeks show unavailable traces; no reconstruction or imputation occurs. All real exports inspected in this iteration had full CSVs; the legacy path was tested by temporarily withholding a new run's CSV and restoring it exactly.

Choose **Run comparison** for a fresh Python fit on the same admitted development input. Both experiment modes remain supported. After reloading, use **Run history → Open run** to reopen it, or **View submission reference** to return to the archive.

## Java projection and compatibility

Existing `/api/dataset`, `/api/reference`, `/api/runs`, `/api/runs/{id}` and `/api/runs/{id}/review` response shapes are unchanged. New routes:

- `/api/reference/forecast?model=Tree%20%2F%20calendar&start=2024-03-01&endExclusive=2024-03-08`
- `/api/runs/{id}/forecast?model=Tree%20%2F%20history&start=2024-03-29&endExclusive=2024-04-01`

A missing model parameter defaults to the February selection. An unknown model is HTTP 400. Dates must describe a nonempty slice of at most seven days inside March; April 1 is allowed only as the exclusive end. Invalid dates/ranges are HTTP 400, absent runs 404 and incomplete runs 409. Java serves stored rows, computes residuals/absolute errors, and validates export columns, finite values, hourly timestamps, unique keys, common model populations, summary counts/errors and legacy-preview agreement. An inconsistent export is HTTP 409, rather than a silent preview fallback. Responses include per-model coverage, slice missing hours, evidence type, units and timestamp convention. Python owns all fitting and selection.

## Build and audit

Reuse installed Node dependencies and project-local Maven:
```sh
bash build-workbench.sh
```
The build type-checks React, compiles Java with `--release 21`, embeds `frontend/dist` directly, and replaces `app/workbench.jar`. Maven runs offline using the provisioned cache. Missing tools/dependencies fail explicitly; provisioning them is a separate action. Node and Maven are needed only to rebuild.

```sh
python3 tests/audit.py
AAT_URL=http://localhost:8081 python3 tests/review_audit.py
AAT_URL=http://localhost:8081 python3 tests/forecast_audit.py
```
The numerical audit uses only the standard library and checks 2,183 source rows, 2,138 eligible targets, all saved predictions, 40 model-fold scores, 722 March targets and February selection. Tree/calendar March MAE remains 36.1530 kW; Tree/history is 35.7680 kW. `forecast_audit.py` independently checks every served March row against the raw exports, validates rejected requests and exercises a summary-only run. It creates one real comparison run, temporarily withholds only that run's CSV and restores it in `finally`.

The browser audit reuses existing Playwright from the baseline environment **without modifying the baseline** and installed Chrome (override with `CHROME`):
```sh
../SML_Workbench/.venv/bin/python tests/forecast_browser.py
AAT_URL=http://localhost:8081 CHROME='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' ../SML_Workbench/.venv/bin/python tests/http_audit.py
```
These require permission to launch Chrome outside a restricted sandbox. `forecast_browser.py` saves screenshots/receipts under `audit_forecast_20261130/`, tests native selectors, keyboard focus and range keys, phone layout, new-run execution, reload/reopening and preview/unavailable states. Native select popup arrow-key behavior in headless Mac Chrome was inconclusive; selectors were changed through Playwright's native `select_option`, with Tab focus and slider keys independently exercised. This is not a screen-reader acceptance audit.

Starting identities, prediction inventory, retained failure logs, independent row receipts, visual captures and final checks are in `audit_forecast_20261130/`. `AUDIT.md` and `audit_20261130/` describe earlier baseline checks and retain their historical scope. No new submission copies or archives are produced.

For scientific context read `report/SML_AAT_Report.pdf`, `report/SML_AAT_Presentation.pptx`, `data/PROVENANCE.md` and `engine/study.py`. The notebook and engine CLI remain available; use a compatible pinned environment for an explicitly requested refit. Hosting and GitHub are deferred.
