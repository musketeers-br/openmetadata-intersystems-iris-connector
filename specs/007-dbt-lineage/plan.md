# Implementation Plan: dbt lineage

**Branch**: `007-dbt-lineage` (from `main`, which holds specs 000–006) | **Date**: 2026-11-28 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/007-dbt-lineage/spec.md`

## Summary

Prove that OpenMetadata's native dbt ingestion works on IRIS, with no dbt code in the connector
(ADR-0011). This spec is fixtures, one test-dependency line, tests and docs.

- **Sample dbt-iris project** in `fixtures/dbt/`, run in its own pinned venv:
  - two models in `Analytics` over the shared tables, with descriptions and three tests;
  - `make dbt-artifacts` rebuilds the three artifacts against a fixture instance and keeps the build's
    run results (research R4, R5, R6).
- **Committed artifacts** next to the loader, in
  `overlay/ingestion/tests/integration/iris/data/dbt/`, so CI never runs dbt (R4).
- **Fixtures, catalog v6** (pending the fixture owner's confirmation):
  - the loader creates `Analytics.patient_balance` and `Analytics.stg_active_patient` as tables;
  - it grants `SELECT` on schema `Analytics` to both readers on every load;
  - the existing self-check covers both tables through `EXPECTED` (C1, C2, C5, C8, C9); no new check id
    (R2, R3).
- **Test dependency**: `collate-dbt-artifacts-parser` joins `scripts/om-test-deps.sh` at the `uv.lock`
  pin (R8).
- **Tests** in `test_dbt.py`:
  - part A runs on every cell: the artifacts against the IRIS catalog;
  - part B needs a server and is skipped in CI, like spec 002's workflow test: the real metadata and
    dbt ingestion (R7).
- **Docs**:
  - GAP-021 and GAP-022 (R9);
  - the ADR-0011 status and consequences, and a README step (R10);
  - a note for spec 008 ([quickstart.md](quickstart.md)).

**Evidence base**: SPIKE-05, on `latest-em` only. The matrix covers `latest-cd` and `latest-preview` for
part A, and the gap reproductions are rerun on all three tracks.

## Technical Context

**Language/Version**: Python 3.11 (connector tests, `.om/env`); Python 3.11 in the separate dbt venv; POSIX
shell for the regeneration script.

**Primary Dependencies**:
- connector side: OpenMetadata 2.1.1 ingestion with its dbt source, `collate-dbt-artifacts-parser` 0.1.5,
  `intersystems-irispython` 5.4.1, `sqlalchemy-intersystems-iris` 1.0.2;
- dbt side, isolated: `dbt-core` 1.12.7, `dbt-adapters` 1.24.6, `dbt-iris` 1.9.2.

**Storage**: IRIS Namespace `USER` (fixture schemas plus `Analytics`); three JSON artifacts in the repo.

**Testing**: pytest, marker `iris`, through `make test-cell` and the CI matrix. Part B needs `OM_HOST_PORT`
and `OM_JWT`.

**Target Platform**: GitHub-hosted Linux runners (matrix) and developer machines (macOS or Linux, Docker).

**Project Type**: connector overlay on OpenMetadata, plus test fixtures.

**Performance Goals**: regeneration under 5 minutes (SC-006; about 5 s of dbt time in SPIKE-05). Part A
adds seconds per cell.

**Constraints**:
- no dbt code in `iris/`;
- dbt never in `.om/env`, and no community dialect anywhere;
- fixture changes additive only;
- tests create no users or grants;
- no absolute host paths in committed files.

**Scale/Scope**: 2 models, 3 sources, 3 tests, 4 edges.

## Constitution Check

| Gate | Plan | Status |
|---|---|---|
| I. Framework First | OpenMetadata's dbt ingestion and its artifact parser, unchanged; no override | ✅ |
| II. Official Driver Only | Connector side unchanged. The dbt venv holds only the official driver (dbt-iris uses DB-API); no `sqlalchemy-iris` anywhere | ✅ |
| III. IRIS Fidelity | Matching on `USER.<Schema>.<Table>` with exact case; same-name `Patient` tables stay distinct (asserted) | ✅ |
| IV. Least Privilege | The plain reader runs parts A and B; the only extra grant is the fixture's `SELECT` on the models' schema | ✅ |
| V. Nothing Silent | Unmatched models are status warnings (US4, part B); the two dbt-iris defects are gap entries with reproductions | ✅ |
| VI. Tested on the Matrix | Part A on all 9 cells. Part B, like spec 002's workflow test, needs a server and is skipped in CI (user decision, 2026-11-28) | ✅ with the noted limit |
| VII. Upstream-Ready | Artifacts and test inside the OpenMetadata tree; `make py_format`, license headers | ✅ |
| VIII. English Artifacts | ✅ | ✅ |
| Workflow: spike reviewed first | SPIKE-05 findings written and committed in the planning repository; the other developer's review is requested. **Open gate** (T001), justified in Complexity Tracking; closes before merge | ⚠️ open, justified |
| Shared fixtures additive | v6 adds a schema, two tables and one schema grant; nothing changes. **Pending the fixture owner's confirmation** | ⚠️ pending |

**Post-design re-check**: unchanged. No new mechanism, so no ADR beyond the ADR-0011 status update.

## Project Structure

### Documentation (this feature)

```text
specs/007-dbt-lineage/
├── plan.md               # this file
├── research.md           # R1 SPIKE-05, R2 relations in CI, R3 reader grant, R4 artifacts, R5 command,
│                         #   R6 pins, R7 tests, R8 test deps and matrix, R9 gaps, R10 docs
├── data-model.md         # catalog v6, sample project, artifacts, expected OpenMetadata result, gaps
├── quickstart.md         # Q1–Q6 and the note for spec 008
├── contracts/
│   └── dbt-artifacts.md  # make dbt-artifacts, artifact rules, test parts
├── checklists/requirements.md
└── tasks.md              # /speckit-tasks
```

### Source code

```text
# Dev-repo files
fixtures/dbt/
├── dbt_project.yml
├── profiles.yml              # env_var with fixture defaults, namespace USER, schema Analytics
├── requirements.txt          # the three pins (R6)
├── build-artifacts.sh        # make dbt-artifacts (R5)
├── macros/generate_schema_name.sql
├── models/{sources.yml,schema.yml,stg_active_patient.sql,patient_balance.sql}
└── README.md                 # what it is, the command, why it is a separate venv
.gitignore                    # + fixtures/dbt/{.venv,target,logs,dbt_packages}/
Makefile                      # + dbt-artifacts in the 001 test-harness section
scripts/om-test-deps.sh       # + collate-dbt-artifacts-parser in `want`
fixtures/iris/test_seed.py    # v6: version, reader schemas, Analytics objects
GAP-REPORT.md                 # GAP-021, GAP-022
README.md                     # Running tests: dbt artifacts
docs/adr/0011-native-dbt-ingestion.md   # status and consequences

# OpenMetadata tree (edited in .om/, Collate Community License header on .py files)
overlay/ingestion/tests/integration/iris/
├── data/seed.py              # catalog v6: DERIVED tables, EXPECTED entries, row counts from clinic_rows()
├── data/dbt/{manifest,catalog,run_results}.json   # committed artifacts
└── test_dbt.py               # new: part A and part B
```

**Structure Decision**:

- **The dbt project lives outside the OpenMetadata tree**: it is dev tooling with its own venv. The
  artifacts, the loader and the test live inside it, so they can go upstream.
- **No connector source file changes.** `iris/` is untouched unless part B shows an FQN mapping bug. That
  fix would go to the metadata mapping with a test, under ADR-0004.
- **Part B reuses only spec 002's `_run`** by import. It builds its own metadata and dbt configs and cleans
  its own service, `iris_test_dbt` (research R7).

## Docker Footprint

| Item | Change | Size |
|---|---|---|
| Images | **none new or changed**. Part A uses the existing IRIS Community images of the matrix. Part B, run locally, uses the existing overlay-built server image (`make om-image`). | 0 |
| Containers | none new; `make iris-up` and the test fallback as today | 0 |
| Volumes | **none**; dbt writes into the fixture IRIS container's own database, which is removed with it | 0 |
| Compose files | none added | — |
| Host disk (not Docker) | `fixtures/dbt/.venv` about 240 MB (git-ignored), only on machines that run `make dbt-artifacts`; artifacts about 560 KB committed | ~240 MB |
| CI | no new job and no image pull; +1 small package (`collate-dbt-artifacts-parser`) per cell | negligible |

No task needs a rebuild without cache. `make om-import` after the `om-test-deps.sh` change reuses the
uv cache.

SPIKE-05 measurement (`docker system df`): images 18.67 GB before and after, containers 805.4 MB → 831 MB,
volumes 594.6 → 598.8 MB.

## Build order

1. **Test dependency**: `om-test-deps.sh` gains the parser. `make om-test-deps` then shows its version.
2. **Fixtures v6**: `seed.py` (derived tables, grant, cleanup, `EXPECTED` entries), written test first in
   `fixtures/iris/test_seed.py`; `FIXTURES OK v6` on `latest-em`; `test_access`, `test_types` and
   `test_vector` still pass (they read `Analytics` through `READER_SCHEMAS`).
3. **dbt project and command**: `fixtures/dbt/`, `make dbt-artifacts`, the git-ignore lines; then generate
   and export the artifacts.
4. **Part A** of `test_dbt.py`, seen failing first (no artifacts), then passing on three local cells.
5. **Part B** against the local overlay server, as `admin` and `reader`, including US4 and the second run.
6. **Gap entries** GAP-021 and GAP-022, reproduced on the three tracks, with `test_gap_report.py`.
7. **Docs**: the ADR-0011 status, the README step, and the spec 008 note checked against the result.
8. `make py_format`, `make om-export`, and `make om-check` twice.

## Dependencies

- **Spec 001**: the loader, `iris_cell` and engines, `make test-cell`, the matrix, `om-test-deps.sh`.
- **Spec 002**: metadata ingestion (the assets dbt matches) and part B's workflow helpers.
- **Spec 005**: the reader logins and the status-warning convention.
- **Spec 006**: catalog v5, so this spec takes v6.
- **Spec 008**: publishes the dbt notes from [quickstart.md](quickstart.md).
- **Open gates**: SPIKE-05 review by the other developer; the fixture owner's confirmation of v6.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| The ingestion test (part B) does not run in the CI matrix | OpenMetadata's dbt ingestion writes lineage and test cases through a server, and the matrix has none | A server per cell costs image pulls, minutes and disk; the user decided against it (2026-11-28). Part A covers on every cell what the server would read |
| Spec and plan written before SPIKE-05's review (constitution, Development Workflow: "A spec starts only after the spikes it depends on have reviewed findings") | User decision 2026-11-28: spec/plan before SPIKE-05 review, so planning does not wait on the reviewer | Waiting idles the 007 slot of Wave 2. Mitigation: T001 records the review, any change re-runs `/speckit-analyze`, and **T001 closes before merge** (it blocks T029 and the pull request) |
| The loader hard-codes the models' relations (CTAS) instead of running dbt | CI never runs dbt (spec FR-004), and the models can only match if their tables exist | Running dbt per cell brings a community package and its venv into every job; the drift between the model SQL and the loader is caught by part A |
