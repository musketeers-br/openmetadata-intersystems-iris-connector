# Feature Specification: Greptile P1 fixes

**Feature Branch**: `011-greptile-p1-fixes`

**Created**: 2026-12-18

**Status**: Draft

**Input**: A second automated review of the upstream pull request (open-metadata/OpenMetadata#40929) raised two P1 findings against the IRIS connector: (1) the VECTOR column cache is published empty before the dictionary read finishes, so a concurrent worker can leave VECTOR columns typed as VARCHAR; (2) the sampler skips a table for a percentage below 100 even when a custom profile query supplies the rows.

**Depends on**: spec [010](../010-upstream-review-fixes/spec.md) (pull request #52 in this repository, not merged yet). 010 rewrote the comments and docstrings of the same files (`iris/metadata.py`, `iris/sampler.py`) and added the decision records this spec amends, so this branch is cut from the 010 branch, not from `main`. Implementation starts after 010's `make om-branch` run has finished: `.om/` and `.om-upstream/` have one writer at a time.

**Time box**: hours. Two small code fixes, six tests, one record amendment, one rebuild.

## Not in this spec (candidates for a later one)

Nothing is lost: these four Greptile P2 findings are deliberately left out.

| # | Finding | Where | Note |
|---|---|---|---|
| a | The caches `_vector_cache`, `_access_gaps_reported` and `_vector_params_reported` grow with the catalog; OpenMetadata's `AGENTS.md` asks for a cap on every cache | `iris/metadata.py` | Recommendation in [research R3](research.md#r3-the-cache-bound-p2-a-stays-separate): keep separate |
| b | The IRIS median SQL sits in the shared profiler file instead of `iris/compiles.py` | `profiler/orm/functions/median.py` (a patch) | Moving it would remove a patch of a shared file |
| c | The service icon is imported straight from `assets/` instead of the design-system layer | `ServiceIconUtils.ts` (a patch) | UI change; needs a UI build and a check of the layer's rules |
| d | A docstring `Create class instance` in the lineage source only repeats the name | `iris/lineage.py` | One line |

**Out of scope as well**: any other change of behavior; opening or merging the pull request.

## Clarifications

### Session 2026-12-18

Decided when the work was dispatched; inputs, not open questions:

- Q: Base branch? → A: The 010 branch, because the same files were rewritten there. This spec says it depends on #52.
- Q: Scope? → A: Only the two P1 findings. The P2 ones are listed above.
- Q: How are the fixes proven? → A: Offline unit tests in the overlay that fail before the fix and pass after it; the existing
  236 stay green (the plan counts the new ones).
- Q: How does the work reach the pull request? → A: Through the overlay and `make om-branch` only (run 5), a reply text for
  these two findings, and the user's force-push.
- Q: The percentage rule's record? → A: Spec 010 wrote it
  (`ADR:2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures`); this spec amends it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every worker sees the complete VECTOR cache (Priority: P1)

An administrator ingests an IRIS Namespace with `threads` above 1. Tables in several schemas are read by different
workers at the same time. Whichever worker reads a table with a VECTOR column gets the VECTOR type, never VARCHAR,
whatever the order of the workers, and the dictionary is read once for the run.

**Why this priority**: it is a wrong catalog, silently, and only under concurrency, which makes it the kind of bug a
user cannot find.

**Independent Test**: a deterministic two-worker test that holds the first worker inside the dictionary read and
starts the second; it fails before the fix and passes after it.

**Acceptance Scenarios**:

1. **Given** worker A is inside the dictionary read, **When** worker B asks for the VECTOR columns, **Then** B gets the
   complete result (waits for A's read), and the dictionary is read once.
2. **Given** a read in progress, **When** its state is observed from outside, **Then** no cache is visible until the
   read has finished (an empty cache is never published early).
3. **Given** a login that cannot read the dictionary, **When** two workers ask, **Then** there is one read attempt, one
   `IRIS-VECTOR-GRANT` hint, and both get an empty result.
4. **Given** one worker only, **When** it asks several times, **Then** behavior is as before: one read, the same result
   (the existing tests).

---

### User Story 2 - A custom profile query is sampled through the query (Priority: P1)

A data steward sets a custom profile query on an IRIS table, and the table, schema, database or pipeline also carries a
percentage sample below 100. The profiler samples the table through the query, as it does on every other connector,
with no skip and no `IRIS-PROFILER-UNSUPPORTED` warning. Without a profile query, a percentage below 100 still skips
the table with one warning per run.

**Why this priority**: today the table is dropped from the profile for a setting the query makes irrelevant.

**Independent Test**: unit tests that build the sampler with and without a sample query under a percentage below 100.

**Acceptance Scenarios**:

1. **Given** a sample query and a percentage of 50, **When** the sampler is built, **Then** it is built (no skip), no
   `IRIS-PROFILER-UNSUPPORTED` warning is recorded, and the dataset is the one made from the query.
2. **Given** no sample query (absent or empty) and a percentage of 50, **When** the sampler is built, **Then** the
   table is skipped with one warning per run, as before.
3. **Given** a sample query and a row-count sample, **When** the sampler is built, **Then** nothing changes (no skip, no
   warning).
4. **Given** the decision record on warnings and skips, **When** it is read, **Then** it says a custom profile query is
   exempt from the percentage skip, in an amendment dated the day it lands.

---

### User Story 3 - The pull request gets the fixes and an answer (Priority: P1)

The two fixes reach the upstream branch through the overlay, `make om-branch` exits 0 on the committed state, and the
reviewers get a short reply saying what changed per finding.

**Why this priority**: the review is answered only when the pull request shows the change.

**Independent Test**: the run's report says every check passed and lists only this spec's files against the previous
run; the reply covers both findings.

**Acceptance Scenarios**:

1. **Given** the committed state, **When** `make om-branch` runs (run 5), **Then** it exits 0 and the diff against run 4
   is exactly: `iris/metadata.py`, `iris/sampler.py`, the two test files, and the amended record.
2. **Given** the report, **When** the reply text is written, **Then** it names, per finding, the cause, the fix, and the
   tests that prove it, and says the P2 findings are tracked for a later change only if the user agrees to say so.
3. **Given** the user's force-push, **When** the pull request is read, **Then** it shows the new commit and the reply.

---

### Edge Cases

- A worker arrives after the cache was published: it takes the fast path with no waiting (no lock contention once complete).
- The dictionary read raises a non-database error: it propagates as today (a bug is not swallowed), and the lock is released
  so a later worker is not blocked forever.
- A sample query that is only whitespace: the base sampler treats an empty string as no query; this spec follows the base
  (an empty string is no query), a whitespace-only string is a query (the base's truthiness rule).
- The `_check_readable` guard still runs when a query is set: it reads the cataloged columns of the table with no rows; this
  spec leaves it as it is (research R2 notes why).
- Randomized sampling with a sample query is already exempt from its warning in the sampler's constructor: the percentage
  rule now follows the same precedent.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `IrisSource` MUST NOT make an empty or partial VECTOR cache visible to any other worker: the cache is
  published only when the dictionary read has finished (or has failed and an empty result is the answer).
- **FR-002**: Concurrent callers MUST share one dictionary read per run: a worker that arrives during the read waits for
  it and gets its result; a worker that arrives later takes the published result without waiting.
- **FR-003**: A failed dictionary read MUST still give one `IRIS-VECTOR-GRANT` hint per run and an empty result for every
  caller, and MUST NOT leave a lock held.
- **FR-004**: The single-worker behavior MUST NOT change: one read per run, the same enrichment, the same hint text.
- **FR-005**: `IrisSampler` MUST NOT skip a table, and MUST NOT record `IRIS-PROFILER-UNSUPPORTED`, for a percentage below
  100 when a sample query is set; the dataset is the base sampler's, made from the query.
- **FR-006**: Without a sample query (absent or empty), a percentage below 100 MUST still skip the table with one warning
  per run, exactly as before.
- **FR-007**: The record `ADR:2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures` MUST be
  amended (revision v2, an `## Amendment` section; the record is never rewritten or renamed) to say a custom profile
  query is exempt from the percentage skip, and its `Guard` MUST name the new tests.
- **FR-008**: Each fix MUST have tests that fail before the change and pass after it where the old behavior is wrong, and
  tests that pass both before and after where they guard unchanged behavior; the existing tests stay green and the number
  of new ones is recorded.
- **FR-009**: The connector docs page and the gap entry that describe the percentage rule MUST say that a profile query is
  exempt, so the docs match the code.
- **FR-010**: Every change to an OpenMetadata file MUST be made in `.om/` and exported with `make om-export`; nothing is
  edited by hand in the work directory of `make om-branch`.
- **FR-011**: `make om-branch` MUST exit 0 on the committed state; the report is saved as the next run report; a reply
  text for the two findings MUST exist.
- **FR-012**: No change MAY add a workaround for an IRIS limitation, vendor the driver, cite this repository's records,
  specs or gap ids inside files the branch adds (the check of spec 010 stays green), or carry AI attribution.

### Key Entities

- **VECTOR cache**: the run's `{(schema, table, column): parameters}` map read from the class dictionary.
- **Dictionary read**: the one query that fills it, or fails with one hint.
- **Sample query**: the custom profile query of a table, which gives the rows to profile and takes priority over any sample.
- **Percentage skip**: the sampler's refusal of a table for a percentage below 100, now exempt when a sample query is set.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The two-worker test passes after the fix and fails before it; the number of dictionary reads in it is exactly 1.
- **SC-002**: With a sample query and a percentage below 100: 0 skips and 0 `IRIS-PROFILER-UNSUPPORTED` warnings; without a
  query: still 1 warning per run.
- **SC-003**: Unit tests: the existing 236 pass unchanged, plus 6 new ones (3 per finding): 3 of them fail before the fix by design, the other 3 guard
  behavior that must not change; the total is recorded.
- **SC-004**: `pytest fixtures`, `make docs-check` and `make om-check` pass; the citation check of spec 010 is green.
- **SC-005**: `make om-branch` exits 0 with every check passing; the diff against run 4 lists only this spec's files.
- **SC-006**: Both P1 findings answered in one reply and one force-push.

## Assumptions

- Spec 010's branch is the base; if #52 is merged first, this branch is rebased onto `main` with no conflict beyond the
  commit ancestry (the files are the same).
- Metadata ingestion with `threads` above 1 calls `get_columns` for different tables from different workers of one
  source object: that is the condition the reviewer describes, and the unit test reproduces it with two threads.
- The base sampler (`SQASampler`) gives a sample query priority in `get_dataset` and in `applies_sampling`, so a
  percentage never applies when a query is set; this is read from OpenMetadata's code in research R2.
- The six new tests run offline (no IRIS), like the existing sampler and vector tests.
- The reviewers' reply is posted by the user; whether it mentions the P2 findings is the user's call.
