# Feature Specification: Review round 5

**Feature Branch**: `015-review-round-5`

**Created**: 2026-12-22

**Status**: Draft

**Input**: The fifth automated review of the upstream pull request (open-metadata/OpenMetadata#40929, head `8175544`)
has five open findings: (1) the IRIS default schema excludes and the `USER` Namespace default are not recorded, and
`^Ens` hides user schemas such as `Ensure`; (2) Test Connection fails a Namespace that has views and no tables;
(3) a data-quality run with a percentage sample below 100 fails the table instead of skipping it; (4) `table_fqn()`
unwraps names by hand; (5) two warning-dedup structures have no cap.

**Depends on**: specs 010 to 014, all merged (base: `main` at `f3a9e9e`). Implementation starts when no other session
holds `.om/` and `.om-upstream/` (one writer at a time).

**Time box**: a day. Two shared data-quality files get one small patch (finding 3), the rest is overlay code, tests and
records. One rebuild (`make om-branch` run 9).

## Findings, verified against the code

Each finding was checked in the overlay and in the base OpenMetadata 2.1.1 tree before it was accepted.

| # | Bot | Claim | Verdict | Evidence |
|---|---|---|---|---|
| 1 | Gitar | No record for the default `schemaFilterPattern.excludes` and the `USER` default; `^Ens` hides `Ensure` | **Partial** | Two records exist: the default filter (lists the three excludes and why) and one Namespace per service. They do not say that the `namespace` default is `USER` (a form prefill; the field is required), nor that a pattern is matched case-insensitively from the start of the name (`filter_by_schema` uses `re.match(..., re.IGNORECASE)`), so `^Ens` also hides `Ensure`, `Ensemble_Notes` and `ens_data`. The over-match is **true**. |
| 2 | Greptile P1 | `GetTables` fails when no table is visible, even with readable views, and it runs at source start | **True** | `_check_tables` (`iris/connection.py`) raises "No table is visible…" when no in-scope schema lists a table; `GetTables` is `mandatory: true` in `testConnections/database/iris.json`, and `CommonDbSourceService` runs the steps when the workflow starts. |
| 3 | Greptile P1 | A data-quality run with a percentage below 100 fails with "Unhandled" | **True** | `TestCaseRunner._run` calls `get_test_suite_runner` before any `try`; `BaseTestSuiteRunner.create_data_quality_interface` builds the sampler, whose constructor raises `IrisSamplingSkippedError`; `ReturnStep.run` records a failure. Spec 013 fixed the profiler step only and left this one out (its research, T006). |
| 4 | Greptile P2 | `table_fqn()` uses `getattr(..., "root")` instead of `model_str()` | **True** | `model_str` exists in the base tree (`metadata/ingestion/ometa/utils.py`) and is the project's helper. |
| 5 | Greptile P2 | `report_once()` keeps an uncapped set per client; `UnknownTypes.first_seen` is uncapped | **True** | `_REPORTED` holds a plain `set` per client; `UnknownTypes.first_seen` is a plain `dict`. Weak keys free the first only when the client dies, so a run is unbounded. `first_report`/`REPORT_CAP` (spec 012) already bound the other sets. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A Namespace with only views can be ingested (Priority: P1)

A user whose login, or whose Namespace, has views and no base tables presses Test Connection and runs metadata ingestion.

**Independent Test**: the offline connection-check tests, and the Test Connection integration test against the fixtures.

**Acceptance Scenarios**:

1. **Given** in-scope schemas with views and no tables, **When** `GetTables` runs, **Then** it passes.
2. **Given** in-scope schemas with tables, **When** it runs, **Then** it passes as before.
3. **Given** in-scope schemas with neither a table nor a view, **When** it runs, **Then** it still fails, with a message that names both.
4. **Given** no schema passes the filter, **When** `GetViews` runs, **Then** it fails as before.

### User Story 2 - A data-quality run skips a table the sampler skips (Priority: P1)

A data-quality pipeline whose profile sample is below 100 percent, or whose table cannot be read, no longer reports the table as a failure.

**Independent Test**: three offline tests that run the real `TestCaseRunner` on a fake source (as spec 013 did for the profiler).

**Acceptance Scenarios**:

1. **Given** a percentage sample below 100, **When** the test-case processor handles the table, **Then** one status warning names the table and its reason, no failure is recorded, and no test result is produced for it.
2. **Given** an `IRIS-ACCESS` skip, **Then** the same.
3. **Given** any other exception while the runner is created, **Then** the failure is recorded as today (a bug is not a skip).

### User Story 3 - The defaults are recorded, and `^Ens` stops hiding user schemas (Priority: P2; decided: option B, anchor the default)

A maintainer reads one place that states what the connector excludes by default and why.

**Acceptance Scenarios**:

1. **Given** the records, **When** read, **Then** they state the three default excludes, the case-insensitive prefix matching, the `USER` default and that the pipeline's pattern replaces the default.
2. **Given** the anchored default, **When** it is applied to the schema names `Ens`, `Ens_Config`, `EnsLib_HL7`, `EnsPortal` and `Ensure`, `Ensemble_Notes`, `ens_data`, **Then** the first four are excluded and the last three are kept.

### User Story 4 - Shared helpers and bounded caches (Priority: P2)

**Acceptance Scenarios**:

1. **Given** an entity with or without a fully qualified name, **When** `table_fqn()` runs, **Then** it returns the same strings as today, through `model_str`.
2. **Given** more than `REPORT_CAP` distinct keys, **When** warnings are reported, **Then** every new key is still reported, and neither the sampler's set nor `UnknownTypes.first_seen` grows past the cap.

### Edge Cases

- A view-only login that sees no schema at all still fails `GetSchemas`.
- The empty-list case of finding 2 (a Namespace with nothing) stays a failure on purpose: it is the signal of a wrong Namespace or a login with no `SELECT`, and the failure names both objects.
- A data-quality table the sampler skips produces no test results; its test cases keep their previous results on the server.
- Past the cap a repeated key may be reported twice; a warning is never lost (spec 012's rule).
- The anchored pattern `(?-i:^Ens(?:$|[A-Z_]))` uses a case-sensitive scoped flag; it must survive the UI, YAML and the schema generator, and the offline test and the generated schema check cover it. A user schema named `EnsFoo` is still hidden.

## Requirements *(mandatory)*

- **FR-001**: `GetTables` MUST pass when at least one in-scope schema lists a table **or** a view, and fail only when none lists either, with a message naming both. `GetViews` and the other steps are unchanged.
- **FR-002**: The failure message of FR-001 MUST say that the login may lack `SELECT` or the Namespace may be wrong (Nothing Silent; no weaker warning).
- **FR-003**: The data-quality processor MUST NOT record a failure for an exception that the table's sampler class declares skippable through `is_skippable_sampling_error`; it MUST record one status warning with the table and the reason, and return no results for it. Every other exception MUST still raise.
- **FR-004**: The hook MUST resolve the sampler class the way `create_data_quality_interface` does, so the answer comes from the class that raised.
- **FR-005**: The change to shared files MUST be limited to `ingestion/src/metadata/data_quality/processor/test_case_runner.py` and `ingestion/src/metadata/data_quality/runner/base_test_suite_source.py`, each as one patch of a few lines, delivered by `patches/` and `make om-branch`.
- **FR-006**: `table_fqn()` MUST use `model_str`, and keep its `"unknown"` fallback.
- **FR-007**: `report_once` and `UnknownTypes` MUST bound their remembered keys with the policy and constant of `first_report`/`REPORT_CAP`, which move to a leaf module so that `types.py` and `sampler.py` can import them without a cycle; `metadata.py` keeps importing them.
- **FR-008**: Records: extend `…warning-dedup-sets-are-capped-at-1000-keys` (v2), `…iris-access-gaps-and-unsupported-features-are-warnings-never-failures` (v5, the data-quality step), `…the-iris-default-schema-filter-yields-to-the-pipelines-schema-filter` (v2: the case-insensitive matching rule, why `^Ens` over-matched, and the anchored default `(?-i:^Ens(?:$|[A-Z_]))`), and `…one-iris-service-is-one-namespace-and-the-namespace-is-the-database` (v2: the `USER` default); add one new record for the `GetTables` rule. Records are dated, never renamed, and cited as `ADR:<date>-<slug>` in the code they guard.
- **FR-009**: Docs and the Gap Report MUST match the behavior: the connector docs' Test Connection and filter paragraphs, the YAML example, `docs/adr/0009` (an amendment for the anchored pattern), and the GAP-014 and limitations lines that say what happens to a skipped table.
- **FR-010**: The default exclude in `irisConnection.json` MUST become `(?-i:^Ens(?:$|[A-Z_]))` (the `^%` and `^INFORMATION_SCHEMA$` excludes unchanged); the generated `serviceConnection.json` follows from `make om-branch`. No fixture catalog change is needed. If one is wanted for a live check of the filter, it is a separate, additive version.
- **FR-011**: The overlay reaches the upstream branch only through `make om-export`, `make om-check`, `make om-branch` (run 9, with a report); the rebuild's basedpyright and patch-hygiene checks must pass.

### Not in this spec

- Raising or merging anything upstream; reply texts for the bots are given in chat only.
- A random-sampling workaround (no workaround for an IRIS gap): the percentage stays unsupported.
- A table-level include list for Ensemble packages, or reading Ensemble package metadata to decide what is system.
- A multi-Namespace service.

## Success Criteria

- **SC-001**: A view-only fixture schema passes `GetTables` (offline), and the existing Test Connection integration test still passes on every cell.
- **SC-002**: The data-quality skip tests fail before the patch (percentage and access) and pass after it; the `ValueError` guard passes both times.
- **SC-003**: `grep -rn 'getattr(.*"root"' overlay/ingestion/src/metadata/ingestion/source/database/iris/` prints nothing.
- **SC-004**: A test sets `REPORT_CAP` low and shows each structure stops growing, with every new key still reported.
- **SC-005**: `make om-check`, `make om-branch` (run 9), `make docs-check`, `make docs-types` and the full overlay test suite pass; the report lists the two new shared-file patches.
- **SC-006**: No file names a person, a sponsor, a local path or a token.

## Assumptions

- The decisions listed in `plan.md` are approved before implementation starts.
- The three IRIS images are local; no new image, volume or build is needed.
