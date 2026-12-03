# Feature Specification: Release and upstream

**Feature Branch**: `009-release-upstream`

**Created**: 2026-12-03

**Status**: Draft

**Input**: User description: "Publish the connector. The project is open source in a public GitHub repository with licence, README, install instructions and the demo, and listed and approved on InterSystems Open Exchange. A pull request adding the connector to OpenMetadata's main repository is opened following its connector development and review guides, referencing issue #21743, with the driver as an optional extra, and kept active through review. A gap report lists every IRIS or driver limitation found, with reproduction steps."

**Covers**: FR-22, FR-23, FR-24 · **Architecture**: AD-3 ([ADR-0003](../../docs/adr/0003-driver-optional-extra.md), driver as an optional extra), AD-13 ([ADR-0013](../../docs/adr/0013-gap-report.md), limitations go to the gap report, never into workarounds) · **ADRs**: [0014](../../docs/adr/0014-repository-topology.md) (repository topology)

**Dates**: review checkpoint 2026-12-11; upstream pull request about 2026-12-14; delivery 2026-12-18.

**Out of scope**: waiting for the merge (outside our control); the contents of `make om-branch`'s internals (Henrique Dias builds it); any report to InterSystems, OpenMetadata or dbt-iris as a planned action (optional, the user's call).

## Clarifications

### Session 2026-12-03

Decided when the work was dispatched; inputs, not open questions:

- Q: Who builds `make om-branch`? → A: Henrique Dias. This spec gives only its contract (what goes in, what
  comes out, what the branch must contain).
- Q: Who opens the upstream pull request and when? → A: The user (henryhamon), about 14 December. Before it, an
  announcement in OpenMetadata's contributor Slack channel; the review checkpoint is 11 December.
- Q: What does OpenMetadata's review ask for? → A: A test for each change (`REVIEW.md`), a screen recording for UI
  changes, and an active pull request: its stale bot closes inactive pull requests after about 37 days.
- Q: When is the regular-expression gap (GAP-019) re-checked against OpenMetadata? → A: On OpenMetadata's
  current main, before the upstream issue or pull request is opened. Henrique confirms the date.
- Q: Who writes the Open Exchange listing? → A: The user. This spec only gives the content checklist;
  "approved" is an external, human step.
- Q: Do reports to other projects belong in the plan? → A: No. They are optional and the user's call, listed as
  an inventory, never as planned actions.
- Q: The 008 follow-ups (the demo token read from an environment variable instead of pasted into tracked YAML;
  a `hosts` parameter on the TLS helper instead of the SAN shortcut in the demo's TLS script)? → A: The plan
  decides whether each folds into this spec's tasks or stays out.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A stranger can find, trust and run the project (Priority: P1)

A developer who finds the public repository can tell within minutes what it is, under which licence, how to
install the connector (including the optional driver extra and its separate terms), how to try it with the
demo, where its known limitations are, and how to report a problem. Nothing in the repository still says "work
in progress", points at private places, or contains a secret.

**Why this priority**: the repository is the deliverable that exists whatever happens upstream, and
OpenMetadata's reviewers will read it.

**Independent Test**: a reviewer who has never seen the project follows the README from a clean machine's point
of view (read only) and answers a short checklist: what it is, the licence, the install command, the demo
command, the limitations page.

**Acceptance Scenarios**:

1. **Given** the default branch, **When** a reader opens the README, **Then** it states what the connector is,
   its supported OpenMetadata version, the licences (repository root, the part under OpenMetadata's licence,
   the driver extra's separate terms), the install steps, the demo command and the link to the limitations.
2. **Given** the whole repository, **When** the public-text check runs, **Then** it finds no secret, no token,
   no path of a personal machine, no status text that says the project is unfinished, and no statement that
   quotes or summarizes private correspondence.
3. **Given** the licence files, **When** they are compared with the constitution's licensing rule, **Then** every
   directory has the licence the rule assigns to it.

---

### User Story 2 - An upstream-ready branch can be built from the overlay (Priority: P1)

The maintainer who builds the pull request runs one command that produces, from this repository's overlay and
patches, a branch of OpenMetadata that contains the connector the way OpenMetadata expects it: new files and
edits in their places, the generated UI files, the driver as an optional extra, the tests, the docs and the help
panel. Running it twice gives the same branch.

**Why this priority**: the pull request cannot exist without it, and its absence is the biggest schedule risk.
It is built by Henrique Dias; this story fixes what he must deliver.

**Independent Test**: from a clean clone, run the command against an OpenMetadata base, then check the
contract's list of expected contents and repeat the run.

**Acceptance Scenarios**:

1. **Given** this repository and an OpenMetadata base (a tag or a commit on main), **When** `make om-branch`
   runs, **Then** it produces a branch on that base whose diff is exactly the connector's files and edits.
2. **Given** a branch it produced, **When** its contents are compared with the contract, **Then** it holds the
   connector package, its unit and integration tests, the connection schema and test-connection definition,
   the server-side masking converter, the registration edits, the UI registration with the regenerated UI
   files, the help panel, the docs page, and the `iris` extra in the packaging files and lock file.
3. **Given** the same inputs, **When** the command runs a second time, **Then** the branch is identical
   (same tree).
4. **Given** the base moved since the last run, **When** an edit no longer applies, **Then** the command stops
   and names the file and the patch, and leaves no half-built branch.
5. **Given** the produced branch, **When** OpenMetadata's own formatting and generated-file checks run on it,
   **Then** they pass without edits.

---

### User Story 3 - The upstream pull request is ready to open and stays alive (Priority: P1)

The user opens a pull request against OpenMetadata's main repository that follows its connector development and
review guides, references issue #21743, adds the driver only as an optional extra, and carries the evidence
reviewers ask for. After opening, the pull request is kept active until merged or closed by maintainers.

**Why this priority**: this is the project's main outward goal.

**Independent Test**: the pre-open checklist (below) is complete, and a dry reading of the description by someone
who has not seen the project answers "what does this add, how was it tested, what are its limits".

**Acceptance Scenarios**:

1. **Given** the produced branch, **When** the pre-open checklist is walked, **Then** every item has evidence:
   a test for each change, the screen recording, the licence and header rules, the optional-extra statement,
   the link to issue #21743, and a link to a gap entry for every limitation the description names.
2. **Given** the date before opening, **When** the regular-expression gap is re-checked on OpenMetadata's
   current main, **Then** the result (still holds, or fixed) is written into the gap entry and the description.
3. **Given** the pull request is open, **When** CI is not yet enabled for it by maintainers, **Then** the
   description says so and links the project's own CI results; **when** maintainers enable CI, **then** it runs
   green or the failure is fixed in the branch's source (the overlay), not by hand in the pull request.
4. **Given** an open pull request, **When** 14 days pass without activity from either side, **Then** a nudge or
   an update is posted, so the 37-day stale limit is never approached.
5. **Given** a reviewer's change request, **When** it is accepted, **Then** the change is made in the overlay and
   the branch is rebuilt, so the repository and the pull request never diverge.

---

### User Story 4 - Every limitation has a gap entry (Priority: P1)

Every IRIS or driver limitation named anywhere a user reads (the README, the connector docs, the help panel, the
pull request description, the Open Exchange listing) has a gap-report entry with reproduction steps, and every
entry a user should know about is reachable from the docs.

**Why this priority**: it is the project's honesty rule (constitution, Principle V) and a stated acceptance
criterion.

**Independent Test**: the gap check fails when a limitation is named without an entry, when a link points to a
missing entry, or when an entry visible to users has no docs row.

**Acceptance Scenarios**:

1. **Given** the docs and the README, **When** the check runs, **Then** every limitation statement links to a
   gap entry that exists, and every entry not on the reviewed hidden list has a docs row.
2. **Given** GAP-006, **When** a reviewer decides, **Then** it is either on the hidden list with a written
   reason, or it gets a docs row.
3. **Given** a gap entry, **When** its reproduction is run on the tracks in the matrix, **Then** the recorded
   result matches; entries that cannot be rerun say why.
4. **Given** the upstream inventory, **When** a report to another project is listed, **Then** it is marked
   optional and no task depends on it.

---

### User Story 5 - The Open Exchange listing is ready to submit (Priority: P2)

The user can paste a complete listing: name, short and long description, install steps, licence, links, and
screenshots or the demo recording. Approval is an external step the project only waits on.

**Why this priority**: it is a stated deliverable, but it depends on an outside review the project does not
control.

**Independent Test**: the listing checklist has an item per required field, each pointing at the file or text
that supplies it.

**Acceptance Scenarios**:

1. **Given** the checklist, **When** the user starts the submission, **Then** every field has ready text or a
   link, written from technical facts only.
2. **Given** the listing text, **When** the public-text check runs on it, **Then** it passes the same rules as
   the repository (no secret, no private correspondence, no unverified statement).

---

### User Story 6 - Known follow-ups from the demo are decided (Priority: P3)

The two follow-ups left by spec 008 are each either done in this spec or recorded as out, with the reason.

**Why this priority**: they are small and neither blocks the release, but the first one is a security habit
reviewers may notice.

**Independent Test**: each follow-up has a decision line in the plan and, if accepted, a task and a check.

**Acceptance Scenarios**:

1. **Given** the demo's workflow files, **When** the token follow-up is accepted, **Then** no token is stored in
   a tracked file and the demo reads it from the environment.
2. **Given** the TLS helper follow-up, **When** it is accepted, **Then** the SAN shortcut is replaced by an
   explicit `hosts` parameter with a test; **when** it is not accepted, **then** the shortcut stays documented as
   demo-only.

---

### Edge Cases

- OpenMetadata's main has moved since the pinned release, and an edit no longer applies or a generated file
  differs: the branch build stops with the file named (User Story 2, scenario 4).
- A maintainer asks for a change that conflicts with the constitution (for example, a workaround for a gap):
  it is raised with the user, never accepted silently; limitations go to the gap report.
- OpenMetadata's CI is not enabled for first-time contributors: the pull request description carries the
  project's own CI results and says so.
- A limitation is found while preparing the description: it gets its gap entry first, then the text.
- The listing review asks for changes: the listing text and the repository README are updated together so they
  never disagree.
- The regular-expression gap is fixed on OpenMetadata's main: the entry and the docs are updated, and the
  connector's behavior for those tests is revisited in a new spec, not here.
- The demo recording is outdated by the time of the pull request: it is re-recorded or the description says
  which version it shows.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The default branch's README MUST state what the connector is, the supported OpenMetadata version,
  the three licence areas, the install steps (including the optional driver extra and that its terms are
  separate), the demo command, the limitations page, and how to report a problem. It MUST NOT carry any
  "work in progress" or "stub" status text.
- **FR-002**: A public-text check MUST fail on a secret or token, a personal path, unfinished-status text, and
  any statement that quotes or summarizes private correspondence or depends on an undecided support channel.
  It MUST cover the README, `docs/`, the demo, the pull request description and the listing text.
- **FR-003**: The licence layout MUST match the constitution's rule, and a check MUST fail when a file or
  directory lacks the licence its location requires.
- **FR-004**: `make om-branch` MUST accept an OpenMetadata base (tag or commit) and produce a branch on it, per
  the interface contract of this spec: inputs, outputs, contents, exit behavior. Its internals are not
  specified here.
- **FR-005**: The produced branch's diff against its base MUST contain exactly the connector's files and edits,
  including the regenerated UI files and excluding every build artifact and local-only file.
- **FR-006**: The branch build MUST be deterministic: the same inputs give the same tree.
- **FR-007**: When an edit no longer applies to the base, the build MUST stop, name the file and the patch, and
  leave no partial result.
- **FR-008**: The driver and dialect MUST appear only as the optional `iris` extra in the packaging files and the
  lock file of the produced branch, never as a core dependency, and the branch MUST NOT contain any driver
  code.
- **FR-009**: A pre-open checklist MUST exist, with an evidence link for each item: a test for each change,
  the screen recording of the UI, the licence headers, the optional-extra statement, the link to issue
  #21743, the gap link for each limitation named, and a green run of the project's own CI.
- **FR-010**: The pull request description MUST be written from the checklist and MUST name the connector's
  scope, how it was tested, its supported versions, and its known limitations with gap links, and MUST NOT
  reference private correspondence.
- **FR-011**: Before the upstream issue or pull request is opened, the regular-expression gap (GAP-019) MUST be
  re-checked on OpenMetadata's current main and its entry updated with the result and the date.
- **FR-012**: A maintenance routine MUST define who watches the pull request, how often, and what triggers an
  update, so that no 14-day stretch passes without activity until the pull request is merged or closed.
- **FR-013**: Every change a reviewer requests MUST be made in the overlay and the branch rebuilt, so the
  repository stays the single source.
- **FR-014**: A gap check MUST fail when a limitation is named in the README, the docs or the help panel without
  a gap-entry link, when a link names a missing entry, and when an entry not on the reviewed hidden list has no
  docs row. GAP-006 MUST be decided (hidden with a reason, or given a docs row).
- **FR-015**: Each gap entry MUST carry a reproduction that can be run, and the matrix results MUST be current
  for the tracks in use; an entry that cannot be rerun MUST say why.
- **FR-016**: The upstream inventory (reports to IRIS, the dialect, OpenMetadata, dbt-iris) MUST be marked
  optional, with no task depending on it, and no statement may depend on a support channel that is not decided.
- **FR-017**: An Open Exchange listing checklist MUST exist with an item for each required field (name,
  descriptions, install steps, licence, links, media), each pointing at its source text, and the listing text
  MUST pass the public-text check.
- **FR-018**: The connector's docs page MUST be offered to OpenMetadata's documentation location in the format
  it asks for, as part of the pull request or a companion one, with the same gap links.
- **FR-019**: The plan MUST decide, with a reason, each 008 follow-up (the demo token from the environment; the
  `hosts` parameter on the TLS helper) as in or out.
- **FR-020**: No commit, pull request or issue produced by this work MAY carry AI attribution.

### Key Entities

- **Public repository**: the project's default branch with its licences, README, docs, demo and gap report.
- **Upstream branch**: the OpenMetadata branch built from the overlay, with its base, contents and checks.
- **Branch contract**: the interface of `make om-branch`: inputs (base, overlay, patches), outputs (branch, report),
  contents list, exit behavior.
- **Pre-open checklist**: the list of evidence needed before the pull request is opened.
- **Gap entry**: one limitation with its reproduction, tracks, connector behavior, workaround and upstream status.
- **Listing checklist**: the fields of the Open Exchange listing and their source text.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A reader who has not seen the project answers all six README questions (what, version, licence,
  install, demo, limitations) from the README alone, in under 10 minutes.
- **SC-002**: The public-text check and the licence check pass on the default branch, with zero findings.
- **SC-003**: `make om-branch` run twice on the same inputs gives byte-identical trees, and its diff against the
  base lists only the connector's paths.
- **SC-004**: OpenMetadata's own formatting and generated-file checks pass on the produced branch with no edit.
- **SC-005**: The pre-open checklist has 100% of its items evidenced on the review checkpoint (11 December) and
  the pull request is opened by about 14 December.
- **SC-006**: 100% of limitations named in the README, the docs and the pull request description link to an
  existing gap entry, and the gap check passes.
- **SC-007**: While the pull request is open, no stretch of 14 days passes without activity from us.
- **SC-008**: The Open Exchange listing is submitted with a complete checklist; approval is recorded when it
  happens (external).
- **SC-009**: Delivery on 18 December: the repository is public and complete, the pull request is open and
  linked from the README's upstream section, and the listing is submitted.

## Assumptions

- The repository is already public on GitHub, or becomes public before the review checkpoint; making it public is
  the user's step.
- Issue #21743 is the connector's request issue in OpenMetadata's tracker, and the pull request references it.
- OpenMetadata's connector development and review guides and `REVIEW.md` at the time of opening are the rules;
  the plan records the version of each it was read against.
- OpenMetadata's user documentation lives in a repository or folder separate from the code; the plan confirms
  where and whether a companion pull request is needed.
- The produced branch is based on OpenMetadata's current main (or a recent release tag) at the time of opening;
  the development base stays the pinned 2.1.1. The branch contract records which base was used.
- The demo recording from spec 008 is the UI screen recording OpenMetadata's review asks for; if the UI changed
  since, it is re-recorded.
- OpenMetadata's CI may not run for a first-time contributor until maintainers approve it; the project's own CI
  matrix is the evidence meanwhile.
- Reports to other projects (IRIS, the dialect, OpenMetadata, dbt-iris) are optional and decided by the user;
  nothing in this spec assumes any channel to InterSystems.
- Henrique Dias builds `make om-branch` against this contract; its schedule is his to confirm and a risk
  recorded in the plan.
