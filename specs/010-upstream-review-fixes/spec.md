# Feature Specification: Upstream review fixes

**Feature Branch**: `010-upstream-review-fixes`

**Created**: 2026-12-17

**Status**: Draft

**Input**: The first review of the upstream pull request (open-metadata/OpenMetadata#40929, Draft, branch `feature/iris-connector`, commit `38451bf` on OpenMetadata `main` at `5769fe5`, built by `make om-branch` from this repository's `overlay/` and `patches/`) came back as "Changes requested" with three findings: (1) the driver licensing and extras-placement rule exists only in the pull request text; (2) the connector's code cites decision records, spec numbers and gap ids that are not in OpenMetadata's tree; (3) `IrisConnectionClassConverter` duplicates an existing nested-converter pattern.

**Covers**: FR-22, FR-23, FR-24 (publishing) · **ADRs**: [0003](../../docs/adr/0003-driver-optional-extra.md), [0004](../../docs/adr/0004-namespace-is-database.md), [0006](../../docs/adr/0006-single-type-map.md), [0007](../../docs/adr/0007-vector-optional-enrichment.md), [0008](../../docs/adr/0008-access-gaps-as-warnings.md), [0009](../../docs/adr/0009-exclusions-as-filter-patterns.md), [0015](../../docs/adr/0015-dialect-state-presets.md), [0016](../../docs/adr/0016-iris-sampler.md) (the sources of the new records)

**Time box**: hours, not days. Small spec: records, comment rewrites, one Java change, one rebuild.

**Out of scope**: any change of connector behavior; new features; the review of the other parts of the pull request beyond the self-review task; opening or merging the pull request.

## Clarifications

### Session 2026-12-17

Decided when the work was dispatched; inputs, not open questions:

- Q: Where do the new records live? → A: In OpenMetadata's tree, as `docs/decisions/YYYY-MM-DD-slug.md`, in
  OpenMetadata's own record format and cited as `ADR:<date>-<slug>`. They enter this repository as overlay files
  (`overlay/docs/decisions/…`), written in `.om/` and exported with `make om-export`; nothing is edited by hand in
  the work directory of `make om-branch`.
- Q: Which records? → A: At least the four the reviewer named: the schema-filter replacement rule,
  Namespace-is-Database, the IRIS warning and skip policy, the dialect state preset; plus the driver rule (finding 1).
- Q: What happens to citations of our own repository? → A: Every citation becomes `ADR:<date>-<slug>` or is removed
  or rewritten as self-contained text. A gap report may appear only as a URL inside a record, never as a bare id.
- Q: What about the Java converter? → A: Delete it and register IRIS as a nested entry. The masking of the password
  must keep working; it is the fix recorded as T042 of spec 000.
- Q: Who does what afterwards? → A: The implementer changes the files and rebuilds the branch; the user
  force-pushes it to the fork and answers the reviewer.
- Q: Does the constitution change? → A: Not in this spec. A separate amendment may be in progress: the plan reads
  the current file at implementation time.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A maintainer can read every rule the code relies on (Priority: P1)

A maintainer of OpenMetadata who reads the IRIS connector finds, in `docs/decisions/`, a short record for each
rule the code depends on: why the driver is an optional extra (and also in three aggregate extras), how the default
schema filter and a pipeline filter interact, what one IRIS service and its Namespace mean for the Database name
and the FQN, how access gaps and unsupported features are reported, why the dialect's state is preset, and how
column types are chosen. Each record is short, self-contained and in OpenMetadata's format, and each is cited from
the code it governs.

**Why this priority**: it is the reviewer's main request, and several of these rules are contracts that callers
(UI, pipelines, other connectors' maintainers) have to agree with.

**Independent Test**: read the six records without access to this repository: each states its rule, its context,
its consequences and the guard (a test or "reviewer") without referring to anything outside OpenMetadata's tree.

**Acceptance Scenarios**:

1. **Given** the upstream branch, **When** `docs/decisions/` is listed, **Then** the records named in the plan are
   there, each named `YYYY-MM-DD-slug.md` with `Status`, `Revisions`, `Deciders`, `Guard`, `Related`, `Context`,
   `Decision`, `Consequences`.
2. **Given** the `iris` entry in `ingestion/setup.py`, **When** a contributor reads it, **Then** a comment next to it
   cites the driver record as `ADR:<date>-<slug>`.
3. **Given** the driver record, **When** it is compared with the lock file of the branch, **Then** the aggregates it
   lists (`all`, `all-dev-env`, `slim`) are exactly the extras that install the driver and the dialect, and it
   says they are never a core dependency and never vendored, because their licence is InterSystems' own.
4. **Given** any record, **When** it names a test or check as its guard, **Then** that test or check exists in the
   branch.

---

### User Story 2 - No citation in the branch points outside OpenMetadata's tree (Priority: P1)

A reader of the connector's code, tests and data files never meets `ADR-0009`, `spec 006`, `GAP-008`, `research R2`,
`FR-013`, `SPIKE-04` or a reference to another repository. Where a comment explained itself by citing one of
those, it now says the rule in its own words or cites an `ADR:<date>-<slug>` record that exists in the branch.

**Why this priority**: it is the second finding, and a citation that cannot be resolved is worse than none.

**Independent Test**: an offline check scans everything the branch adds and fails on any such token; the connector's
unit tests are unchanged and green, and the Python files are equal before and after once comments, docstrings and
the cited strings are set aside.

**Acceptance Scenarios**:

1. **Given** `overlay/` after the change, **When** the citation check runs, **Then** it finds no `ADR-<digits>`,
   `spec <digits>`, `GAP-<digits>`, `research R<digits>`, `FR-`/`SC-<digits>`, `SPIKE-<digits>` and no mention of
   another repository or of the constitution, in any file the upstream branch adds.
2. **Given** an `ADR:<date>-<slug>` citation in a file the branch adds or edits, **When** the check runs, **Then**
   it resolves to a record in `docs/decisions/` of the branch, or the check fails naming the citation.
3. **Given** the same source tree, **When** comments, docstrings and the strings that carried a citation are
   normalized, **Then** the syntax tree of every Python file is unchanged (no behavior change).
4. **Given** the connector's unit tests, **When** they run before and after, **Then** the same tests (236 on the
   branch) pass.
5. **Given** the generated type table of the connector's docs page, **When** a mapping note that cited a spec is
   reworded, **Then** `make docs-check` passes with the regenerated table.

---

### User Story 3 - One converter pattern, with the masking intact (Priority: P1)

The server masks the IRIS connection's secrets through the same nested-converter registration other connections
use, and the dedicated `IrisConnectionClassConverter` class is gone.

**Why this priority**: it is the third finding, and a mistake here would bring back the unmasked password that
spec 000's T042 fixed.

**Independent Test**: the existing coverage test passes with the nested entry and fails when the entry is taken out,
naming the IRIS properties.

**Acceptance Scenarios**:

1. **Given** the branch, **When** `ClassConverterFactory` is read, **Then** `IrisConnection` has a nested entry for
   `authType` (basic authentication) and `sslConfig` (the validated SSL client configuration) in
   `NESTED_CONFIG_CONVERTERS`, and the dedicated converter class and its entry in the converter map are gone.
2. **Given** the change, **When** `NestedSecretConverterCoverageTest` runs, **Then** both tests pass.
3. **Given** the IRIS entry removed on purpose (a negative control, not exported), **When** the same test runs,
   **Then** it fails and names `IrisConnection.authType` and `IrisConnection.sslConfig`; the entry is then restored
   and the test passes again.
4. **Given** the formatting check, **When** `make om-branch` runs, **Then** the Java format check passes.

---

### User Story 4 - The rebuilt branch answers the review (Priority: P1)

The maintainer of the branch rebuilds it from the committed overlay with `make om-branch`; the new tree and commit are
recorded; the user pushes it to the fork branch and tells the reviewers what changed, finding by finding.

**Why this priority**: the review is only answered when the pull request shows the change.

**Independent Test**: the run's report says every check passed (exit 0), lists the new record files and the deleted
Java file in the diff, and carries a new commit and tree id; the reply text covers all three findings.

**Acceptance Scenarios**:

1. **Given** the committed overlay and patches, **When** `make om-branch` runs, **Then** it exits 0, check 1 (paths)
   passes with the new `docs/decisions/*.md` paths and without the Java file, and the report is saved as the next
   run report under `docs/release/om-branch/`.
2. **Given** the report, **When** it is compared with run 3, **Then** the differences are exactly: the records
   added, the Java file removed, the edits to Python comments, and `setup.py`'s comment.
3. **Given** the branch, **When** the user force-pushes it to `feature/iris-connector` on the fork, **Then** the
   pull request shows the new commit; the reply text of this spec is posted and names, per finding, what changed
   and where.
4. **Given** the pull request description and the pre-open checklist, **When** they mention the converter or the
   driver rule, **Then** they match the new state (nested entry; rule cited as a record in the tree).

---

### User Story 5 - The final diff is self-reviewed against the review guide (Priority: P2)

The implementer reads the final diff of the branch against OpenMetadata's `REVIEW.md` and fixes any finding that
would be red, so the next review round has less to find. This closes the open item of the pre-open checklist about
the review guide.

**Why this priority**: it reduces rounds, but the three findings come first.

**Independent Test**: a table in research.md lists each `REVIEW.md` rule applicable to this diff with its verdict and
the fix or the reason none is needed.

**Acceptance Scenarios**:

1. **Given** the final diff, **When** the self-review is done, **Then** every rule of `REVIEW.md` that applies has a
   verdict, and every red one is fixed in the overlay and the branch rebuilt (or deferred with a reason and an issue).

---

### Edge Cases

- A citation sits inside a string that is shown to users or compared in a test (ten such strings exist): its text
  changes, so the proof treats those strings separately and the affected tests still pass.
- A record would need a fact only the gap report holds: it states the fact in its own words and may link the public
  gap report by URL; it never uses a bare gap id.
- A citation names a record that does not exist in OpenMetadata's tree yet (a record cited by the code of another
  connector): out of scope; only citations of this connector are handled.
- The test comment that says query-log lineage "is spec 010" meant a future spec number that is now used by this
  spec: the comment is rewritten without any number.
- OpenMetadata's `main` moved since run 3: `make om-branch` records the new base; a conflict gives exit code 2 and is
  handled as in spec 009.
- The nested-converter entry makes the base's own coverage test run on IRIS: if the test finds another uncovered
  IRIS property, that is a real masking gap and is fixed in the same change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The branch MUST contain a decision record, in OpenMetadata's format, for the driver rule: the driver
  and dialect are installed only through the `iris` extra and the `all`, `all-dev-env` and `slim` aggregates, are
  never a core dependency and never vendored, because their licence is InterSystems' own.
- **FR-002**: `ingestion/setup.py` MUST cite that record as `ADR:<date>-<slug>` next to the `iris` entry.
- **FR-003**: The branch MUST contain records for: the schema-filter rule (the connection's default schema filter
  applies only when the pipeline has none; a pipeline pattern replaces it entirely; one function serves the metadata
  and lineage sources), Namespace-is-Database (one service is exactly one IRIS Namespace, which is the Database name
  and part of the FQN), the IRIS warning and skip policy (fixed `IRIS-ACCESS`, `IRIS-UNKNOWN-TYPE`,
  `IRIS-VECTOR-GRANT`, `IRIS-VECTOR-PARAMS` and `IRIS-PROFILER-UNSUPPORTED` prefixes, never failures; percentage
  sampling below 100% skips the table), the dialect state preset (version from a plain `$ZVERSION` read, dictionary
  access from a real probe), and the type table (one table for column types; VECTOR enrichment is optional and falls
  back to VARCHAR).
- **FR-004**: Each record MUST be short, self-contained and factual, readable without this repository, with a
  `Guard` that names an existing test or check, or `reviewer`.
- **FR-005**: Every citation of a record, spec, gap, research note or requirement of this repository in a file the
  upstream branch adds MUST be removed, rewritten as self-contained text, or replaced by `ADR:<date>-<slug>` of a
  record in the branch. This covers the connector, its tests, the test data and the type notes.
- **FR-006**: A gap report MAY be named only as a URL inside a record, never as a bare id anywhere.
- **FR-007**: The rewrite MUST NOT change behavior: the connector's unit tests are unchanged and green, and the
  syntax trees are equal once comments, docstrings and the strings that carried a citation are set aside.
- **FR-008**: An offline check MUST fail when a file the branch adds contains a forbidden token (list in the plan) or
  an `ADR:<date>-<slug>` citation that does not resolve to a record of the branch.
- **FR-009**: `IrisConnectionClassConverter.java` MUST be deleted and `IrisConnection` MUST be registered in
  `NESTED_CONFIG_CONVERTERS` of `ClassConverterFactory` with `authType` and `sslConfig`; its line in the converter map
  MUST be removed.
- **FR-010**: `NestedSecretConverterCoverageTest` MUST pass, and a negative control MUST show that it fails, naming
  the IRIS properties, when the entry is removed. The result of both runs is recorded.
- **FR-011**: Every change to an OpenMetadata file MUST be made in `.om/` and exported with `make om-export`; no file
  of the work directory of `make om-branch` is edited by hand.
- **FR-012**: The contract of `make om-branch` (contents table and "never in the branch" list) MUST be updated for
  the new paths and the removed converter, and `make om-branch` MUST exit 0 on the committed state, with a new report
  saved under `docs/release/om-branch/`.
- **FR-013**: The pull request description and the pre-open checklist MUST match the new state.
- **FR-014**: A reply text for the reviewers MUST exist, naming per finding what changed and where, in plain
  language, without any reference to private correspondence.
- **FR-015**: The final diff MUST be reviewed against OpenMetadata's `REVIEW.md`, with a verdict per applicable rule,
  and every red verdict fixed or deferred with a reason and an issue.
- **FR-016**: Nothing in this change MAY vendor the driver or the dialect, add a workaround for an IRIS limitation, or
  add AI attribution to any commit or text.

### Key Entities

- **Decision record**: one file in `docs/decisions/` of the branch, with a stable name and a guard.
- **Citation**: a reference in code or text to a record; allowed only as `ADR:<date>-<slug>` of a record in the branch.
- **Nested converter entry**: the registration that lets the server walk into `authType` and `sslConfig` to mask and
  encrypt their secrets.
- **Branch report**: the output of a `make om-branch` run (base, tree, files, checks).
- **Reviewer reply**: the text that tells the reviewers what changed per finding.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 6 records in the branch, each under about 40 lines, each readable without this repository, each with a
  guard that exists.
- **SC-002**: 0 forbidden tokens in the files the branch adds; 0 unresolved `ADR:` citations (the new check passes).
- **SC-003**: The connector's unit tests: the same 236 tests, all passing, before and after; the syntax-tree
  comparison finds no difference outside comments, docstrings and the cited strings.
- **SC-004**: `NestedSecretConverterCoverageTest`: 2 of 2 pass with the entry; the negative control fails naming both
  IRIS properties.
- **SC-005**: `make om-branch` exits 0 with all checks passing; the diff against run 3 contains exactly the changes
  of this spec.
- **SC-006**: All three findings answered in one reply and one force-push.
- **SC-007**: The self-review lists every applicable `REVIEW.md` rule with a verdict, and no red verdict is left
  unaddressed.
- **SC-008**: From the start of the work to the rebuilt branch: hours, within one working day.

## Assumptions

- The branch keeps its one-commit shape; the force-push replaces that commit. The pull request remains a Draft until
  the user decides otherwise.
- OpenMetadata's record format and the nested-converter registration are as in the repository at `main` `5769fe5`
  (the same file layout exists at the pinned 2.1.1, where `NestedConfigClassConverter` and its test already exist).
- The date of all new records is the day they are written (they share one date); `Revisions` shows `v1` with that
  date. Records are never renamed afterwards.
- The reviewer is an automated one; its findings are treated like any reviewer's, and the same reply is suitable
  for human reviewers.
- The implementer owns `.om/` while this spec is implemented: only one worktree edits it at a time.
