# Research: dbt lineage

> Superseded for the current pins, the relation types and the status of GAP-021 and GAP-022 by spec 014 (`specs/014-dbt-iris-revalidation/`, dbt-iris 2.1.0). This document is history and is not rewritten.

Decisions for [spec.md](spec.md). SPIKE-05 ran on 2026-11-28 on `latest-em` 2026.1 (Build 234U) with the
fixtures at catalog v5, OpenMetadata 2.1.1 (server built from the overlay) and the connector of specs
000–006. **Every result below is from `latest-em` only**; `latest-cd` and `latest-preview` are covered by
the matrix (R8) and by the gap reproductions (R9).

**Gates (closed 2026-11-28)**: T001 — SPIKE-05 review by Henrique Dias, 2026-11-28, outcome "no change"; he also accepted GAP-021, GAP-022, the pins and `tableType` Regular. T002 — catalog v6 with `Analytics` approved by the fixture owner, 2026-11-28, with the conditions recorded in data-model "Fixture catalog v6".

**Correction (T020, 2026-11-28)**: SPIKE-05 and the first plan said that dbt-iris 1.9.2 alone "cannot import
`intersystems_iris`" and that the official driver "fixes it". That is not what happens: the wheel vendors
`intersystems_iris`, `irisnative` and a stub `iris` (no declared dependency, no version), `dbt debug` connects,
and the official 5.4.1 wheel has no `intersystems_iris` package at all (only `iris` and `irisnative`). The `iris`
and `irisnative` paths collide: `iris/__init__.py` and `irisnative/_IRISNative.py` differ, `irisnative/__init__.py`
is identical, and the last package installed wins. With the official pin the dbt-iris stub was the file left in
place, so the pin did not make `import iris` work and only mixed two sets of files (corrected again 2026-11-28 after a
review, and the pin was dropped). FR-006, GAP-022 and the docs were
rewritten accordingly. Reproduced on `latest-em`, `latest-cd` and `latest-preview`.

## R1 — SPIKE-05 outcome

- **Decision**: no connector code for dbt. FQNs match through ADR-0004 as they are.
- **Evidence**:
  - dbt-iris has no `database` key in its profile; `namespace` is an alias of `database`. With
    `namespace: USER`, every model and source node in the manifest and the catalog has `database = USER`
    and the exact-case schema.
  - OpenMetadata's dbt ingestion (local artifacts, service name only) matched 2 models and 3 sources to
    `iris_test.USER.<Schema>.<Table>`. It created the 4 expected edges, all with source `DbtLineage`, and
    put the model and column descriptions on the model tables with `dataModel.modelType = DBT`. The 3 dbt
    tests became test cases with status `Success`. `Clinic.Patient` and `Billing.Patient` stayed
    distinct.
  - The same held for `omd_reader` once it could read `Analytics` (separate service `iris_reader`).
  - Without that grant, metadata ingestion as `omd_reader` has no `Analytics` tables. The dbt workflow
    then reports one or more warnings per model table ("Unable to find the table
    '<service>.USER.Analytics.patient_balance' in OpenMetadata…"): 5 warnings for 2 tables, 0 errors.
- **Alternatives considered**: none; ADR-0011 already decided native dbt ingestion.

## R2 — Where the model relations come from in CI

- **Decision**: the fixture loader creates `Analytics.patient_balance` and `Analytics.stg_active_patient`
  itself, with literal `CREATE TABLE … AS SELECT` statements whose `SELECT` is the model's SQL with the
  sources written out. It is catalog v6. Both are tables, as dbt-iris builds them (R6, GAP-021).
- **Rationale**: dbt does not run in the matrix (spec FR-004), and the models can only match if their
  relations exist when the metadata is ingested. The loader already owns every fixture object and
  recreates it on each load.
- **Drift guard**: the artifact check (R7, part A) compares the catalog artifact's columns (name, order,
  type) and the loader's tables in the cell. A model change without a loader change, or the reverse,
  fails on every cell.
- **Alternatives considered**:
  - running dbt in each cell: rejected. It puts a community package, its own venv and about 240 MB of
    downloads in every job;
  - the loader reading the compiled SQL from dbt's output: rejected. It couples the loader to an
    uncommitted build directory, and the compiled SQL is dbt-iris's, not the model.

## R3 — Reader access to `Analytics`

- **Decision**: the loader runs `GRANT SELECT ON SCHEMA Analytics TO omd_reader, omd_reader_dict` on every
  load, with the other schema grants (`READER_SCHEMAS` gains `Analytics`). The two tables go into
  `EXPECTED["objects"]`, `["columns"]`, `["rows"]` and `["reader_tables"]`. The existing self-check
  then covers them with no new check id: C1 objects, C2 columns, C5 rows, and C8/C9 reads by both
  readers. The row counts are computed in `seed.py` from `clinic_rows()`; `expected.py` imports
  `seed.py`, so the reverse would be circular.
- **Existing tests that see `Analytics`**: `test_access.py`, `test_types.py` and `test_vector.py`
  iterate `READER_SCHEMAS` against `EXPECTED`, so they include the two tables once `EXPECTED` has
  them. All three are run as an acceptance check of the fixture change.
- **Evidence (SPIKE-05)**:
  - Without it, both readers get `SQLCODE -99` and do not list the schema.
  - A schema grant succeeds even before the schema exists.
  - It survives dbt dropping and recreating the relations, and the schema disappearing after its last
    table is dropped (GAP-009).
  - A fixture reload recreates the reader users, which drops any grant made by hand or by dbt. That is why
    the loader must own it.
- **Pending**: the fixture owner's confirmation (Henrique Dias). If he disagrees, only R2, R3 and the
  fixture rows of [data-model.md](data-model.md) change.

## R4 — The committed artifacts

- **Decision**: commit only `manifest.json`, `catalog.json` and `run_results.json`, under
  `overlay/ingestion/tests/integration/iris/data/dbt/`. They sit inside the OpenMetadata tree, next to the
  loader, so the integration test runs upstream without this repository (the ADR-0012 reasoning for the
  loader). dbt's own build output stays in the git-ignored `fixtures/dbt/target/`.
- **Clean-up before commit**, done by the regeneration command (R5):
  - `run_results.json` keeps the **build's** results. `dbt docs generate` overwrites it with its own
    (`args.which = generate`, test status `success` instead of `pass`), so the command saves the build's
    copy and restores it afterwards;
  - absolute host paths in `run_results.json` `args` (project, profiles and log directories; 3 in the
    spike) are replaced with paths relative to `fixtures/dbt`. The manifest and the catalog have none;
  - anonymous usage statistics are off (`DBT_SEND_ANONYMOUS_USAGE_STATS=false`), so the manifest's
    `metadata.user_id` should be null. SPIKE-05 did not check that, so part A check 6 does.
- **Size**: the manifest is about 550 KB, mostly dbt's 469 built-in macros; the other two are under 10 KB.
  It is kept whole. OpenMetadata parses it with its own parser, and a trimmed manifest would be our own
  format.
- **Alternatives considered**:
  - a `target/` directory committed under `fixtures/dbt/`: rejected. The test could not run upstream, and
    the directory also holds compiled SQL and a pickled graph;
  - generating the artifacts in CI: rejected (R2).

## R5 — Regeneration command

- **Decision**: `make dbt-artifacts` runs `fixtures/dbt/build-artifacts.sh` against a loaded fixture
  instance (the same `IRIS_HOST`, `IRIS_PORT` and `PORT` defaults as `make iris-seed`). In order, the
  script:
  0. runs the fixture loader against the same instance and stops unless it prints `FIXTURES OK v6`. That
     guard keeps dbt off any instance that is not a fixture instance at the right catalog (spec edge
     case), and it leaves the fixtures in a known state;
  1. creates `fixtures/dbt/.venv` with `uv venv` (Python 3.11) if missing, and installs
     `fixtures/dbt/requirements.txt`;
  2. runs `dbt build`, then saves `target/run_results.json`;
  3. runs `dbt docs generate`;
  4. writes the three artifacts, with the saved run results and the path clean-up of R4, into
     `.om/ingestion/tests/integration/iris/data/dbt/`.

  The developer then runs `make om-export`, as for every overlay file.
- **Profile**: a committed `fixtures/dbt/profiles.yml` reads host, port, user and password through
  dbt's `env_var(...)`, with the fixture defaults (`127.0.0.1`, `11972`, `_SYSTEM`, `SYS`: test-only
  credentials, as in the fixture catalog) and `namespace: USER`, `schema: Analytics`. The script sets
  `DBT_PROFILES_DIR`. One file, not an example to copy.
- **Schema name**: the project's `generate_schema_name` macro returns the configured schema as-is, so the
  models land in `Analytics` and not `Analytics_Analytics`.
- **Timing (SPIKE-05)**: `dbt build` 3 s, `dbt docs generate` 2 s. A cold venv install took under a
  minute with the uv cache warm. SC-006 (under 5 minutes) holds.
- **Alternatives considered**: a Python entry point — rejected; the steps are four shell commands, and
  the venv is outside the connector's.

- **Measured (T016, `latest-em`, 2026-11-28)**: a fresh `fixtures/dbt/.venv` (uv cache warm) plus loader, `dbt build`
  and `docs generate` took 48 s (limit 5 min). A second run with no change differed only in the allowed
  fields. `fixtures/dbt/.venv` has no `sqlalchemy-iris`. `.om/env` has `dbt-core` 1.11.16, `dbt-adapters` 1.24.5
  and related packages that OpenMetadata's own lock brings in; it has no `dbt-iris`, and this spec adds only
  `collate-dbt-artifacts-parser`. The "no `dbt-*` package" wording of T016 is read as "no dbt-iris and no
  `sqlalchemy-iris` in `.om/env`".

## R6 — dbt environment and pins

- **Decision**: `fixtures/dbt/requirements.txt` pins exactly `dbt-core==1.12.7`, `dbt-adapters==1.24.6`
  and `dbt-iris==1.9.2`, which SPIKE-05 resolved and ran
  (`uv pip install -r requirements.txt`). Transitive packages are not pinned. That is enough while the
  artifacts are committed, because CI never installs this environment. `fixtures/dbt/.venv/`,
  `target/`, `logs/` and `dbt_packages/` are git-ignored.
- **Rationale**:
  - dbt-iris caps nothing above `dbt-core>=1.8.0`, so an unpinned install takes the newest 1.x; dbt also
    prints a "dbt v2 is available" banner;
  - dbt-iris imports `intersystems_iris.dbapi._DBAPI` and ships its own copy of it instead of declaring the
    driver (GAP-022). The official wheel has no `intersystems_iris` package and its `iris` and `irisnative`
    files collide with the copy, so the official driver is not installed in this environment;
  - dbt-iris uses DB-API only, so no SQLAlchemy dialect, official or community, is installed
    (ADR-0002 holds in both environments).

## R7 — Tests

- **Part A, every cell, no server** (`test_dbt.py`, marker `iris`). It reads the three artifacts with
  OpenMetadata's own parser (`collate_dbt_artifacts_parser.parser.parse_manifest`, `parse_catalog`,
  `parse_run_results`, as `dbt_service.py` does) and checks:
  1. every model and source names `database = USER`, its schema and its name, and that relation exists
     for the cell's login in `INFORMATION_SCHEMA.TABLES` (readers included, through R3);
  2. each model's catalog columns equal the IRIS columns of its relation, in name, order and SQL catalog
     type (the R2 drift guard);
  3. the models' `depends_on` gives exactly the four edges of spec FR-011;
  4. each model and each documented column has its description;
  5. the three tests are `pass` in the run results, which are the build's (`args.which = build`);
  6. no absolute host path appears in any artifact, and the manifest's `metadata.user_id` is null.
- **Part B, needs a server** (same file, `needs_server`, skipped in CI with the reason, as spec 002's
  workflow test). It runs, for `admin` and `reader`:
  1. metadata ingestion of `Clinic`, `Billing` and `Analytics` to a dedicated service (`iris_test_dbt`,
     hard-deleted at the end);
  2. dbt ingestion with the committed artifacts;
  3. assertions on the FQN matches and the count of tables, the four edges upstream and downstream,
     descriptions and `dataModel`, the three test cases and their `Success` status, and a second run
     changing nothing;
  4. US4: metadata with `Analytics` excluded, dbt ingestion, and each model table named in a status
     warning, with the run completing.
- **Reuse**: part B imports only `_run` from `test_metadata_core.py`. Shortcut: a cross-module import of
  a test helper; move it to a shared module if a third file needs it. It does not reuse spec 002's
  `_workflow_config`, which builds only a `DatabaseMetadata` source, or its `om` fixture, which cleans
  only `iris_test`. `test_dbt.py` has a small metadata-config and dbt-config builder, and an `om_dbt`
  fixture that hard-deletes `iris_test_dbt` before and after each test.
- **US4 warning text**: the unmatched-model warning is OpenMetadata's own message ("Unable to find the
  table …"), not an `IRIS-*` code, so the test asserts only the FQN in it.
- **No users or grants in tests** (spec FR-019): US4 uses the schema filter, not a revoke. The repo-rules
  check already enforces this.
- **Run, 2026-12-01 (T019)**: `latest-em` (IRIS 2026.1 Build 234U), local server
  `openmetadata-iris/openmetadata-server:2.1.1-iris` (server and client 2.1.1), ingestion-bot token.
  `pytest tests/integration/iris/test_dbt.py -m iris`: **8 passed as `admin`, 8 passed as `reader`**
  (part A 6/6, part B 2/2). Shown: the 5 tables are matched by FQN (`iris_test_dbt.USER.<schema>.<table>`),
  4 `DbtLineage` edges, model and column descriptions, `dataModel` DBT, `stg_active_patient` a regular table
  (GAP-021), 3 test cases `Success`, a second run changing nothing, and with `Analytics` excluded one
  "Unable to find the table" warning per model FQN. No connector mapping change was needed (FR-015).
  - Prerequisites: OpenMetadata's dbt source finds tables through the **search index**, so part B needs
    Elasticsearch up. With it down, every lookup logs "Elasticsearch search failed" and then "Unable to find
    the table …", the dbt run processes nothing, and the US4 test passes for the wrong reason.
    `OM_HOST_PORT` must be a full URL (`http://localhost:8585/api`); `localhost:8585` is refused by the client
    ("is not an http*:// URL").
  - Test fixes found by the run (test code only, no product code): `_upstream` kept the namespace out of the
    FQN it compared (`split(".", 1)[1]`, not `split(".", 2)[2]`); `_test_cases` now lists with
    `includeAllTests=true` (the dbt tests are column-level, and the table link alone returns none), asks for
    `testDefinition` and `testSuite` (the model requires them), and returns a list, not a generator.

## R8 — Test environment and matrix

- **Decision**: add `collate-dbt-artifacts-parser` to the `want` list of `scripts/om-test-deps.sh`, so it is
  installed at the `uv.lock` pin (0.1.5) with the other IRIS test dependencies, by `om-import` and in every
  cell. Without it, OpenMetadata's dbt workflow fails before reading any node (SPIKE-05: "No module named
  'collate_dbt_artifacts_parser'"), and part A cannot parse.
- The matrix already runs `pytest tests/integration/iris -m iris` in every cell, so part A runs on 9
  cells with no workflow change. dbt itself never runs in CI.

## R9 — Gap Report

- **Decision**: add, with component `dbt-iris` and found in spec `007-dbt-lineage`:
  - **GAP-021**: `view` models materialized as tables. `iris__create_view_as` runs
    `create table {{ relation }} as {{ sql }}`, with the `create or replace view` line commented out.
    Reproduction: `dbt build` in `fixtures/dbt`, then `INFORMATION_SCHEMA.TABLES` shows `BASE TABLE`
    for `Analytics.stg_active_patient`, and `INFORMATION_SCHEMA.VIEWS` has no row for it.
  - **GAP-022**: an unversioned vendored copy of the driver. Reproduction: in a fresh venv, `dbt-iris==1.9.2`
    alone passes `dbt debug`, lists no driver package, and `import iris` fails (the stub needs `IRISINSTALLDIR`).
- **Tracks**: the reproductions are rerun on `latest-em`, `latest-cd` and `latest-preview` during
  implementation (the three images are already local). Both gaps are in dbt-iris, not in IRIS, so they
  are expected on every track. A track not run is written "not tested".
- `Upstream` stays "not raised yet" until both developers agree.

## R10 — Docs and ADR

- ADR-0011: the status says "confirmed by SPIKE-05 in spec 007". The consequences gain GAP-021 (view
  models are tables) and GAP-022 (dbt-iris vendors an unversioned copy of the driver).
- README, in "Running tests": `make dbt-artifacts`, its separate environment, and the `make om-export`
  step after it.
- The note for spec 008 is the "For spec 008" section of [quickstart.md](quickstart.md).
- Catalog v6 is documented in this repository only, by the loader's `VERSION_HISTORY` and `EXPECTED` and
  by [data-model.md](data-model.md), which includes the expected entities (spec FR-009). GAP-021 and GAP-022
  are recorded in `GAP-REPORT.md` only, whose numbering gives the next free id (GAP-023). The planning repository is frozen
  (user decision, 2026-11-28) and is not updated.
