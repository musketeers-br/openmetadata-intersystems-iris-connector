---

description: "Task list for review round 4"
---

# Tasks: Review round 4

**Input**: `/specs/013-review-round-4/` (spec.md, plan.md, research.md)

**Tests**: REQUIRED. 16 new offline test cases; each fails before its change (except the guard noted). Existing 254 stay green: 270 in total.

**Owners**: **(IMPL)** the implementer; **(USER)** the user only.

## Constraints that apply to every task

- Start only after spec 012's `make om-branch` run is closed and `.om/` and `.om-upstream/` are free (one writer at a time).
- Edit OpenMetadata files only in `.om/` and run `make om-export` before any commit; never edit `.om-upstream/`.
- Shared-file patches stay minimal; no workaround for an IRIS limitation; no new citation of this repository's records, specs or gap
  ids by path in files the branch adds; no AI attribution; no private correspondence; English. **No reply file in the project.**
- Do not commit or push unless the user says so.

## Phase 1: Setup

- [ ] T001 (IMPL) Read `.specify/memory/constitution.md` (v1.2.2 on 2026-12-19; note a newer one); read the pull request's comments, reviews and head again (`gh api repos/open-metadata/OpenMetadata/pulls/40929/comments`); note in `research.md` anything new since 2026-12-19T17:23.
- [ ] T002 (IMPL) Make `.om/` current for this branch (`make om-import`), run the connector unit tests and record the baseline (254 expected).

## Phase 2: User Story 1 - A skipped table is a warning, not a failure (P1, ships alone) 🎯 MVP

- [ ] T003 [US1] (IMPL) Add `test_iris_profiler_skip.py` with the three tests of R1 (percentage skip; IRIS-ACCESS skip; a `ValueError` still a failure), running the real `ProfilerProcessor` on a fake source.
- [ ] T004 [US1] (IMPL) Run them on the unchanged code: tests 1–2 MUST fail with one `Unhandled` failure, test 3 MUST pass; record it in `research.md`; also check that the service spec offers no profiler-step hook (R1 option 3) before patching.
- [ ] T005 [US1] (IMPL) In `.om/`, add `ProfilerSource.is_skippable_sampling_error(exc)` (resolve the sampler class as `create_profiler_interface` does, delegate to the base hook) and, in `ProfilerProcessor._run`, wrap `get_profiler_runner` in a `try`: skippable → `self.status.warning(entity fqn, message)` and `return Either()`; anything else re-raised. Keep both diffs minimal and commented in plain words.
- [ ] T006 [US1] (IMPL) Read the data-quality runner's sampler creation and its error handling (`base_test_suite_source.py`, `iris/test_suite_interface.py`); record in `research.md` whether a skip there is also a failure; fix it here only if it is the same few lines and add a test, otherwise note it as a candidate for a later spec.
- [ ] T007 [US1] (IMPL) Update: warning record revision v4 (and Guard), the percentage row of `docs/connector/iris/index.md` and GAP-014's connector-behavior line (a warning and no failure), the integration test `test_run_meets_the_success_threshold` (a skip is no longer a failure; adjust its counting and docstring).
- [ ] T008 [US1] (IMPL) Run all connector unit tests: the three new pass; record the total (257).

**Checkpoint**: the round can ship from here alone.

## Phase 3: User Story 2 - The median exists for one row (P2)

- [ ] T009 [US2] (IMPL) In `test_iris_median.py` add the shape test and the executed cases of R2 (n = 1..4 × 0.25, 0.5, 0.75 on in-memory SQLite, expected values from R2).
- [ ] T010 [US2] (IMPL) Run them on the unchanged code: the n = 1 first-quartile case and the shape test MUST fail; the rest pass.
- [ ] T011 [US2] (IMPL) In `iris/compiles.py` clamp the target row with the CASE of R2 (lower end only, with a comment why the upper end needs none); update the function's docstring.
- [ ] T012 [US2] (IMPL) Grep the tests, docs and fixtures that quote the expression (`rg -n "ROUND\(|row_num" overlay docs GAP-REPORT.md`) and update them; run the unit tests (270).

## Phase 4: User Story 3 - The cap has its record (P3)

- [ ] T013 [US3] (IMPL) Write the record of R3 in `.om/docs/decisions/` (date: the day written; the one-sentence Decision; why 1000; Guard = the cap tests); cite it as `ADR:<date>-<slug>` in the comment above `REPORT_CAP` in `iris/metadata.py`.

## Phase 5: Rebuild and delivery

- [ ] T014 (IMPL) Run `make om-export` (two new patches appear), `make om-check`, `pytest fixtures`, `make docs-check`; confirm `git status` shows only this spec's files; total 270.
- [ ] T015 (USER) Commit the work as you wish (the implementer prepares a plain message without AI attribution), because `make om-branch` refuses uncommitted changes in `overlay/` and `patches/`.
- [ ] T016 (IMPL) Run `make om-branch` (run 7): exit 0, every check passing; save `docs/release/om-branch/report-7.md` with a comparison to run 6 (the diff: this spec's files and the two shared profiler files); add one evidence line to `docs/release/pre-open-checklist.md`; if a shared-file patch conflicts, use a reviewed copy in `patches-upstream/` as spec 009 allows.
- [ ] T017 (USER) Force-push with `--force-with-lease=feature/iris-connector:454a77fc92054dfc8f94e83808e741915b597163` and post the reply paragraphs (given in chat by the planner; not stored in the repository).
- [ ] T018 [P] (IMPL) Optional: with the IRIS image (`make iris-up`, removed afterwards) profile a table with a percentage of 50 through the integration harness and run the median cases of T009 on IRIS; record in `research.md`; skip without a container.

## Dependencies and execution order

T001, T002 first. Phases 2, 3 and 4 touch different files and may run in parallel after T002 (T013 shares `metadata.py` with nothing else here).
T014 after every kept IMPL task; T015 after T014; T016 after T015; T017 after T016. Stopping early: after any phase, T014–T017 apply
to what is done.

## Done when

- [ ] 16 new cases exist, red before their change (except the noted guard) and green after; 254 existing unchanged; 270 total.
- [ ] A skipped table gives one warning and no failure in the profiler step; the record is v4; docs and the integration expectation say so.
- [ ] One non-null row gives a median and quartiles; the cap record exists and is cited.
- [ ] `make om-branch` exits 0 (run 7); the user has force-pushed and posted the replies.

## Owner table

| Owner | Tasks | Count |
|---|---|---|
| (IMPL) | T001–T014, T016, T018 (T018 optional) | 16 |
| (USER) | T015, T017 | 2 |
| **Total** | | **18** |

By story: setup 2, US1 6, US2 4, US3 1, delivery 5.
