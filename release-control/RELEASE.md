# Private release reconciliation

`reconcile.py prepare` builds a reviewable private draft without changing any old manifest/archive or publishing a pointer. Accepted Git source is materialized using `git archive 733f846`; the companion and current release tools are explicitly labelled an uncommitted overlay. It includes the accepted prebuilt local application, candidate run exports, academic submission/demonstration, statistical receipts, complete original release-control collection, original hosting payload, historical database dump and paired historical export archive, and the static companion/provenance. It preserves originals, including prior manifests and archives, byte for byte. Do not publish this private collection.

```sh
python3 release-control/reconcile.py prepare
# Exact output paths are in release-control/work/last-reconciliation.json.
python3 release-control/reconcile.py verify --directory /absolute/path/to/extracted/SML
```

Each draft gets a new immutable directory name, tar.gz, per-file SHA-256/size/mode manifest and independent clean extraction under `/private/tmp`. The embedded verifier runs from the extraction without depending on the source Git checkout. This proves archive identity and source materialization, not fresh-machine launch or PostgreSQL restoration. Original statistical computations are never executed.

After copying maintained Git source, release tools locate the retained original `~/Documents/Academics/SML_Final` collection. Set `SML_ACCEPTED_COLLECTION=/absolute/path/to/the/accepted/collection` only if that private collection has separately been restored elsewhere; this is an engineering-path override, not a public build environment requirement.

Exclusions are explicit: `.git` is replaced by materialized accepted Git source; `.venv`, `node_modules`, `__pycache__`, `.DS_Store` are machine-dependent caches. The live `.local` directory includes credentials and an active-capable cluster: copying it is not a consistent database backup. It remains untouched at source. Finalization requires verified logical backups instead. Prior release authoring/rendered build artifacts remain included; they are not discarded as generic caches. No original source, document, archive, database or export is deleted.

Private backup restoration:

1. Verify the comprehensive manifest. Keep archives private; they are not encrypted by this tooling. Do not restore over original clusters/volumes.
2. Provision PostgreSQL 16 at a new dedicated location/port. Set an appropriate new local credential outside the archive; original credentials are intentionally excluded.
3. Inspect a custom-format backup: `pg_restore --list <accepted.dump>`. Restore into a new empty dedicated database: `pg_restore --no-owner --no-privileges --dbname=<new_database> <accepted.dump>` with connection settings supplied locally. Verify saved run IDs/counts against the paired export manifest and accepted receipts before launching any app. Launch recovery can mark incomplete runs FAILED; inspect first.
4. Extract the paired run export archive into an isolated folder, validate every hash, then attach that `runs/` tree to the same restored database. Native and Docker histories must not be mixed.
5. Historical `iteration_native_history_20261202.dump` and `historical_run_exports_20261202.tar.gz` are already present in `SML_Historical_Archive`; their prior receipt reports eight restored run IDs. That historical restoration is recorded evidence, not a new restoration performed by this task.
6. Current candidate and Docker volume history are retained at source. Fresh candidate logical dump/paired export backup and complete Docker-history backup acceptance are prerequisites for final publication. This task neither starts Docker nor copies a live cluster. Use existing accepted backup/export procedures or a separately authorized consistent snapshot, and independently verify restoration before setting those acceptance fields true.

After human and production acceptance, copy `acceptance.example.json` to a private path such as `/private/tmp/sml-r01-acceptance.json`. Record the accepted source commit, matching deployed commit/URL, successful single-managed-browser production regression receipt, explicit human visual acceptance, acknowledged academic metadata and verified candidate/historical/Docker backup pairs. Do not mark unresolved gates true merely to run finalization.

Exact finalization command, from the original repository root:

```sh
python3 release-control/reconcile.py finalize \
  --acceptance /private/tmp/sml-r01-acceptance.json \
  --output "$HOME/Documents/Academics/Semester_V/SML/Release_Control/releases" \
  --canonical "$HOME/Documents/Academics/Semester_V/SML"
```

The finalizer rebuilds and verifies the static payload, requires a clean committed descendant of `733f846`, checks the production regression receipt against every output file hash, requires all explicit acceptance/backup gates, rematerializes committed Git source, builds and verifies a new private collection and clean extraction, then atomically writes `Release_Control/CURRENT_RELEASE` as its last operation. Previous pointers are preserved under timestamped names. A failed gate publishes no pointer. The finalizer performs no commit, push, deploy, model fit or source migration. No CURRENT_RELEASE is published during SML-H01/R01.

If rollback is needed after a future finalization, first verify the previous release archive/manifest, then restore the preserved previous pointer by an atomic rename/copy operation after operator acceptance. Hosting rollback and repository/database migration are independent operations; see DEPLOYMENT.md and MIGRATION.md.
