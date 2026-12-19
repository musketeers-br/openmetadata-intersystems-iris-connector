---

description: "Task list for review round 3"
---

# Tasks: Review round 3

**Input**: `/specs/012-review-round-3/` (spec.md, plan.md, research.md)

**Tests**: REQUIRED. 11 new offline unit tests; each fails before its change. Existing 243 stay green: 254 in total.

**Owners**: **(IMPL)** the implementer; **(USER)** the user only.

## Constraints that apply to every task

- Start only after spec 011's `make om-branch` run is closed and `.om/` and `.om-upstream/` are free (one writer at a time).
- Edit OpenMetadata files only in `.om/` and run `make om-export` before any commit; never edit `.om-upstream/`.
- No new citation of this repository's records, specs or gap ids by path in files the branch adds; no workaround for an IRIS
  limitation; no AI attribution; no private correspondence; English. **No reply file in the project.**
- Do not commit or push unless the user says so.

---

## Phase 1: Setup

- [ ] T001 (IMPL) Read `.specify/memory/constitution.md` (v1.2.2 on 2026-12-19; note a newer one); read the pull request's current comments again (`gh api repos/open-metadata/OpenMetadata/pulls/40929/comments`, issue comments, reviews) and the head id; note in `research.md` anything new since 2026-12-18T16:46.
- [ ] T002 (IMPL) Make `.om/` current for this branch (`make om-import`), run the connector unit tests once and record the baseline (243 expected) and the names in `research.md`.

---

## Phase 2: User Story 1 - The default lineage run does not fail (P1, ships alone) 🎯 MVP

- [ ] T003 [US1] (IMPL) In `test_iris.py` (class `Test002Lineage`) add the three tests of R2 (default configuration; `processQueryLineage` off; `queryLogFilePath` set).
- [ ] T004 [US1] (IMPL) Run them on the unchanged code: test 1 MUST fail with `AttributeError`, 2 and 3 MUST pass; record it in `research.md`.
- [ ] T005 [US1] (IMPL) In `.om/.../iris/lineage.py` override `yield_table_query`: one `IRIS-LINEAGE-UNSUPPORTED` status warning per run naming `processQueryLineage`, yield nothing; keep the base's file-path behavior; reword the `create` docstring here too (T019 covers the rest).
- [ ] T006 [US1] (IMPL) Add the next free gap entry after GAP-025 in `GAP-REPORT.md`, a "Query-log lineage" row in `docs/connector/iris/index.md` linked to it, and a revision (v3) of the warning record that lists the new code and adds `Test002Lineage` to its Guard; add the new test names; keep `test_metadata_core.py`'s flag (it is the integration cell's choice).
- [ ] T007 [US1] (IMPL) Run all connector unit tests: the three new pass; record the total (246).

**Checkpoint**: the round can ship from here alone.

---

## Phase 3: User Story 2 - A failed listing is a warning (P1)

- [ ] T008 [US2] (IMPL) Re-run the grep `rg -n "report_access_gap" overlay/` and check each site for a lazy return; write the table of R1 into `research.md` with the result.
- [ ] T009 [US2] (IMPL) In `test_iris_access.py` add the two tests of R1 (generator raising on iteration, tables and views).
- [ ] T010 [US2] (IMPL) Run them on the unchanged code (both MUST fail), then change both listings to `return list(super()...)` inside the block; run the unit tests (248).

---

## Phase 4: User Story 3 - TLS temporary files do not outlive the run (P2)

- [ ] T011 [US3] (IMPL) Re-verify the claim of R3 (no `atexit` or finalizer in `ssl_manager.py`/`secure_tempfile.py`; the base `get_connection` drops the owner) and paste the grep result into `research.md`.
- [ ] T012 [US3] (IMPL) In `test_iris_tls.py` add the two tests of R3; run them on the unchanged code (test 1 MUST fail).
- [ ] T013 [US3] (IMPL) In `connection.py::_get_client` add `weakref.finalize(engine, ssl_manager.cleanup_temp_files)` beside `_on_close`; confirm `cleanup_temp_files` is idempotent; update the method's comment; run the unit tests (250).

---

## Phase 5: User Story 4 - The two rules have their records (P2)

- [ ] T014 [P] [US4] (IMPL) Write the VECTOR record (R4a) in `.om/docs/decisions/` with today's date, the one-sentence Decision, the size-class consequence (R5), Guard = the three tests of `test_iris_vector.py`; cite it as `ADR:<date>-<slug>` in `_vector_columns` (replace nothing else).
- [ ] T015 [P] [US4] (IMPL) Write the profile-query record (R4b); cite it from `_check_percentage`'s docstring; add one pointing line to the v2 amendment of the warning record.

---

## Phase 6: User Story 5 - The older P2 findings (P3)

- [ ] T016 [US5] (IMPL) (a) Add the cap helper and its three tests (R5), use it for `_access_gaps_reported` and `_vector_params_reported`; check `UnknownTypes` for a cap and note the result; run the unit tests (253).
- [ ] T017 [US5] (IMPL) (b) Move the median hook into `iris/compiles.py` (R6), add the one test, delete the patch (and its reviewed copy if any); confirm `test_iris_median.py` is unchanged and green (254); `make om-export` must show the patch removed.
- [ ] T018 [US5] (IMPL) (c) Re-check the icon file against R7 (grep the neighbors' imports); no code change unless the check finds one; note the evidence for the reply.
- [ ] T019 [P] [US5] (IMPL) (d) Grep the overlay classes for docstrings that only repeat a name and reword them; fix the two nits of R8 (reason text on the bare suppression, narrow `pytest.raises` in `test_tls_fixture.py`).

---

## Phase 7: Rebuild and delivery

- [ ] T020 (IMPL) Run `make om-export`, `make om-check`, `pytest fixtures`, `make docs-check` (and `make docs-types` only if the type table changed); confirm `git status` shows only this spec's files; the total is 254.
- [ ] T021 (USER) Commit the work as you wish (the implementer prepares a plain message without AI attribution), because `make om-branch` refuses uncommitted changes in `overlay/` and `patches/`.
- [ ] T022 (IMPL) Run `make om-branch` on the committed state (run 6): exit 0, every check passing; save `docs/release/om-branch/report-6.md` with a comparison to run 5 (the diff is this spec's files, with `median.py` no longer touched); add one evidence line to `docs/release/pre-open-checklist.md`.
- [ ] T023 (USER) Force-push with `--force-with-lease` against `3ea18749…` and post the reply paragraphs (given in chat by the planner; not stored in the repository).
- [ ] T024 [P] (IMPL) Optional: with the IRIS image (`make iris-up`, removed afterwards) run a lineage ingestion with the default configuration against a fixture view and record the run in `research.md`; skip without a container.

## Dependencies and execution order

- T001, T002 first. Phases 2–6 touch different parts of `metadata.py`/`lineage.py`/`connection.py` and may run in parallel after
  T002 except T016 after T010 (same file); T014 after T016 (the record states the size class) and after spec-011's tests exist.
- T020 after every IMPL task of phases 2–6 that is kept; T021 after T020; T022 after T021; T023 after T022.
- Stopping early: after any phase, T020–T023 still apply to what is done.

## Done when

- [ ] 11 new tests exist, each red before its change and green after; 243 existing unchanged; 254 total.
- [ ] A default lineage run records one `IRIS-LINEAGE-UNSUPPORTED` warning and no exception; the gap and docs row exist.
- [ ] Two new records and one revision exist and are cited by id from the code.
- [ ] The median patch is gone; `make om-branch` exits 0 (run 6), report saved.
- [ ] The user has force-pushed and posted the replies.

## Owner table

| Owner | Tasks | Count |
|---|---|---|
| (IMPL) | T001–T020, T022, T024 (T024 optional) | 22 |
| (USER) | T021, T023 | 2 |
| **Total** | | **24** |

By story: setup 2, US1 5, US2 3, US3 3, US4 2, US5 4, delivery 5.
