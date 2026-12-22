# Feature Specification: Revalidate dbt lineage against dbt-iris 2.1.0

**Feature Branch**: `014-dbt-iris-revalidation`
**Created**: 2026-12-20
**Status**: Draft
**Input**: Spec 007 pinned `dbt-iris==1.9.2` and recorded two gaps against it. dbt-iris 2.0.0
(2026-12-09) and 2.1.0 (2026-12-18) are published, and public facts say both gaps may be gone. This spec
reruns the sample dbt project on 2.1.0, records what changed, and updates the pins, the gaps, the fixtures and
the docs only where the run gives evidence.

## What is already known (public facts, to be checked by the run, not assumed)

| Fact | Source |
|---|---|
| dbt-iris 2.1.0 requires `dbt-core>=1.10.0`, `dbt-adapters>=1.15.2,<2`, `dbt-common>=1.22.0,<2`, Python `>=3.10`, and declares `intersystems-irispython>=5.4.0` | the 2.1.0 wheel metadata on PyPI |
| The 2.1.0 wheel no longer contains `intersystems_iris`, `irisnative` or an `iris` stub (1.9.2 vendored all three) | the 2.1.0 wheel file list |
| The `view` materialization emits `CREATE OR REPLACE VIEW` (the `create table` line is a comment) | the 2.1.0 wheel, `view.sql` |
| `materialized_view` builds a table by default, a view with `iris_materialized_view_as: view`, and warns once per run | the 2.1.0 wheel, `materialized_view.sql` |
| `namespace` stays an alias of `database` in the profile | the repository, read on 2026-12-20 |
| No open pull request in the dbt-iris repository | the repository, read on 2026-12-20 |

Python models, snapshots (dbt 1.9 config) and the `merge`, `delete+insert` and `microbatch` incremental
strategies also changed. The sample project uses none of them, so they are out of scope (see below).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The sample project builds on dbt-iris 2.1.0 and the artifacts say what they should (Priority: P1)

A maintainer rebuilds `fixtures/dbt/` in its own environment with dbt-iris 2.1.0 and the official driver, and
reads the three artifacts. The result either keeps spec 007's contract or shows exactly what moved.

**Why this priority**: every other decision (pins, gaps, docs, catalog) rests on this evidence.

**Independent Test**: `make iris-up iris-seed`, then `make dbt-artifacts` with the new pins. dbt reports 2 models
and 3 tests passing, and the artifacts show `database = USER`, the exact-case schema, and the relation type of
each model.

**Acceptance Scenarios**:

1. **Given** a fresh environment from the new `requirements.txt`, **When** `dbt build` runs on `latest-em`,
   **Then** it succeeds, and `uv pip list` shows `dbt-iris 2.1.0` and `intersystems-irispython` with a version.
2. **Given** the build, **When** `INFORMATION_SCHEMA.TABLES` and `.VIEWS` are queried for `Analytics`, **Then**
   `stg_active_patient` is a `VIEW` with a `VIEWS` row, and `patient_balance` is a `BASE TABLE`, or the run
   shows otherwise and says so.
3. **Given** the build, **When** `manifest.json` and `catalog.json` are read, **Then** every model and source has
   `database = USER` and the exact-case schema, and the catalog types match step 2.
4. **Given** the same project, **When** `dbt build` runs on `latest-cd` and `latest-preview`, **Then** the result
   is recorded per track ("not tested" for a track not run).

---

### User Story 2 - Lineage still reaches OpenMetadata, with the right table types (Priority: P1)

The committed artifacts are regenerated, and the dbt ingestion into a server built from the overlay still
produces the four lineage edges, the descriptions and the three test cases, with `stg_active_patient` now a view
if step US1.2 says so.

**Why this priority**: it is the product claim of spec 007; it must hold for the dbt-iris version users install
today.

**Independent Test**: part A of `test_dbt.py` on every cell with no server, and part B against a server with
Elasticsearch up, for `admin` and `reader`.

**Acceptance Scenarios**:

1. **Given** catalog v8 (loader creates `Analytics.stg_active_patient` as a view), **When** part A runs on every
   cell, **Then** the artifact types agree with IRIS for both models, and the existing six checks still pass.
2. **Given** a server, **When** part B runs for `admin` and `reader`, **Then** the 5 FQNs match, the 4 edges exist
   with source `DbtLineage`, and `stg_active_patient` has `tableType = View`.
3. **Given** the reader logins, **When** they list `Analytics`, **Then** the view is visible, with its
   definition handled as in spec 002 (a missing definition is a warning, never a failure).
4. **Given** `Analytics` excluded from metadata ingestion, **When** dbt ingestion runs, **Then** each model
   table is named in a warning and the run completes (spec 007 US4 unchanged).

---

### User Story 3 - Pins, gaps and docs say only what was verified (Priority: P2)

A user reading the connector docs learns which dbt-iris version was tested, what they need installed, and no
longer reads a limitation that the run disproved.

**Why this priority**: stale gap entries mislead users, and unproven "resolved" claims do too.

**Independent Test**: `make docs-check`, `pytest fixtures/iris/test_gap_report.py`, and a grep that finds no
`1.9.2` outside history records.

**Acceptance Scenarios**:

1. **Given** the run, **When** GAP-021 and GAP-022 are reproduced on 2.1.0, **Then** each entry is marked
   resolved in dbt-iris 2.x only if its reproduction no longer shows the problem on every track tested; a track
   not tested stays "not tested" and the entry says so.
2. **Given** the decision on supported versions, **When** the docs are read, **Then** they state the tested
   version (2.1.0), the minimums it needs (dbt-core 1.10, Python 3.10), and what is said about 1.9.x.
3. **Given** the pins, **When** `requirements.txt` is read, **Then** each pin is one that the run resolved and
   used.

---

### Edge Cases

- A model that changes type between versions: an instance already at catalog v7 holds `stg_active_patient` as a
  table. The loader drops and recreates it on every load; `dbt build` with 2.1.0 must also cope with an existing
  relation of the other type (it did, in the wheel's `handle_existing_table`), and the spec records which path ran.
- `GRANT SELECT ON SCHEMA Analytics` must cover a view as well as a table for both readers; if it does not, the
  loader gains the grant and says why.
- A view's column types in `INFORMATION_SCHEMA.COLUMNS` can differ from a table's (lengths, VARCHAR forms). The
  part A column check compares what IRIS reports for the view, not what dbt declared.
- dbt 2.0 ("dbt v2 is available" banner) is out of range: dbt-iris 2.x names `dbt-core>=1.10`, not dbt 2.
- `materialized_view` models are not in the sample project; the connector docs mention the default (a table).
- The dbt run needs the host driver port, as in spec 007; the `namespace` alias is unchanged and is not retested
  beyond the profile working.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `fixtures/dbt/requirements.txt` MUST pin `dbt-iris==2.1.0` and the `dbt-core` and `dbt-adapters`
  versions that the run resolved with it. It MUST NOT pin `sqlalchemy-iris` or the community dialect, and MUST
  keep the environment separate from `.om/env` (ADR-0002).
- **FR-002**: The environment MUST contain the official driver through dbt-iris's own dependency, with a version
  (`uv pip list`), and no vendored `intersystems_iris` copy.
- **FR-003**: `make dbt-artifacts` MUST work unchanged in its steps (loader guard, venv, build, docs generate,
  path clean-up), with its guard updated to the catalog version of FR-006 and its Python version no lower than
  3.10.
- **FR-004**: The run MUST be recorded per track (`latest-em`, `latest-cd`, `latest-preview`): dbt, dbt-iris,
  dbt-core and driver versions, the IRIS build, and the result. A track not run is "not tested".
- **FR-005**: The regenerated artifacts MUST keep spec 007's contract: `database = USER`, exact-case schema,
  no absolute host path, `metadata.user_id` null, and the allowed regeneration diff. Any other change (new
  fields, new schema versions of the artifacts, a new manifest version) MUST be listed in the contract and checked
  against OpenMetadata's artifact parser.
- **FR-006**: If 2.1.0 builds `stg_active_patient` as a view, the fixture catalog MUST go to v8 (additive:
  `CATALOG_VERSION` and a `VERSION_HISTORY` entry), the loader MUST create that relation as a view with the
  model's `SELECT`, and `EXPECTED` MUST say so. If the run shows a table, no catalog change is made and the
  spec says why.
- **FR-007**: Part A MUST gain a check that each model's relation type in the catalog artifact equals IRIS's
  `TABLE_TYPE` for it, on every cell. Part B MUST assert `tableType = View` for `stg_active_patient` (and
  Regular for `patient_balance`) when FR-006 applies.
- **FR-008**: GAP-021 and GAP-022 MUST be updated only with the run's evidence: for each, the reproduction run
  on 2.1.0 on each track, and the result written in the entry. An entry whose problem is gone on every track
  tested is marked resolved in dbt-iris 2.x with the version, keeps its id and its 1.9.2 reproduction as
  history, and keeps the format that `test_gap_report.py` checks. A track not tested keeps the entry open for it.
- **FR-009**: The supported dbt-iris policy MUST be decided and recorded (research R4): the tested version is
  2.1.0; what the docs say about 1.9.x; and the minimums. The connector code is not changed for it (spec 007
  FR-015).
- **FR-010**: Docs that name `1.9.2`, "vendors the driver", or "view is a table" MUST be updated: the connector
  docs (`docs/connector/iris/index.md`, dbt section and the limitations table), `README.md` (known gaps and
  running tests), `fixtures/dbt/README.md`, ADR-0011 (an amendment, not a rewrite), spec 007's quickstart "For
  spec 008" note and the pin lines (a short "superseded by 014" pointer, history kept).
- **FR-011**: The change MUST add no dbt reference under `iris/` and no dbt-iris dependency to `.om/env`
  (spec 007 FR-016 holds).
- **FR-012**: The overlay change MUST reach the upstream branch only through `make om-export`, `make om-check` and
  `make om-branch` (a new run, number 8 after spec 013's run 7), with a report.

### Out of Scope

- Python models, snapshots, `merge`, `delete+insert` and `microbatch` strategies: the sample project uses none,
  and the connector only reads artifacts.
- `materialized_view` models beyond a docs sentence.
- Any connector (`iris/`) code change for dbt.
- Raising issues with the dbt-iris maintainers (both developers agree first; `Upstream` stays as it is).
- dbt 2.x (the next dbt major) and dbt Cloud.
- Running dbt in CI (spec 007 FR-004).

### Key Entities

- **Sample dbt project** (`fixtures/dbt/`): two models, three tests, over catalog v7, which becomes v8 if FR-006
  applies.
- **Committed artifacts**: `manifest.json`, `catalog.json`, `run_results.json` in the overlay test data.
- **Revalidation record**: the per-track table of FR-004, kept in `research.md` and quoted by the gap entries.

## Success Criteria *(mandatory)*

- **SC-001**: On `latest-em`, `make dbt-artifacts` ends with 2 models and 3 tests passing on dbt-iris 2.1.0 in
  under 5 minutes with a warm cache (spec 007 SC-006 holds).
- **SC-002**: Part A passes on all 9 matrix cells, and part B passes for `admin` and `reader` against a server.
- **SC-003**: Every claim in the docs about the dbt-iris version, the driver and view types is backed by a
  recorded run; none says "resolved" for a track that was not run.
- **SC-004**: `test_gap_report.py`, `make docs-check`, `make docs-types`, `make om-check` and the fixture tests
  pass; `make om-branch` run 8 has a report.
- **SC-005**: `grep -rli dbt overlay/ingestion/src/metadata/ingestion/source/database/iris/` prints nothing.
- **SC-006**: No file added or changed names a person, a sponsor, a local path or a token.

## Assumptions

- Spec 013's run 7 is closed before this spec's overlay edits start, because `.om` and `.om-upstream` have one
  writer at a time.
- The three IRIS images are local, and the fixture instance runs as in spec 007.
- The decisions listed in `plan.md` ("Decisions for the user") are approved before implementation starts.
