---

description: "Task list for the Greptile P1 fixes"
---

# Tasks: Greptile P1 fixes

**Input**: Design documents from `/specs/011-greptile-p1-fixes/`

**Prerequisites**: plan.md, spec.md, research.md

**Tests**: REQUIRED (Constitution VI). Six new offline unit tests; three of them must fail before the fixes.

**Owners** (in parentheses): **(IMPL)** the implementer; **(USER)** the user only.

## Constraints that apply to every task

- Start only after spec 010's `make om-branch` run has finished and `.om/` and `.om-upstream/` are free (one writer at a time).
- Edit OpenMetadata files only in `.om/` and run `make om-export` before any commit; never edit `.om-upstream/`.
- No new citation of this repository's records, specs or gap ids in files the branch adds (the check of spec 010 must stay green);
  no workaround for an IRIS limitation; no AI attribution; no private correspondence. Write in English.
- Do not commit or push unless the user says so.

---

## Phase 1: Setup

- [ ] T001 (IMPL) Read `.specify/memory/constitution.md` (v1.2.2 on 2026-12-18; note any newer version); confirm with `gh pr view 52 --repo musketeers-br/openmetadata-intersystems-iris-connector --json state,mergedAt` whether #52 is merged (if so, rebase this branch onto `main`); confirm 010's run 4 is finished; read the two Greptile P1 comments again (`gh api repos/open-metadata/OpenMetadata/pulls/40929/comments`) and note in `research.md` that nothing changed.
- [ ] T002 (IMPL) Make `.om/` current for this branch (`make om-import`, or the shared `.om/` if nobody is editing it) and run the connector unit tests once as the baseline: record the count (236 expected) and `pytest --collect-only -q` names in `research.md` (R5).

**Checkpoint**: a clean tree, a recorded baseline, a free `.om/`.

---

## Phase 2: User Story 1 - Every worker sees the complete VECTOR cache (Priority: P1) 🎯 MVP

**Goal**: no early empty cache; one read; one hint.

**Independent Test**: spec scenarios US1-1 to US1-4; research R1.

- [ ] T003 [US1] (IMPL) In `.om/ingestion/tests/unit/topology/database/test_iris_vector.py` add the three tests of research R1 (`a second worker waits for the dictionary read and gets the rows`, `no cache is visible while the read is in progress`, `a failing read under two workers gives one attempt and one hint`), reusing `_source`, `_Connection`, `_grants`; use `threading.Event` with bounded waits and no sleeps; pre-seed `vars(source)["_vector_lock"]` with a small recording wrapper in test 1 (the production code takes it with `vars(self).setdefault`).
- [ ] T004 [US1] (IMPL) Run the three tests against the unchanged code: tests 1 and 2 MUST fail, test 3 MUST pass; record the output summary in `research.md` (R1). If test 1 does not fail, fix the test, not the code.
- [ ] T005 [US1] (IMPL) Fix `_vector_columns` in `.om/ingestion/src/metadata/ingestion/source/database/iris/metadata.py` per R1 option 2: lock obtained with `vars(self).setdefault("_vector_lock", threading.Lock())`; lock-free fast path on `"_vector_cache" in self.__dict__`; inside `with lock:` re-check, read into a local variable, publish with one assignment; on `SQLAlchemyError` record the one hint and publish the empty map; a non-database error propagates. Keep the docstring accurate and free of any citation of this repository (cite the existing record by `ADR:<date>-<slug>` only where it already does); import `threading`.
- [ ] T006 [US1] (IMPL) Run all of `test_iris_vector.py` and then the full connector unit tests: the three new pass, the existing ones are unchanged and green; record the new total (expected 239 before the sampler tests).

**Checkpoint**: US1 is independently testable.

---

## Phase 3: User Story 2 - A profile query is sampled through the query (Priority: P1)

**Goal**: no skip and no warning when a sample query is set; unchanged otherwise.

**Independent Test**: spec scenarios US2-1 to US2-4; research R2.

- [ ] T007 [US2] (IMPL) In `.om/ingestion/tests/unit/topology/database/test_iris_sampler.py` give the `_sampler` helper a `sample_query=None` argument passed to `DatabaseSamplerConfig`, and add the three tests of research R2 (`a profile query is sampled through the query even with a percentage below 100`, `without a profile query the percentage still skips the table` for an absent and an empty query, `a profile query with a row-count sample changes nothing`). In test 1 patch the base's user-query method so no IRIS or session is needed.
- [ ] T008 [US2] (IMPL) Run them against the unchanged code: test 1 MUST fail (construction raises `IrisSamplingSkippedError` and the warning is recorded), tests 2 and 3 MUST pass; record it in `research.md` (R2).
- [ ] T009 [US2] (IMPL) Fix `_check_percentage` in `.om/ingestion/src/metadata/ingestion/source/database/iris/sampler.py`: return at once when `self.sample_query` is truthy, with a one-line comment saying why in plain words (the base sampler reads the rows from the query and never applies a percentage); update the method's docstring accordingly. Leave `_check_readable` as it is (research R2).
- [ ] T010 [US2] (IMPL) Run `test_iris_sampler.py` and the full unit tests: the three new pass, the existing ones are green; record the final total (expected 242) in `research.md`.
- [ ] T011 [US2] (IMPL) Amend `.om/docs/decisions/2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures.md` per research R4: `Revisions` gains `v2 <the day it is written> (a custom profile query is exempt from the percentage skip)`, `Guard` names the new tests, and an `## Amendment` section states the rule; do not rewrite v1 or rename the file.
- [ ] T012 [P] [US2] (IMPL) Update `docs/connector/iris/index.md` (the Sampling paragraph) and `GAP-REPORT.md` (the connector-behavior line of the no-random-function entry) to say a table whose profile query supplies the rows is not skipped; keep their gap links.

**Checkpoint**: US2 is independently testable.

---

## Phase 4: User Story 3 - The pull request gets the fixes and an answer (Priority: P1)

**Goal**: export, check, run 5, reply, force-push.

**Independent Test**: spec scenarios US3-1 to US3-3.

- [ ] T013 [US3] (IMPL) Run `make om-export`, `make om-check`, `pytest fixtures` (the citation check of spec 010 and the public-text check included) and `make docs-check`. Confirm `git status` shows exactly: the two source files, the two test files and the amended record under `overlay/`, the two docs edits, and nothing else; fix any citation the check finds in the new comments.
- [ ] T014 [US3] (USER) Commit the work as you wish (the implementer prepares a plain message without AI attribution), because `make om-branch` refuses uncommitted changes in `overlay/` and `patches/`.
- [ ] T015 [US3] (IMPL) Run `make om-branch` on the committed state: expect exit 0 with every check passing; save the report as `docs/release/om-branch/report-5.md` with a line comparing it to run 4 (new commit and tree id; the diff is exactly this spec's files); add one evidence line to `docs/release/pre-open-checklist.md`. If `main` moved and an edit conflicts (exit 2), use a reviewed copy in `patches-upstream/` as spec 009 allows.
- [ ] T016 [US3] (IMPL) Write `docs/release/review-reply-2.md` per research R4: the two P1 findings, per finding the cause, the fix and the tests (names; three fail before the fix), and run 5's result; whether to mention the P2 findings follows the user's decision (research R5); run `pytest fixtures`.
- [ ] T017 [US3] (USER) Force-push the rebuilt commit to `feature/iris-connector` on the fork and post the reply of T016 on the pull request; decide the push order with spec 010's push (research R5: recommendation, two pushes).
- [ ] T018 [P] [US3] (IMPL) Optional: with the existing IRIS image (`make iris-up`, removed afterwards with `make iris-down`), profile one table that has a profile query and a percentage below 100 through the integration harness and record the result in `research.md`; skip without a container.

**Checkpoint**: the pull request shows the new commit and the reply.

---

## Dependencies and execution order

- T001 and T002 first. Phase 2 and Phase 3 are independent of each other after T002 (different files) and can run in parallel; within each phase the order is test, red run, fix, green run.
- T011 after T009 (the record states what the code now does); T012 can run any time after T009.
- T013 after T006, T010, T011 and T012. T014 (user) after T013. T015 after T014. T016 can be drafted after T013 and finalized with T015's ids. T017 after T015 and T016. T018 any time after T009 with a container.

## Parallel opportunities

- T003–T006 (cache) alongside T007–T010 (sampler); T012 alongside T011.

## Implementation strategy

- **MVP**: either P1 alone is a complete fix; do the cache first (the bug that changes the catalog silently), the sampler second.
- Rebuild once: one `make om-branch` run (run 5) covers both. No image is built or pulled; no Maven run.

## Done when

- [ ] The three cache tests and the three sampler tests exist; tests 1–2 (cache) and test 1 (sampler) failed before the fixes and pass after; the existing 236 unchanged and green (242 in total) (T003–T010).
- [ ] The record is amended (v2) and the docs say a profile query is exempt (T011, T012).
- [ ] `pytest fixtures`, `make docs-check` and `make om-check` green; the citation check of spec 010 green (T013).
- [ ] `make om-branch` exits 0; `report-5.md` saved; the diff against run 4 is exactly this spec's files (T015).
- [ ] The reply text is written; the user has force-pushed and posted it (T016, T017).

## Owner table

| Owner | Tasks | Count |
|---|---|---|
| (IMPL) | T001–T013, T015, T016, T018 (T018 optional) | 16 |
| (USER) | T014, T017 | 2 |
| **Total** | | **18** |

By story: setup 2, US1 4, US2 6, US3 6.
