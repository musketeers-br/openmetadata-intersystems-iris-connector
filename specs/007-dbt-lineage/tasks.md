# Tasks: dbt lineage

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/dbt-artifacts.md](contracts/dbt-artifacts.md), [quickstart.md](quickstart.md)

**Tests**: required (constitution VI). Tests are written first and seen failing.

**Order**:
1. the two open gates;
2. setup;
3. the fixture v6 group (self-contained);
4. the dbt project and its artifacts;
5. test part A (CI);
6. test part B (server);
7. gap entries;
8. docs;
9. final validation.

**Paths**:
- OpenMetadata files are edited in `.om/` and committed from `overlay/` after `make om-export`; `make om-check` must stay clean.
- Connector tests run from `.om/ingestion` with `.om/env/bin/python`.
- `…/iris-tests/` is short for `.om/ingestion/tests/integration/iris/`.
- Dev-repo files (`fixtures/`, `scripts/`, `Makefile`, `GAP-REPORT.md`, `docs/`, `README.md`) are edited in place.

**Evidence so far**: SPIKE-05, `latest-em` only. Tracks `latest-cd` and `latest-preview` come from the matrix (part A) and from T021.

**Docker**: no task builds, rebuilds or pulls an image. Every task uses the existing IRIS Community images and, for part B, the existing overlay-built server image. Nothing runs `--no-cache`.

## Phase 0: Open gates (record, do not resolve here)

- [X] T001 Gate: SPIKE-05 review by the other developer. Record the reviewer, the date and the outcome on the "Open gate" line of `specs/007-dbt-lineage/research.md`. Accept: the line names the reviewer and says "no change" or lists the changed decisions. If decisions changed, update research.md and plan.md first and re-run `/speckit-analyze` before T003. Implementation may start before it closes (user decision, 2026-11-28). **It blocks T029 and the pull request** (plan, Complexity Tracking)
- [X] T002 Gate: the fixture owner (Henrique Dias) confirms catalog v6, data-model "Fixture catalog v6": the `Analytics` schema, its two tables and `SELECT` on schema `Analytics` for both readers. Record the answer and the date in `specs/007-dbt-lineage/data-model.md`, under the section title. Accept: "confirmed" or the requested change is written there. A requested change edits only Phase 2 (T006–T010) and data-model; no other task changes

## Phase 1: Setup

- [X] T003 [P] Add `collate-dbt-artifacts-parser` to `want` in `scripts/om-test-deps.sh` (research R8), and to the version print loop at the end. Accept: `make om-test-deps` prints `om-test-deps: collate-dbt-artifacts-parser 0.1.5` (the `uv.lock` pin); `.om/env/bin/python -c "import collate_dbt_artifacts_parser.parser as p; p.parse_manifest"` succeeds
- [X] T004 [P] Add `fixtures/dbt/.venv/`, `fixtures/dbt/target/`, `fixtures/dbt/logs/` and `fixtures/dbt/dbt_packages/` to the repository `.gitignore`. Accept: after T015, `git status --short` shows no file under those paths
- [X] T005 [P] Write `fixtures/dbt/requirements.txt` with exactly the three pins of research R6, one per line: `dbt-core==1.12.7`, `dbt-adapters==1.24.6`, `dbt-iris==1.9.2` (the `intersystems-irispython` pin was dropped on 2026-11-28, GAP-022) (FR-006). Accept: in a scratch venv, `uv pip install -r fixtures/dbt/requirements.txt` succeeds; `dbt --version` shows core 1.12.7 and plugin iris 1.9.2; `uv pip list` has no `sqlalchemy-iris` and no `sqlalchemy-intersystems-iris`

## Phase 2: Fixture catalog v6 (self-contained group; only this group changes if T002 asks for changes)

**Goal**: the loader creates the two `Analytics` tables and the reader grant on every load (FR-007, FR-008, FR-009; research R2, R3).

- [X] T006 Add the v6 expectations to `fixtures/iris/test_seed.py`, test first (data-model "Fixture catalog v6"):
  - offline: `CATALOG_VERSION == 6` and `VERSION_HISTORY[6]` exists; `"Analytics" in READER_SCHEMAS`; for both `Analytics` tables, `EXPECTED["objects"]` says `BASE TABLE`, `EXPECTED["columns"]` lists `patient_balance` (`PatientId` integer, `FullName` varchar, `Balance` double) and `stg_active_patient` (`PatientId` integer, `FullName` varchar), `EXPECTED["rows"]` holds the counts derived from `clinic_rows()` (60 and 28 on the current rows), and `EXPECTED["reader_tables"]` contains both; every v1–v5 entry is unchanged;
  - live: the two tables exist after a load, and both readers can `SELECT COUNT(*)` from both.

  Run `pytest fixtures/iris/test_seed.py` against a `latest-em` container loaded at v5 and see the new tests fail
- [X] T007 In `…/iris-tests/data/seed.py`:
  - add a `DERIVED` list with the two `CREATE TABLE Analytics.<name> AS SELECT …` statements of data-model, and run it in `_create()` after `ROWS` and before the users and grants (the tables need the rows);
  - if IRIS refuses the first `CREATE TABLE` with an absent-schema error (`SQLCODE -473`), add `CREATE SCHEMA Analytics` before them, as for `Scratch`;
  - put both tables first in `CLEANUP_TABLES`;
  - add `"Analytics"` to `READER_SCHEMAS`;
  - set `CATALOG_VERSION = 6` with the `VERSION_HISTORY[6]` text of data-model;
  - add both tables to `EXPECTED["objects"]` (`BASE TABLE`), `EXPECTED["columns"]`, `EXPECTED["rows"]` and `EXPECTED["reader_tables"]` (no `constraints` entry: the tables have none);
  - compute the two row counts **inside `seed.py`** from `clinic_rows()`: `patient_balance` is the number of `Clinic.Patient` rows, and `stg_active_patient` is the number of distinct `PatientId` with at least one encounter where `Active = 1`. No literals, and no import from `expected.py`, which imports `seed.py`.

  Do not change any v1–v5 statement. Accept: the offline tests of T006 pass
- [X] T008 Check that the existing self-check covers v6 through `EXPECTED`, with no new check id (no C13): C1 objects, C2 columns, C5 rows, and C8/C9 reads by both readers through `reader_tables`. Accept: a load prints `PASS` lines for both `Analytics` tables under C1, C2, C5, C8 and C9. After `DROP TABLE Analytics.patient_balance`, a self-check fails naming `C1` and that table
- [X] T009 [P] Optional: if a spec 007 test needs the `Analytics` row counts, read them from `seed.EXPECTED["rows"]`. Do not add them to `expected.py`. Accept: no new literal row count anywhere in the test package (not needed: no spec 007 test reads the counts yet)
- [X] T010 On `latest-em`, run `make iris-up iris-seed` twice. Then run `pytest fixtures -q` and `make test-cell TAG=latest-em LOGIN=reader`. Then run `make py_format` in `.om/ingestion`, `make om-export`, and `make om-check`. Also run, as `admin`, `reader` and `reader_dict`, `test_access.py`, `test_types.py` and `test_vector.py`, which pick `Analytics` up through `READER_SCHEMAS`. Accept: both loads print `FIXTURES OK v6`; the fixture tests, those three suites and the other existing integration tests (specs 001–006) pass; `om-check` reports no diff

**Checkpoint**: fixtures v6 load and self-check on `latest-em`; nothing else changed.

## Phase 3: Sample project and artifacts — User Story 3 (Priority: P2, built first because US1, US2 and US4 test against its artifacts)

**Goal**: the sample dbt-iris project, its separate environment and `make dbt-artifacts` (FR-001..FR-006).

**Independent Test**: quickstart Q3: `make dbt-artifacts` on a v6 instance writes three artifacts, and the part A test passes with them.

- [X] T011 [US3] Create the sample project in `fixtures/dbt/` per data-model "Sample dbt project" (FR-001..FR-003):
  - `dbt_project.yml`: project and profile `iris_fixture`, `+schema: Analytics`;
  - `profiles.yml`: `type: iris`, `namespace: USER`, `schema: Analytics`, `threads: 1`; `host`, `port`, `user`, `pass` from `env_var('IRIS_HOST', '127.0.0.1')`, `env_var('IRIS_PORT', '11972')` (cast to int), `env_var('IRIS_USER', '_SYSTEM')`, `env_var('IRIS_PASSWORD', 'SYS')`; a comment saying the credentials are test-only;
  - `macros/generate_schema_name.sql`: returns the custom schema unchanged;
  - `models/sources.yml`: sources `clinic` (`Patient`, `Encounter`) and `billing` (`Patient`), identifiers quoted;
  - `models/stg_active_patient.sql` and `models/patient_balance.sql`: the `SELECT`s of data-model, with `source()`;
  - `models/schema.yml`: the descriptions and tests of data-model.

  The `SELECT`s must equal the loader's `DERIVED` statements of T007. Accept: with the T005 venv and a v6 instance, `DBT_PROFILES_DIR=fixtures/dbt dbt debug --project-dir fixtures/dbt` shows `database: USER`, `schema: Analytics`, and "Connection test: OK"
- [X] T012 [US3] Write `fixtures/dbt/build-artifacts.sh` (`set -euo pipefail`) per contract "make dbt-artifacts" and research R4, R5. It:
  0. guard: runs the fixture loader (`$(FIXTURES_PYTHON) fixtures/iris/seed.py` with the same `IRIS_HOST` and `IRIS_PORT`), and stops with a non-zero exit unless its last line starts with `FIXTURES OK v6`. That way dbt only ever runs against a fixture instance at the right catalog;
  1. creates `fixtures/dbt/.venv` with `uv venv --python 3.11` if missing and installs `requirements.txt`;
  2. exports `DBT_PROFILES_DIR`, `DBT_SEND_ANONYMOUS_USAGE_STATS=false` and `NO_COLOR=1`;
  3. runs `dbt build`, then copies `target/run_results.json` aside;
  4. runs `dbt docs generate`;
  5. writes `manifest.json`, `catalog.json` and the saved `run_results.json` into `.om/ingestion/tests/integration/iris/data/dbt/`, replacing every absolute path under the repository root in `run_results.json` with a path relative to `fixtures/dbt`.

  Add `dbt-artifacts` to the `Makefile` section `# --- 001: test harness ---` and to `.PHONY`, passing `IRIS_PORT=$(PORT)`. Accept: `bash -n` passes. On failure of the guard or of any dbt step, the script exits non-zero and writes nothing. Against an instance at another catalog version, it stops at the guard
- [X] T013 [US3] Write `fixtures/dbt/README.md`. It covers what the project is (the spec 007 fixture), `make iris-up iris-seed` then `make dbt-artifacts` then `make om-export`, why the environment is separate (ADR-0002, ADR-0011, GAP-022), that `view` models are tables (GAP-021), and that CI uses the committed artifacts and never runs dbt. Accept: every command in it runs as written on `latest-em`

## Phase 4: User Story 1 + 2, test part A (every matrix cell, no server)

**Goal**: on every cell, the committed artifacts match the IRIS catalog the cell's login sees (FR-017, part of FR-010..FR-013; research R7 part A).

**Independent Test**: quickstart Q2.

- [X] T014 [US1] Write part A of `…/iris-tests/test_dbt.py` (license header, marker `iris`), per research R7 part A and contract "Tests". Parse the three files in `…/iris-tests/data/dbt/` with `collate_dbt_artifacts_parser.parser` (`parse_manifest`, `parse_catalog`, `parse_run_results`). Tests:
  1. every model and source has `database == "USER"`, and its `(schema, name)` exists in `INFORMATION_SCHEMA.TABLES` through `iris_engine` (cell login);
  2. each model's catalog columns (name, order, type) equal the IRIS columns of its table;
  3. the models' `depends_on.nodes` give exactly the four edges of data-model;
  4. both models and the documented columns (`PatientId` on both, `Balance`) have non-empty descriptions;
  5. `run_results.args.which == "build"` and the three tests are `pass`;
  6. no artifact contains the repository's absolute path, `/Users/` or `/home/`, and the manifest's `metadata.user_id` is null (anonymous usage statistics off).

  Run it before T015 and see it fail (no artifacts)
- [X] T015 [US3] Run `make iris-up iris-seed TAG=latest-em`, `make dbt-artifacts` and `make om-export`, and leave the three artifacts in `overlay/ingestion/tests/integration/iris/data/dbt/`. Accept: dbt reports 2 models and 3 tests passing; T014 passes as `admin`, `reader` and `reader_dict` on `latest-em` (`make test-cell`)
- [X] T016 [US3] Check regeneration and isolation (US3 scenarios 2 and 3, SC-006):
  - run `make dbt-artifacts` again with no project change, and check that `git diff` on the artifacts shows only the fields listed in contract "Allowed diff on regeneration";
  - check that `.om/env` lists no `dbt-*` package and that `fixtures/dbt/.venv` lists no `sqlalchemy-iris`;
  - time a run with a fresh `.venv` (uv cache warm).

  Record the times in research.md R5. Accept: all three checks hold, and the run takes under 5 minutes
- [X] T017 [US1] Run part A on `make test-cell` for `latest-cd` and `latest-preview` as `reader` (images already local). Accept: T014 passes on both tracks. A track difference is recorded in research.md as a new finding, not hidden

**Checkpoint**: part A is green locally on three tracks; CI will run it in all 9 cells with no workflow change.

## Phase 5: User Story 1 + 2 + 4, test part B (needs an OpenMetadata server; skipped in CI)

**Goal**: the real metadata and dbt ingestion gives the FQN matches, edges, descriptions, test cases and warnings (FR-010..FR-014, FR-018; SC-001..SC-004, SC-007).

**Independent Test**: quickstart Q4.

- [X] T018 [US2] Write part B of `…/iris-tests/test_dbt.py` per research R7 part B. Import only `_run` from `test_metadata_core.py`, with the shortcut comment of research R7. In `test_dbt.py` itself, write:
  - a small `_metadata_config(iris, includes)` and a small `_dbt_config()` (source type `dbt`, `sourceConfig.config.type: DBT`, `dbtConfigSource` local with the three files, `dbtUpdateDescriptions: true`), both with `OM_HOST_PORT`/`OM_JWT` and service `iris_test_dbt`;
  - its own `om_dbt` fixture that hard-deletes service `iris_test_dbt` before and after each test. Spec 002's `om` fixture only cleans `iris_test`. Mark with `needs_server`, so it is skipped with "needs a server built from the overlay" when `OM_HOST_PORT`/`OM_JWT` are unset. As the cell's login:
  - `test_dbt_matches_lineage_descriptions_tests`:
    - metadata ingestion of `^(Clinic|Billing|Analytics)$`, then dbt ingestion with `_dbt_config()`;
    - assert the 5 FQNs `iris_test_dbt.USER.<Schema>.<Table>` and the table count unchanged by the dbt run;
    - assert the 4 edges, upstream on the models and downstream on the sources, each with lineage source `DbtLineage`;
    - assert the model and column descriptions, `dataModel.modelType == DBT`, and `Clinic.Patient`'s IRIS description unchanged;
    - assert the 3 test cases with status `Success`;
    - assert `tableType == Regular` for `stg_active_patient` (GAP-021);
    - run the dbt ingestion again and assert the same edge and test-case counts;
  - `test_dbt_unmatched_model_is_a_warning` (US4): metadata ingestion of `^(Clinic|Billing)$`, then dbt ingestion; assert the run completes without raising, and that the dbt step's status warnings name `iris_test_dbt.USER.Analytics.patient_balance` and `…stg_active_patient`. The message is OpenMetadata's own ("Unable to find the table …"), not an `IRIS-*` code, so assert on the FQN only.

  Create no users or grants (FR-019). Accept: `make test-cell` without a server shows both tests skipped with the reason
- [X] T019 [US2] Run part B against the local server built from the overlay (the existing `openmetadata-iris/openmetadata-server:2.1.1-iris` image; rebuild only if the overlay's server side changed, which this spec does not), with `OM_HOST_PORT` and `OM_JWT` (ingestion-bot token), on `latest-em` as `admin` and as `reader`. Accept: both tests pass for both logins; record the run in research.md R7. If an FQN fails to match because of the connector's mapping, stop. Fix it in the metadata mapping with a test (FR-015, ADR-0004), then rerun

**Checkpoint**: every acceptance line of the spec is shown on `latest-em`.

## Phase 6: Gap Report

- [X] T020 [P] Add GAP-021 and GAP-022 to `GAP-REPORT.md` after GAP-020, in the existing entry format (research R9, data-model "Gap entries"). Use component `dbt-iris`, found in spec `007-dbt-lineage`, and `Upstream: not raised yet`. Give each a fenced reproduction runnable against the fixtures:
  - GAP-021: `make dbt-artifacts`, then a driver query showing `BASE TABLE` for `Analytics.stg_active_patient` and no row in `INFORMATION_SCHEMA.VIEWS`;
  - GAP-022: a fresh venv with `dbt-iris==1.9.2` only, where `dbt debug` passes, no driver package is listed, and `import iris` fails (the vendored stub; corrected 2026-11-28, research.md).

  Tracks start as `latest-em reproduced; latest-cd not tested; latest-preview not tested`. Accept: `pytest fixtures/iris/test_gap_report.py` passes
- [X] T021 Run both reproductions of T020 on `latest-em`, `latest-cd` and `latest-preview` (each loaded at v6), and update each entry's `IRIS tracks` from what was seen. Accept: every track says reproduced or not reproduced; `test_gap_report.py` passes

## Phase 7: Documentation

- [X] T022 [P] Update `docs/adr/0011-native-dbt-ingestion.md` (FR-021): the status line says "confirmed by SPIKE-05 in spec 007 (2026-11-28)", and the Consequences gain GAP-021 (view models are tables) and GAP-022 (dbt-iris vendors an unversioned copy of the driver). Accept: the ADR names both gap ids and nothing else in it changes
- [X] T023 [P] Add to `README.md` "Running tests" (FR-022) a short "dbt artifacts" paragraph: `make dbt-artifacts` after `make iris-up iris-seed`, then `make om-export`; the separate environment; and that part B of `test_dbt.py` needs a server. Accept: the commands match `fixtures/dbt/README.md`
- [X] T024 [P] Docs note for spec 008 (FR-022): check that the "For spec 008" section of `specs/007-dbt-lineage/quickstart.md` matches what T015–T021 showed, and correct it if not. That covers `namespace`, the separate environment, GAP-021, GAP-022, `SELECT` on the models' schema, and keeping the build's `run_results.json`. Accept: every bullet points to a passing test or a gap entry (the warning bullet is shown by part B only after T019)
- [ ] T025 ~~Mirror the catalog in the planning repository's fixtures contract~~. **Not applicable: planning repository frozen (user decision, 2026-11-28).** This repository is the only source: catalog v6 is documented by `VERSION_HISTORY`, `EXPECTED` and data-model (FR-009).
- [ ] T026 ~~Reserve GAP-021 and GAP-022 in the planning repository's gap-report contract~~. **Not applicable: planning repository frozen (user decision, 2026-11-28).** This repository is the only source: GAP-021 and GAP-022 are in `GAP-REPORT.md`, whose numbering gives the next free id (GAP-023).
- [ ] T027 ~~Add a note to the planning repository's warnings contract~~. **Not applicable: planning repository frozen (user decision, 2026-11-28).** This repository is the only source: the framework's unmatched-model message is described in research R7 and asserted on its FQN in T018.

## Phase 8: Polish and final validation

- [X] T028 Run `make py_format` in `.om/ingestion`, then `make om-export` and `make om-check` twice. Run `pytest fixtures -q` and `make test-cell` for `latest-em` and `latest-cd` as `admin`, `reader` and `reader_dict`. Accept: `om-check` reports no diff both times, and all tests pass, with part B skipped only for the missing server
- [X] T029 Final validation: run quickstart Q1–Q6 end to end on the final branch. Then tick SC-001..SC-008 in `specs/007-dbt-lineage/checklists/requirements.md`, or list what remains open. SC-005 (part A on the six blocking cells in CI) can only be shown after the push, so it stays open until the pull request's matrix run is green. Confirm that gates T001 and T002 are closed, and that `GAP-REPORT.md` holds GAP-021 and GAP-022, before the pull request. Accept: Q6 finds no dbt reference in `iris/`; each SC is ticked or listed with the reason

## Dependencies & execution order

- **Gates (T001, T002)**: recorded first. T002's answer can only change Phase 2. Neither blocks starting; both block T029 and the pull request.
- **Setup (T003–T005)**: no dependencies; parallel.
- **Phase 2 (T006–T010)**: after T003. T006 → T007 → T008 → T010; T009 (optional) can run alongside T007.
- **Phase 3 (T011–T013)**: after T005 and T010; T011 → T012 → T013.
- **Phase 4 (T014–T017)**: T014 after T012, then T015 → T016, and T015 → T017.
- **Phase 5 (T018–T019)**: after T015; T018 → T019.
- **Phase 6 (T020–T021)**: T020 after T015; T021 after T020 and T010.
- **Phase 7 (T022–T024)**: after T019 and T021; parallel. T025–T027 are not applicable (planning repository frozen, 2026-11-28).
- **Phase 8**: T028 after everything else, then T029 last.

### Parallel opportunities

```text
Setup:         T003 ∥ T004 ∥ T005
Phase 2:       T009 ∥ T007
After T019:    T020 (if not started) ∥ T022 ∥ T023 ∥ T024
```

## Implementation strategy

- **MVP**: T001–T017. The fixtures, the project, the artifacts and part A green on three tracks. That proves the FQN match and the artifact content on every CI cell.
- **Then**: part B on a local server (T018–T019), which shows the user-visible result.
- **Then**: the gaps, the docs and the final validation (T020–T024, T028, T029).

## Requirement coverage

| Requirement | Tasks |
|---|---|
| FR-001, FR-002, FR-003 | T011 |
| FR-004 | T014, T015 (committed artifacts used by the test; no CI change) |
| FR-005 | T012, T015, T016 |
| FR-006 | T005, T012, T016 |
| FR-007 | T006, T007, T010 |
| FR-008 | T006, T007, T008 |
| FR-009 | T007 (`VERSION_HISTORY`, `EXPECTED`), data-model "Fixture catalog v6" |
| FR-010 | T014 (check 1), T018, T019 |
| FR-011 | T014 (check 3), T018 |
| FR-012 | T014 (check 4), T018 |
| FR-013 | T014 (check 5), T018 |
| FR-014 | T018 (`test_dbt_unmatched_model_is_a_warning`), T019 |
| FR-015 | T019 (stop rule), T029 (Q6) |
| FR-016 | T003 |
| FR-017 | T014, T015, T017 |
| FR-018 | T018, T019 |
| FR-019 | T018, T028 (repo-rules check in `pytest fixtures`) |
| FR-020 | T020, T021 (`GAP-REPORT.md` is the only id registry) |
| FR-021 | T022 |
| FR-022 | T013, T023, T024 |
| SC-001, SC-002, SC-003, SC-004, SC-007 | T018, T019 |
| SC-005 | T014, T017 (local); the CI matrix after the push (T029) |
| SC-006 | T016 |
| SC-008 | T020, T029 |
