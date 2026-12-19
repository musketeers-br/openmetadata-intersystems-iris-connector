# Feature Specification: Review round 3

**Feature Branch**: `012-review-round-3`

**Created**: 2026-12-19

**Status**: Draft

**Input**: The third automated review of the upstream pull request (open-metadata/OpenMetadata#40929, head `3ea18749`) raised
five new findings, and four older Greptile P2 findings were left for this round so the pull request is clean before the human
reviewers read it.

**Depends on**: specs 010 and 011, both merged (base: `main` at `5dd0d2c`). Implementation starts after spec 011's
`make om-branch` run is closed: `.om/` and `.om-upstream/` have one writer at a time.

**Time box**: hours. Small code changes, about 11 new tests, two new records, one rebuild (run 6).

**Priority**: finding 2 (the default lineage run fails) is the one that matters most to users: a default configuration ends
in a failed source step. It is first in the task order and can ship alone (its tasks do not depend on any other story).

## Not in this spec

- The description and the **Shipping** project of issue #21743 (the "PR checklist incomplete" check): only the user or a
  maintainer can fix them.
- Opening, merging or re-requesting review of the pull request. Reply texts are given in chat only; no reply file is kept in
  the project.
- Any behavior change beyond the items below.

## Clarifications

### Session 2026-12-19

Decided when the work was dispatched; inputs, not open questions:

- Q: Base branch? → A: `main` (specs 010 and 011 are merged).
- Q: Scope? → A: The five new findings and the four older P2 findings (a to d). The two nits deferred in spec 010 are
  included as one small task because they are trivial.
- Q: Proof? → A: Offline unit tests that fail before the change and pass after it; the existing 243 connector tests stay green.
- Q: Delivery? → A: Overlay, `make om-branch` run 6, the user's commit and `--force-with-lease` push; replies in chat.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The default lineage run does not fail (Priority: P1) 🎯 MVP

An administrator adds a lineage ingestion for an IRIS service and keeps the default settings (`processQueryLineage` is on by
default). The run produces the view lineage and ends without a failed step; the part that cannot be done on IRIS (reading a query
log) is one visible warning, not an exception.

**Why this priority**: today the source reaches `get_sql_statement()` after the view lineage and raises `AttributeError`.

**Independent Test**: unit tests that run the lineage source with the default pipeline configuration.

**Acceptance Scenarios**:

1. **Given** the default configuration and no query-log file, **When** the lineage source runs, **Then** the view lineage is
   produced, one `IRIS-LINEAGE-UNSUPPORTED` warning is recorded for the run, and no exception is raised.
2. **Given** `processQueryLineage` off, **When** it runs, **Then** no warning is recorded (nothing was asked for).
3. **Given** a query-log file path in the configuration, **When** it runs, **Then** the base behavior is unchanged (the file is
   read; the warning does not apply).

---

### User Story 2 - A failed listing is a warning, not a failed schema (Priority: P1)

If the framework's listing of tables or views returns a lazy iterable and the database error happens while it is read, the
error is caught by the same handler as an immediate failure: one `IRIS-ACCESS` warning, an empty listing, no exception.

**Independent Test**: a fake parent whose listing is a generator that raises a database error when iterated.

**Acceptance Scenarios**:

1. **Given** a tables listing that raises while iterated, **When** `query_table_names_and_types` runs, **Then** it returns an
   empty result and records one `IRIS-ACCESS` warning for the schema.
2. **Given** the same for views, **Then** the same.
3. **Given** a listing that works, **Then** the result is the same rows as before.

---

### User Story 3 - TLS temporary files do not outlive the run (Priority: P2)

A run with TLS configured leaves no CA, certificate or key file behind once its connection is gone, including the engines that
samplers take from the framework without closing the owner.

**Independent Test**: a test that builds the client, sees the files exist while the engine lives, and sees them gone after the
engine is released.

**Acceptance Scenarios**:

1. **Given** a client built with a CA, certificate and key, **When** its engine is garbage collected, **Then** the three files
   are gone.
2. **Given** an engine that was disposed but is still referenced, **When** it connects again, **Then** the files are still
   there (a disposed engine can reconnect; the files go with the engine, not with `dispose()`).
3. **Given** the owner's `close()`, **Then** the files are gone as before, and a second cleanup does no harm.

---

### User Story 4 - The two rules have their records (Priority: P2)

A reader of the pull request finds, in `docs/decisions/`, one record that states the VECTOR cache rule (published only when
complete, under a per-source lock, a failed read attempted and warned once per run) and one that states that a profile query
wins over a percentage sample, each cited by `ADR:<date>-<slug>` from the code it governs.

**Acceptance Scenarios**:

1. **Given** `iris/metadata.py` and `iris/sampler.py`, **When** they are read, **Then** each cites its record by id and the id
   resolves to a file in `docs/decisions/`.
2. **Given** each record, **Then** it states its rule in one clear sentence in the Decision section and names its guard tests.

---

### User Story 5 - The older P2 findings are closed (Priority: P3)

- **a**: the two warning-dedup sets are bounded; the VECTOR map is documented as a fixed-size lookup (a record says why).
- **b**: the IRIS median SQL lives in the connector's own `iris/compiles.py`; the patch of the shared profiler file is gone.
- **c**: the icon import is checked against the file's own pattern and the design-system rule; the decision is recorded in the
  reply (no code change unless the check finds one).
- **d**: the docstring that only repeats the method name is reworded; the same check is made on the other overlay classes. The
  two nits of spec 010 are fixed with it.

**Acceptance Scenarios**:

1. **Given** more distinct objects than the cap, **When** gaps are reported, **Then** memory stays bounded and every warning is
   still recorded (past the cap a warning may repeat, never vanish).
2. **Given** the median SQL for IRIS, **When** the profiler compiles it, **Then** the text is identical to before (the existing
   median tests stay green) and `patches/` no longer holds a patch of `median.py`.

---

### Edge Cases

- A parent listing that raises a non-database error: it propagates (a bug is not swallowed).
- `queryLogFilePath` set together with the default flags: the file is read; nothing else changes.
- An engine garbage collected twice, or cleaned by `close()` and then by the finalizer: the second cleanup is a no-op.
- A disposed engine that reconnects: its TLS files must still exist.
- Past the dedup cap, the same object and feature may warn more than once; no warning is lost.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: With the default configuration the IRIS lineage source MUST end without an exception: the unsupported query-log
  read is one `IRIS-LINEAGE-UNSUPPORTED` status warning per run, the view lineage is still produced, and a configured
  `queryLogFilePath` keeps its base behavior.
- **FR-002**: The lineage gap MUST be a numbered entry in the gap report, linked from the connector docs page; the warning
  policy record MUST list the new warning code.
- **FR-003**: `query_table_names_and_types` and `query_view_names_and_types` MUST materialize the parent's result inside the
  access-gap block; every other `report_access_gap` site MUST be checked and the result listed in research.
- **FR-004**: The TLS files of a client MUST be removed when its engine is released, whoever releases it, and when the owner is
  closed; they MUST NOT be removed by `dispose()` alone.
- **FR-005**: Two new records MUST exist in OpenMetadata's decision format, dated the day they are written, and be cited by id
  from the code they govern; the older warning record gains a revision that lists the new warning code.
- **FR-006**: `_access_gaps_reported` and `_vector_params_reported` MUST be bounded by a documented cap; at the cap nothing is
  stored and nothing is suppressed. `_vector_cache` stays a plain map; the record says why (its size class is the number of
  VECTOR columns, read once).
- **FR-007**: The IRIS median expression MUST be registered from `iris/compiles.py`, produce the same SQL text as before, and
  the patch of the shared `median.py` MUST be removed (with its reviewed copy, if any).
- **FR-008**: Every new behavior MUST have tests that fail before the change; the existing 243 connector tests stay green and
  the new total is recorded.
- **FR-009**: Edits to OpenMetadata files are made in `.om/` and exported with `make om-export`; `make om-branch` exits 0 on the
  committed state (run 6) and its diff against run 5 lists only this spec's files; no file the branch adds cites this
  repository's records, specs or gap ids by path; no private correspondence, no AI attribution.

### Key Entities

- **Query-log lineage**: lineage built from a database's own record of executed statements; IRIS has none to read.
- **Access-gap set / vector-parameter set**: per-run sets that keep a warning from repeating.
- **TLS owner and engine**: the connection object that makes the files, and the engine that outlives it in samplers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A default-configuration lineage run: 0 exceptions, 1 `IRIS-LINEAGE-UNSUPPORTED` warning, the view lineage intact.
- **SC-002**: A listing that fails during iteration: 1 `IRIS-ACCESS` warning, an empty result, 0 exceptions.
- **SC-003**: After the engine is released: 0 TLS files left (3 before the change).
- **SC-004**: 243 existing connector tests unchanged and green, plus 11 new ones (254 in total).
- **SC-005**: `pytest fixtures`, `make docs-check` and `make om-check` pass; `make om-branch` exits 0 (run 6).
- **SC-006**: Every bot finding of this round has a one-paragraph reply (in chat) that says what changed, or why nothing did.

## Assumptions

- The IRIS connection schema declares `supportsLineageExtraction`, which makes the base source reach the query-log path; the base
  source guards that path with this property alone. Removing the property would also remove the log-file path and change the
  generated model and the form, so the plan overrides the path instead (research R2).
- IRIS has no accessible record of executed statements that the connector can read with the login's least privilege; the gap
  entry says so.
- `weakref.finalize` is available and runs at interpreter exit as well as on garbage collection.
