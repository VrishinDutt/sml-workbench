# Dependency findings and reversible consolidation

Original candidate stays at `/Users/vrishin_dutt/Documents/Academics/SML_Final/03_Application/repository`. Maintained Git source is intended for `/Users/vrishin_dutt/Documents/Academics/GitHub/sml-workbench`. Canonical academic root is `/Users/vrishin_dutt/Documents/Academics/Semester_V/SML/`, with `Deliverables`, `Hosting`, `Release_Control`, `Repository`.

`migrate.py prepare` creates only the four organizational directories and preparation notes. `plan` reports the exact paths and invariants. Neither migrates anything. `apply`, deferred until after commit and acceptance, performs a local Git clone without hard links, verifies every tracked byte, copies the prebuilt JAR, and supplies compatibility links to retained runtime directories. Original candidate, database, history, launchers, research evidence and archived manifests remain in place. No source directory is renamed or deleted.

```sh
python3 release-control/migrate.py prepare
python3 release-control/migrate.py plan
# Only after companion acceptance/commit, at the migration gate:
python3 release-control/migrate.py apply
# Reversible; rejects modified maintained source and retains the copied repo in quarantine:
python3 release-control/migrate.py rollback
```

Findings from current source and disk:

| Dependency | Consequence and handling |
|---|---|
| `launch-candidate.sh` uses its directory for `AAT_ROOT`, `runs/`, `app/workbench.jar` and `.local/pgdata` | Preserve original path; the canonical `Repository/launch.sh` delegates to the original launcher. |
| `start.sh` delegates to candidate launcher; stop checks `-Daat.release.root=$PWD` | Preserve accepted launch/stop files and original process identity. Use original stop path. |
| `.venv` absent in current candidate | Existing demonstration wrapper falls back to `Semester_V/SML_Workbench_Iteration/.venv`; migration checks and links that interpreter. No environment is rebuilt. |
| Native PostgreSQL path identity check compares `show data_directory` to `$PWD/.local/pgdata` | Direct launch from the copied repository will refuse the linked old cluster. Use the compatibility wrapper. Moving/rebinding PostgreSQL is deliberately a separate future operation. |
| PostgreSQL 16 default `/opt/homebrew/opt/postgresql@16/bin`; default port 55435 | Override `AAT_PG_BIN` as needed; preserve password and cluster. Do not attach multiple apps to it. |
| Java 21 default Temurin absolute installation | Override `AAT_JAVA_HOME`; prebuilt app remains portable with compatible toolchain. |
| `build-workbench.sh` supports `AAT_MAVEN`; Maven offline cache required | Reuse only for an authorized workbench rebuild. No JAR rebuild needed for static companion. |
| Current full Compose explicitly names `sml_final_candidate` | Named volumes remain `sml_final_candidate_db_data` and `sml_final_candidate_runs`. Do not change identity on migration. Historical `sml_workbench_container` volumes are distinct. |
| Legacy `compose.yaml` derives its project identity from folder | If intentionally reused later, specify its original `-p` identity explicitly. Never infer that the moved folder should create replacement volumes. |
| Accepted README refers to `../../05_Release_Manifest/SML-P01` and original demonstration fallback is sibling-relative | Those links retain historical scope; new canonical docs and compatibility wrapper give current paths. Private extraction uses a separate portable wrapper and preserves the original wrapper under `Original/`. |
| `report/build.py`, notebook and historical release scripts include old locations/commit assumptions | Retain for provenance; do not rerun historical seal/build tools or rewrite their manifests. |
| Repository currently contains no tracked symlinks | Reconciliation uses Git archive and refuses symlink entries instead of silently archiving links. Unclassified external symlinks also fail closed. |
| New release tools require the original accepted collection after Git source moves | They detect the original SML_Final collection, with `SML_ACCEPTED_COLLECTION` as an explicit override. The original collection is preserved; no silent sibling-relative lookup is required from the maintained clone. |

Apply preflight refuses a dirty checkout, changed protected baseline, existing destination, missing provisioned interpreter, wrong cluster version or existing migration receipt. Rollback verifies owned links, wrapper hash, copied commit and clean Git status; it renames the maintained clone to a quarantine path, removes only its owned compatibility links/wrapper and leaves the original candidate intact. Disk-space and live process inspection remain operator checks before any later database move. No migration apply/rollback is executed in this task.
