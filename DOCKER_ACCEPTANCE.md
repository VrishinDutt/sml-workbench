# Docker acceptance — 30 November 2026

PASS in `/Users/vrishin_dutt/Documents/Academics/Semester_V/SML_Workbench_Iteration`.
Docker Desktop was already installed and running; no first-run action was needed.
Docker client/server: 29.9.3; Compose: v5.7.1; Linux aarch64.

## Build and runtime

Reused the existing multi-stage Dockerfile, build-context allowlist and Compose
services. `docker compose --env-file .local/container.env -f
compose.workbench.yaml up -d --build --wait` passed using the existing build
cache. The Compose file now declares project name `sml_workbench_container`.
Both services are healthy. Only `127.0.0.1:8082:8080` is published;
PostgreSQL 16 has no host port. The application runs as UID/GID 10001.
React's document and both embedded assets returned HTTP 200.

Runtime: Temurin Java 21.0.13, Python 3.12.3, NumPy 2.3.5, pandas 2.2.3,
SciPy 1.17.0 and scikit-learn 1.8.0. All Python package versions match
`requirements.txt` exactly. The existing container database password was
retained in `.local/container.env`, mode 0600, excluded from Git.

## Container tests and persistence

- Inside app: `tests/audit.py` PASS — 2,183 input rows, 2,138 eligible targets,
  40 model-fold scores, 722 common March targets, February pick Tree / calendar.
- Inside app: `tests/review_audit.py` PASS — archived reference, fresh completed
  history run, selection/ranking, score rows, admitted dates, idempotent retry
  and conflicting ID rejection.
- Completed run: `d23fb8a7-8ebe-4805-a4c0-0fa0bf82c209`.
- Inside recreated app: numerical audit of that run's own exports PASS —
  25 model-fold scores, 722 common March targets, pick Tree / history.
- Recreated only app with `up -d --no-deps --force-recreate --wait app`.
  App container changed from `3b3aa7a6dc6d` to `249ea35c356c`.
  Database container remained `7de5538192c3`.
- The same run remained COMPLETED in history. Its run JSON, review and
  seven-day stored-export forecast (168 points) reopened identically over HTTP.
  All nine export/log files retained identical SHA-256 hashes.
- Run predictions CSV SHA-256:
  `249af4579108472f7b7f8b9b313e814cc151023a9b285fb33d9005e8c3afd75d`.
- Both mounts remained the same: `sml_workbench_container_db_data` at
  `/var/lib/postgresql/data`, and `sml_workbench_container_runs` at
  `/opt/workbench/runs`. No volumes were deleted.

Full before/after run JSON, export hashes and container identities are retained
locally in `.local/docker-persistence-before.json` and
`.local/docker-persistence-after.json`; generated runs and local receipts are
excluded from the source commit.

## Preservation and delivery scope

Native Java PID 29457 remains listening on 127.0.0.1:8081; its run-history
response hash is unchanged across container recreation. All 52 protected
existing source/submission files matched the hashes recorded before this work,
including current Java/React/Python source, tests, evidence, reports, notebook,
patch files and selected original-submission files. Existing local edits were
retained. Only Docker configuration, documentation and Git exclusions changed.
The original sibling submission's entire SHA256 manifest also passed: 45/45 files.

The Mac accepted `open http://127.0.0.1:8082`. Browser automation was unavailable
(`The browser access host is unavailable`), so this session establishes
container/API/export acceptance and asset delivery, without a new visual or
accessibility audit. Earlier native browser evidence remains historical.

No ChatGPT download, archive, duplicate project, GitHub push or hosted deployment
was made. Source and admitted reference CSV/JSON evidence are included in the
local source checkpoint; credentials, local databases, generated runs, caches,
compiled frontend/Java assets, and submission binaries are excluded and remain
on disk. See README for launch, recreate and stop commands.
