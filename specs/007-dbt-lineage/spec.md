# Feature Specification: dbt lineage

**Feature Branch**: `007-dbt-lineage`

**Created**: 2026-11-28

**Status**: Draft

**Input**: User description: "Show dbt lineage for IRIS in OpenMetadata. A user who builds models on IRIS with dbt-iris runs OpenMetadata's standard dbt ingestion on their IRIS service with the project's artifacts (manifest, catalog, run results). Each model's table or view is matched to the IRIS asset already in OpenMetadata, lineage edges show what each model reads and builds, and the model's descriptions and dbt tests are attached to the matched assets. A small sample dbt-iris project over the shared sample tables (at least one view model and one table model, with descriptions and a dbt test) is part of the fixtures, together with its generated artifacts, so the test does not depend on installing dbt-iris every time. The project runs in its own environment, separate from the connector's. Any dbt-iris defect found (version conflicts, wrong database or schema names in the artifacts) is recorded in the gap report. Acceptance: the sample project's models match existing assets by full name (service.Namespace.Schema.Table); lineage shows upstream and downstream edges between the sample tables and the models; descriptions from dbt appear on the matched assets; dbt tests appear as test results; the committed artifacts can be regenerated with one documented command. Out of scope: changes to dbt-iris itself; column-level lineage beyond what OpenMetadata derives from the artifacts."

**Covers**: FR-18 · **Architecture**: AD-4, AD-11 · **ADRs**: [0011](../../docs/adr/0011-native-dbt-ingestion.md) (native dbt ingestion), [0004](../../docs/adr/0004-namespace-is-database.md) (Namespace is the Database), [0002](../../docs/adr/0002-official-driver-only.md) (official driver), [0012](../../docs/adr/0012-shared-fixtures-and-matrix.md) (fixtures), [0013](../../docs/adr/0013-gap-report.md) (gap report) · **Spike**: SPIKE-05, decisions copied into `research.md` by `/speckit-plan` · **Builds on**: spec 001 (shared fixtures, the matrix, `iris_cell`), spec 002 (metadata ingestion: the assets dbt models match), spec 005 (least-privilege logins, warnings in the ingestion status)

## Clarifications

### Session 2026-11-28

Decisions taken from SPIKE-05 (run on `latest-em` 2026.1, OpenMetadata 2.1.1, dbt-iris 1.9.2 with
dbt-core 1.12.7):

- Q: Does dbt-iris write the Namespace as the dbt `database`? → A: Yes. The profile's `namespace: USER`
  becomes `database = USER` on every model and source in the artifacts, and the schema keeps its exact
  case. OpenMetadata's dbt ingestion matched every node by `service.USER.Schema.Table`, as administrator
  and as the plain reader, with no connector change. Only `latest-em` was tried; `latest-cd` and
  `latest-preview` are covered by the matrix.
- Q: Does the connector need dbt code? → A: No (ADR-0011). Connector code changes only if FQN matching
  shows a mapping bug, and that fix belongs to the metadata mapping (ADR-0004).
- Q: Where do the model relations come from in CI, where dbt does not run? → A: The fixture loader
  creates them. It also grants `SELECT` on schema `Analytics` to both readers on every load, because a
  reload recreates the reader users and drops any grant made by hand or by a dbt run. This is an
  additive catalog change (new catalog version), pending the fixture owner's review (Henrique Dias).
- Q: What does a `view` model become? → A: A table. dbt-iris 1.9.2 materializes `view` models with
  `CREATE TABLE … AS SELECT` (GAP-021), so IRIS and OpenMetadata show the view model as a regular table.
  Acceptance expects that.
- Q: Which environment runs dbt? → A: Its own, with pinned versions, never the connector's. dbt-iris
  vendors an unversioned copy of the driver instead of declaring it (GAP-022); the official driver is pinned
  next to it so the version is explicit, and no dialect is needed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - dbt models land on the IRIS assets already in the catalog (Priority: P1)

A data engineer has an IRIS service in OpenMetadata, already ingested, and a dbt-iris project whose
models build tables in that Namespace. They run OpenMetadata's standard dbt ingestion on the service
with the project's artifacts. Every model and every source is attached to the IRIS asset that already
exists, found by its full name; no duplicate asset is created.

**Why this priority**: lineage, descriptions and tests are all attached through this match. Without it
nothing else in this feature shows.

**Independent Test**: load the fixtures, ingest the service's metadata, run dbt ingestion with the
committed artifacts, and check that each model and source in the artifacts resolves to exactly one
existing table, by full name, with exact case.

**Acceptance Scenarios**:

1. **Given** the fixtures are loaded and the service's metadata is ingested, **When** dbt ingestion runs
   with the sample project's artifacts, **Then** the two models match `<service>.USER.Analytics.patient_balance`
   and `<service>.USER.Analytics.stg_active_patient`, and the three sources match
   `<service>.USER.Clinic.Patient`, `<service>.USER.Clinic.Encounter` and `<service>.USER.Billing.Patient`.
2. **Given** the same run, **When** the assets are listed, **Then** `Clinic.Patient` and `Billing.Patient`
   are still two distinct assets, and no new table or schema was created by the dbt ingestion.
3. **Given** the plain reader login (`reader` cell) ingested the metadata, **When** dbt ingestion runs,
   **Then** the same five matches hold.

---

### User Story 2 - Lineage, descriptions and test results from dbt appear on the assets (Priority: P1)

The same engineer opens a model's table in OpenMetadata and sees where its data comes from, what reads
it, the descriptions written in the dbt project and the results of the project's dbt tests.

**Why this priority**: it is the user-visible result FR-18 asks for, and the three acceptance lines of
the feature.

**Independent Test**: after User Story 1's run, read each model's and source's lineage, descriptions and
test cases, and compare them with the sample project.

**Acceptance Scenarios**:

1. **Given** User Story 1's run, **When** the lineage of `patient_balance` is read, **Then** it has
   exactly two upstream edges, from `Clinic.Patient` and `Billing.Patient`, both attributed to dbt.
2. **Given** the same run, **When** the lineage of `stg_active_patient` is read, **Then** it has exactly
   two upstream edges, from `Clinic.Patient` and `Clinic.Encounter`, both attributed to dbt.
3. **Given** the same run, **When** the lineage of each source table is read, **Then** it shows the
   matching downstream edges (`Clinic.Patient` to both models, `Billing.Patient` to `patient_balance`,
   `Clinic.Encounter` to `stg_active_patient`).
4. **Given** the same run, **When** the model tables are read, **Then** each carries its dbt model
   description, its documented column descriptions and a reference to its dbt model.
5. **Given** the same run, **When** the source tables are read, **Then** descriptions they have from IRIS
   are unchanged (the sample project documents no source descriptions).
6. **Given** the same run, **When** the test results of the model tables are read, **Then** the three dbt
   tests appear as test cases with a passing result taken from the run results.
7. **Given** a model materialized as `view`, **When** its table is read, **Then** it shows as a regular
   table, as recorded in GAP-021.

---

### User Story 3 - The sample project and its artifacts are part of the fixtures (Priority: P2)

A developer or reviewer gets the sample dbt-iris project and its generated artifacts with the repository.
The integration test uses the committed artifacts, so CI never installs or runs dbt. When the project
or the fixtures change, one documented command rebuilds the artifacts against a fixture instance, in an
environment kept apart from the connector's.

**Why this priority**: it makes stories 1 and 2 testable on every matrix cell and reproducible later,
without making CI depend on a community package.

**Independent Test**: on a fresh fixture instance, run the documented command; it reports the dbt models
and tests passing, writes the three artifacts, and the integration test passes with them.

**Acceptance Scenarios**:

1. **Given** a fresh fixture instance, **When** the documented command runs, **Then** it builds the
   project's own environment with the pinned versions, builds the models, runs the dbt tests, writes
   manifest, catalog and run results, and the run results keep the test verdicts of the build.
2. **Given** regenerated artifacts with no project change, **When** the integration test runs with them,
   **Then** it passes unchanged.
3. **Given** the connector's environment, **When** its installed packages are listed, **Then** no dbt
   package is among them; **and given** the project's environment, the community IRIS dialect is not
   among them either.

---

### User Story 4 - A model the login cannot see is reported, not dropped silently (Priority: P3)

When a model's table is not in OpenMetadata (for example, its schema is excluded by a filter or the
login cannot read it), the dbt ingestion says so in the ingestion status, names the table, and goes on
with the other models.

**Why this priority**: constitution V (nothing silent). The behavior comes from OpenMetadata's dbt
ingestion; this story proves it holds for IRIS.

**Independent Test**: ingest the metadata with schema `Analytics` excluded by the schema filter, run
dbt ingestion, and read the status.

**Acceptance Scenarios**:

1. **Given** metadata ingested with `Analytics` excluded, **When** dbt ingestion runs, **Then** the
   status has at least one warning naming each of the two model tables by full name, no error, and the
   run completes.

### Edge Cases

- A second dbt ingestion with the same artifacts changes nothing: no duplicate edges, test cases or
  descriptions.
- A model whose relation is missing in IRIS (artifacts newer than the fixtures) is reported like
  User Story 4, not created.
- An existing OpenMetadata description on a source table is not replaced, because dbt has none for it.
- Names keep their case: `Analytics`, `patient_balance`, `PatientId` are looked up exactly as stored.
- A fixture reload recreates the reader users; the `Analytics` grant comes back with the load, not
  from an earlier dbt run.
- Running the regeneration command against a non-fixture instance is not supported; the command targets
  the fixture instance and its test-only login.

## Requirements *(mandatory)*

### Functional Requirements

**Sample dbt-iris project (fixture)**

- **FR-001**: The repository MUST contain one sample dbt-iris project over the shared fixture tables with
  two models in schema `Analytics`: `stg_active_patient`, materialized as `view`, over `Clinic.Patient` and
  `Clinic.Encounter` (patients with an active encounter); and `patient_balance`, materialized as `table`,
  over `Clinic.Patient` and `Billing.Patient`. Sources declare the three tables with exact case.
- **FR-002**: The project MUST document a description for each model and for at least one column of each
  model, and MUST have at least one `not_null` and one `unique` dbt test.
- **FR-003**: The project's profile MUST point at Namespace `USER` so the artifacts carry
  `database = USER`, and MUST write the models to schema `Analytics` without a target-schema prefix.
- **FR-004**: The generated manifest, catalog and run results MUST be committed with the project. The
  integration test MUST use them; dbt MUST NOT run in the CI matrix.
- **FR-005**: One documented command MUST regenerate the artifacts against a fixture instance: it creates
  the project's environment, builds the models, runs the dbt tests, generates the catalog, and keeps the
  run results of the build (the catalog step would otherwise overwrite them and lose the test verdicts).
- **FR-006**: The project MUST run in its own environment, never the connector's, with exact versions
  pinned: dbt-iris 1.9.2, dbt-core 1.12.7 and dbt-adapters 1.24.6. The official driver
  `intersystems-irispython` MUST NOT be installed in it: dbt-iris vendors its own copy and the two collide (GAP-022). The community IRIS dialect MUST NOT be installed in it (ADR-0002).

**Shared fixtures (additive)**

- **FR-007**: The fixture loader MUST create schema `Analytics` with two tables, `patient_balance` and
  `stg_active_patient`, with the columns and rows the sample models produce, as a new catalog version
  with a history entry. No existing object, column, row, login or grant changes.
- **FR-008**: The loader MUST grant `SELECT` on schema `Analytics` to `omd_reader` and `omd_reader_dict` on
  every load, and its self-check MUST verify the two tables, their columns and row counts, and that both
  readers can read them.
- **FR-009**: This repository MUST document catalog v6: the loader's version history entry and expected
  catalog list `Analytics` and its two tables, and this spec's data model lists the expected
  OpenMetadata entities for the two model tables. This repository is the only source for
  the fixture catalog.

**dbt ingestion on IRIS**

- **FR-010**: OpenMetadata's standard dbt ingestion, run after the service's metadata ingestion with the
  committed artifacts, MUST match each model and source to the existing asset whose full name is
  `<service>.USER.<Schema>.<Table>`, with exact case, and MUST NOT create tables.
- **FR-011**: The run MUST produce exactly the four table-level lineage edges of FR-001
  (`Clinic.Patient` → `patient_balance`, `Billing.Patient` → `patient_balance`,
  `Clinic.Patient` → `stg_active_patient`, `Clinic.Encounter` → `stg_active_patient`), visible upstream on
  the models and downstream on the sources. Column-level lineage is whatever OpenMetadata derives.
- **FR-012**: Model descriptions and documented column descriptions MUST appear on the matched model
  tables, each with a reference to its dbt model; source tables MUST keep their IRIS descriptions.
- **FR-013**: The dbt tests MUST appear as test cases on the model tables, with the result recorded in
  the committed run results.
- **FR-014**: A model whose table is not in OpenMetadata MUST appear in the ingestion status as a
  warning naming the table by full name, and the run MUST continue (constitution V).
- **FR-015**: The connector package MUST contain no dbt-specific code (ADR-0011). If FQN matching fails
  because of the connector's mapping, the fix goes to the metadata mapping, with a test.
- **FR-016**: The connector's test environment MUST include the dependency OpenMetadata's dbt ingestion
  needs to read the artifacts (`collate-dbt-artifacts-parser`, at the version pinned by OpenMetadata),
  installed by the same step that installs the other IRIS test dependencies; without it the dbt
  ingestion fails before reading any node.

**Tests**

- **FR-017**: An integration test MUST check, on every matrix cell, that every model and source in the
  committed artifacts names a relation that exists in the IRIS catalog for the cell's login, with the
  exact database, schema and name, and that the artifacts hold the four dependencies, the descriptions
  and the passing test results of FR-011..FR-013.
- **FR-018**: An integration test MUST run the metadata ingestion and then the dbt ingestion and assert
  FR-010..FR-014, as administrator and as the plain reader. It needs an OpenMetadata server built from the
  overlay and is skipped with a reason naming that need when none is configured, like spec 002's workflow
  test.
- **FR-019**: Tests MUST NOT create IRIS users, grants or datasets; the `Analytics` objects and grant come
  from the fixture loader only. User Story 4 is tested by excluding `Analytics` with the schema filter,
  not by revoking a grant.

**Gap report and documentation**

- **FR-020**: `GAP-REPORT.md` MUST gain, in its entry format, with component `dbt-iris`:
  - GAP-021: dbt-iris 1.9.2 materializes `view` models as tables (`CREATE TABLE … AS SELECT`), so IRIS and
    OpenMetadata show the model as a regular table and its data goes stale until the next dbt run;
  - GAP-022: dbt-iris 1.9.2 vendors a copy of the driver (`intersystems_iris`, `irisnative`, a stub `iris`)
    instead of declaring `intersystems-irispython`. dbt works, but no driver package or version is listed,
    and `import iris` fails; the official wheel has no `intersystems_iris` and its `iris` and `irisnative` files
    collide with the copy.

  Each entry MUST have a reproduction runnable against the fixtures in the project's environment, and
  tracks filled from evidence (`latest-em` reproduced; tracks not run marked "not tested").
- **FR-021**: ADR-0011 MUST be updated in the same change: confirmed by SPIKE-05, with GAP-021 and GAP-022
  in its consequences.
- **FR-022**: The README's "Running tests" section MUST document the regeneration command and the
  project's separate environment, and the spec MUST leave a short note for spec 008's connector docs:
  the profile's `namespace`, the separate environment, the two gaps and the readers' `SELECT` on the
  models' schema.

### Key Entities

- **Sample dbt project**: two models, three sources, descriptions and tests; its profile targets the
  fixture Namespace.
- **dbt artifacts**: manifest, catalog and run results generated from the sample project, committed, read
  by OpenMetadata's dbt ingestion.
- **Model relation**: the IRIS table a model builds in schema `Analytics`; created in the fixtures by the
  loader so it exists without dbt.
- **Lineage edge**: a table-level link from a source table to a model table, attributed to dbt.
- **Gap entry**: GAP-021 and GAP-022, component dbt-iris.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 5 of 5 artifact nodes (2 models, 3 sources) match an existing asset by full name, on every
  blocking cell where the server test runs, as `admin` and as `reader`; 0 tables are created by the dbt
  ingestion.
- **SC-002**: The lineage holds exactly 4 dbt edges, none missing and none extra, after one run and after
  a second run with the same artifacts.
- **SC-003**: 2 of 2 model descriptions and every documented column description appear on the model
  tables; source descriptions are unchanged.
- **SC-004**: 3 of 3 dbt tests appear as test cases with a passing result.
- **SC-005**: The artifact check (FR-017) passes on all six blocking cells.
- **SC-006**: A developer regenerates the artifacts with one documented command, in under 5 minutes on a
  loaded fixture instance with the package downloads cached, and the tests pass with the result.
- **SC-007**: With `Analytics` excluded, each of the 2 model tables is named in a status warning and the
  run ends without error.
- **SC-008**: The connector package has 0 dbt-specific files, and the gap report has GAP-021 and GAP-022
  passing the gap-report format check.

## Assumptions

- Base: OpenMetadata 2.1.1, as pinned. OpenMetadata's dbt ingestion is used as shipped; dbt artifacts are
  read from local files.
- SPIKE-05's results come from `latest-em` 2026.1 only. The artifact check on every cell covers
  `latest-cd` and `latest-preview`; the dbt project itself is regenerated on one track.
- The CI matrix has no OpenMetadata server, so the ingestion test (FR-018) runs where a server built from
  the overlay is available (locally and at the review checkpoint) and is skipped in CI, as spec 002's
  workflow test is. The artifact check (FR-017) is what runs on every cell.
- The fixture additions (FR-007, FR-008) follow the shared-fixture rules: additive, in this spec's
  change, reviewed by the fixture owner. That review is pending (Henrique Dias).
- SPIKE-05's findings are pending the other developer's review; a review change updates this spec.
- dbt-iris stays at 1.9.2 (released February 2025, community-maintained); a newer release is a new
  decision, not an automatic upgrade.
- The readers' `SELECT` on `Analytics` is a test-fixture grant; for users, the documented grants for dbt
  (spec 005) are `SELECT` on the schemas the models write to.

## Out of Scope

- Changes to dbt-iris (defects go to the gap report).
- Column-level lineage beyond what OpenMetadata derives from the artifacts.
- dbt sources other than local files (cloud storage, dbt Cloud), and running dbt from OpenMetadata.
- Incremental models, snapshots, seeds and exposures in the sample project.
- Running dbt in the CI matrix (an optional scheduled job is a later decision).
