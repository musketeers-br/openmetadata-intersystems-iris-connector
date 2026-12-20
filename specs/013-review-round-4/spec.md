# Feature Specification: Review round 4

**Feature Branch**: `013-review-round-4`

**Created**: 2026-12-19

**Status**: Draft

**Input**: The fourth automated review of the upstream pull request (open-metadata/OpenMetadata#40929, head `454a77fc`) raised
three findings: (1) a table the IRIS sampler skips is recorded as a failure by the profiler; (2) the IRIS median and quartile
expression returns NULL for a single row; (3) the warning-dedup cap has no decision record.

**Depends on**: specs 010, 011 and 012, all merged (base: `main` at `49b23b3`). Implementation starts after spec 012's
`make om-branch` run is closed: `.om/` and `.om-upstream/` have one writer at a time.

**Time box**: hours. One small patch of two shared profiler files, one expression fix, one record, 16 new test cases, one rebuild
(run 7).

**Priority**: finding 1 first; it is the only one that changes what users see in a run, and it can ship alone (its tasks do not
depend on the others).

## Not in this spec

- The description and **Shipping** project of issue #21743: user or maintainer side.
- Opening or merging the pull request. Reply texts are given in chat only; no reply file is kept in the project.
- A random-sampling workaround for IRIS (Constitution: no workaround for an IRIS gap): the percentage stays unsupported; only the
  way the skip is recorded changes.

## Clarifications

### Session 2026-12-19

- Q: Base branch? → A: `main` (specs 010–012 merged).
- Q: Scope? → A: The three findings above only.
- Q: Proof? → A: Offline unit tests that fail before the change; the existing 254 stay green.
- Q: Delivery? → A: Overlay and patches, `make om-branch` run 7, the user's commit and `--force-with-lease` push; replies in chat.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A skipped table is a warning, not a failure (Priority: P1) 🎯 MVP

An administrator sets a percentage sample below 100 on the profiler pipeline (or the login cannot read a table). The profiler
skips each affected table with the one IRIS warning that says why, and the step reports no failure for it, so the run is not
failed or pushed under the success threshold by tables the connector deliberately skipped.

**Why this priority**: today the sampler's refusal is raised from its constructor inside the profiler's runner creation, which is
outside the profiler step's own error handling, so the framework records it as an unhandled failure for every affected table.

**Independent Test**: a unit test that runs the profiler step on a source whose runner creation raises the skip.

**Acceptance Scenarios**:

1. **Given** a source whose sampler refuses a table with a percentage below 100, **When** the profiler step runs it, **Then** the
   step returns no result for the table, records one warning (the IRIS text), and records no failure.
2. **Given** a table the login cannot read (the IRIS-ACCESS skip), **Then** the same.
3. **Given** any other exception raised while creating the runner, **Then** it is still recorded as a failure (a bug is not a skip).
4. **Given** a connector that does not mark any error as skippable, **Then** nothing changes for it.

---

### User Story 2 - The median and quartiles exist for one row (Priority: P2)

A column with one non-null value reports that value as its median and quartiles, as the other dialects do, instead of NULL; the
other small sizes keep the discrete value they have today.

**Independent Test**: execute the compiled expression on an in-memory database for 1 to 4 rows.

**Acceptance Scenarios**:

1. **Given** one non-null row, **When** the first quartile, median or third quartile is computed, **Then** the value is that row's.
2. **Given** 2, 3 or 4 rows, **Then** the values equal those of today (research R2 lists them).
3. **Given** a table with no non-null row, **Then** the result is NULL, as before.

---

### User Story 3 - The cap has its record (Priority: P3)

`docs/decisions/` has one short record stating that past the cap a new key is still reported but not remembered, and why 1000;
the code next to the constant cites it as `ADR:<date>-<slug>`.

### Edge Cases

- A skipped table appears in several runs of one process: one warning per run (the sampler's existing de-duplication) and one
  profiler warning line per table.
- The sample-data (auto-classification) step already honors the skip hook; it is unchanged.
- The data-quality runner creates the same sampler; research R1 says whether it needs the same handling.
- A dimension (GROUP BY) median remains unsupported on IRIS (unchanged).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The profiler step MUST treat an error that the resolved sampler class marks skippable
  (`is_skippable_sampling_error`, the base hook already used by the sample-data step) as a warning with no result and no failure,
  and MUST keep recording every other error as a failure.
- **FR-002**: `IrisSampler` keeps raising its skip from the constructor and keeps marking it skippable; no sampling workaround is
  added.
- **FR-003**: The change to shared files MUST be limited to the profiler step and its source's resolver (about 20 lines), carried
  as patches through `make om-export`; no other shared file changes.
- **FR-004**: The warning record MUST be revised (v4) to say a skipped table is recorded as a warning and not as a failure and
  which framework hook does it; the connector docs row for the percentage and the integration test that counts a skip as a failure
  MUST be updated.
- **FR-005**: The IRIS median expression MUST return the single value for one non-null row and keep its results for 2 to 4 rows;
  a test MUST execute it.
- **FR-006**: A short record for the cap MUST exist and be cited by id next to `REPORT_CAP`.
- **FR-007**: Every new behavior has tests that fail before the change; the existing 254 stay green and the new total is
  recorded (270).
- **FR-008**: Edits to OpenMetadata files are made in `.om/` and exported with `make om-export`; `make om-branch` exits 0 (run 7);
  no file the branch adds cites this repository's records, specs or gap ids by path; no private correspondence, no AI attribution.

### Key Entities

- **Skippable sampling error**: an error a sampler class declares as a skip of one table (the base hook).
- **Profiler step**: `ProfilerProcessor`, which creates the runner for each table and records failures and warnings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A percentage below 100 over N tables: N warnings (one per table), 0 failures from the skip (N failures before).
- **SC-002**: A single non-null row: first quartile, median and third quartile return that value (NULL before for the first quartile).
- **SC-003**: 254 existing tests unchanged and green, plus 16 new test cases (270 in total).
- **SC-004**: `pytest fixtures`, `make docs-check`, `make om-check` pass; `make om-branch` exits 0 (run 7).
- **SC-005**: Every bot finding of this round has a one-paragraph reply in chat.

## Assumptions

- The profiler workflow has no separate sampler step in 2.1.1: its steps are the profiler step and the sink, so the sampler is
  created inside the profiler step (research R1).
- SQLite's `ROUND(x, 0)` and window functions behave like IRIS's for the small inputs of the test; the test states this and the
  optional integration check (T018) confirms it on IRIS.
