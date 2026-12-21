# Contract: dbt sample project, artifacts and regeneration command

## `make dbt-artifacts`

| Item | Value |
|---|---|
| Needs | a fixture IRIS loaded at catalog v7 (`make iris-up iris-seed`), `uv`, network for the first venv install |
| Inputs (env) | `IRIS_HOST` (default `127.0.0.1`), `IRIS_PORT` (default `$(PORT)`, 11972), `IRIS_USER` (default `_SYSTEM`), `IRIS_PASSWORD` (default `SYS`) |
| Environment | `fixtures/dbt/.venv`, Python 3.11, from `fixtures/dbt/requirements.txt` only; never `.om/env` |
| Guard | first runs the fixture loader on the same instance; stops (non-zero, nothing written) unless it prints `FIXTURES OK v7` (the current catalog; v7 added only AI objects, outside the dbt project, so the artifacts did not change). Spec 014: the guard is `FIXTURES OK v8` and the venv is rebuilt when its dbt-iris differs from `requirements.txt` |
| Steps | guard → `dbt build` → keep its `run_results.json` → `dbt docs generate` → write the three artifacts |
| Output | `.om/ingestion/tests/integration/iris/data/dbt/{manifest,catalog,run_results}.json`; then `make om-export` |
| Exit codes | 0 written; non-zero: dbt failed (models or tests), or the IRIS instance is unreachable |
| Must not | install anything into `.om/env`; install `sqlalchemy-iris`; write absolute host paths into the artifacts |

## Artifacts

- `manifest.json`: every model and source has `database: USER`. Schemas are `Analytics`, `Clinic` and
  `Billing`, in exact case. Models are `patient_balance` (table) and `stg_active_patient` (view, built as a
  table, GAP-021).
- `catalog.json`: the columns of each model equal the IRIS columns of its fixture table.
- `run_results.json`: from `dbt build` (`args.which = build`); the three tests are `pass`.
- No artifact contains an absolute host path, and the manifest's `metadata.user_id` is null.
- Any change to the dbt project or to the v6 objects regenerates all three, in the same change.

### Allowed diff on regeneration

Regenerating with no project or fixture change may change only these fields:
- `metadata.generated_at`, `metadata.invocation_id`, `metadata.invocation_started_at` and
  `metadata.run_started_at` (when present), in all three files;
- in `manifest.json`: `created_at` of every node, source and macro (dbt stamps the parse time);
- in `run_results.json`: `elapsed_time`, and per result `timing`, `execution_time`, `thread_id` and
  `adapter_response`; the keys of `args` may also come out in another order, with the same content.

Any other change is a real change and is reviewed as one.

## Tests (`overlay/ingestion/tests/integration/iris/test_dbt.py`)

| Part | Runs | Needs | Asserts |
|---|---|---|---|
| A | every matrix cell | `iris_engine` (cell login), the parser from `om-test-deps` | the six checks of research R7, part A |
| B | where `OM_HOST_PORT` and `OM_JWT` are set; skipped in CI with the reason | an OpenMetadata server built from the overlay | FQN matches, 4 edges, descriptions, 3 test cases, idempotence, US4 warnings, as `admin` and `reader` |

Service used by part B: `iris_test_dbt`, hard-deleted before and after each test by `test_dbt.py`'s own
fixture. Part B reuses only spec 002's `_run`.

## Changes with dbt-iris 2.x (spec 014)

Measured by building the sample project with dbt-iris 2.1.0 (`dbt-core` 1.12.8, `dbt-adapters` 1.25.0) over catalog v7, and
comparing the artifacts with the 1.9.2 ones committed by spec 007:

| Artifact | Change |
|---|---|
| all three | `metadata.dbt_version` is `1.12.8` (was `1.12.7`); `metadata.user_id` stays null |
| `manifest.json` | the schema version (`manifest/v12`), the top-level keys, the model node keys and the model `config` keys are the same sets; `stg_active_patient` keeps `config.materialized = view`. Also changed, none of it read by OpenMetadata's model matching: the order of the entries in each model's `depends_on.nodes` and `sources` (same members), 30 macro entries added and 5 dropped (dbt-iris 2.x macros), and every `created_at` and the invocation timestamps |
| `catalog.json` | `stg_active_patient` `metadata.type` is `view` (was `table`); the columns and `database = USER`, exact-case schema are unchanged. Schema version `catalog/v1` is the same |
| `run_results.json` | the view's result is `SUCCESS 0` with `rows_affected` 0 (was `SUCCESS 28`: a view holds no rows when it is created); the schema version (`run-results/v6`) and the other results are unchanged; `dbt build` reports "created sql view model" for `stg_active_patient` |

The allowed regeneration diff above still applies. The loader creates `Analytics.stg_active_patient` as a view from catalog v8,
so each model's relation type in the catalog artifact equals IRIS's `TABLE_TYPE` for it (a part A check).
