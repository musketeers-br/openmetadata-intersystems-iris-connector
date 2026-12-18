---

description: "Task list for the upstream review fixes"
---

# Tasks: Upstream review fixes

**Input**: Design documents from `/specs/010-upstream-review-fixes/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md

**Tests**: REQUIRED (Constitution VI). The guards are: the connector's unit tests, `NestedSecretConverterCoverageTest` with
its negative control, the new offline check, `make docs-check`, `pytest fixtures`, and `make om-branch`.

**Owners** (in parentheses): **(IMPL)** the implementer; **(USER)** the user only. Henrique's contract is edited by the
implementer in T016 and is not otherwise involved.

## Constraints that apply to every task

- Edit OpenMetadata files only in `.om/` and run `make om-export` before any commit; never edit `.om-upstream/`.
- No behavior change; no vendored driver; no workaround for an IRIS limitation; no AI attribution; no private
  correspondence anywhere. Write every record and comment in English.
- Do not commit or push unless the user says so. The implementer owns `.om/` while this spec runs (one worktree at a time).
- Date of the records: one shared date, the day they are written (2026-12-17 as planned).

---

## Phase 1: Setup

- [ ] T001 (IMPL) Read `.specify/memory/constitution.md` (v1.2.2 on 2026-12-17; note any newer version) and confirm the gates of `plan.md`; read the pull request's current state with `gh pr view 40929 --repo open-metadata/OpenMetadata --json state,reviewDecision,headRefOid` and the three findings again, and note in `research.md` (R6) that nothing changed since `38451bf`.
- [ ] T002 (IMPL) Make `.om/` current for the worktree (`make om-import`, or the shared `.om/` if no other session is editing it), confirm `git -C .om status --porcelain` shows only what `overlay/` and `patches/` say, and run the connector unit tests once as the baseline: record the count (expected 236) and the names (`pytest --collect-only -q`) in `research.md` (R4).

**Checkpoint**: a clean tree and a recorded baseline.

---

## Phase 2: User Story 1 - The records (Priority: P1) 🎯 MVP

**Goal**: six records in the branch and the `setup.py` citation.

**Independent Test**: spec scenarios US1-1 to US1-4.

- [ ] T003 [US1] (IMPL) Verify the facts of record 1: read which extras install `intersystems-irispython` and `sqlalchemy-intersystems-iris` in the branch's lock file (the driver check of `make om-branch`, run 3 report, or `ingestion/uv.lock`); write the list into `research.md` (R2).
- [ ] T004 [P] [US1] (IMPL) In `.om/docs/decisions/` write record 1 `2026-12-17-the-iris-driver-is-an-optional-extra-also-in-the-aggregate-extras.md` (data-model row 1), in OpenMetadata's format and under about 40 lines.
- [ ] T005 [P] [US1] (IMPL) In `.om/docs/decisions/` write record 2 `2026-12-17-the-iris-default-schema-filter-yields-to-the-pipelines-schema-filter.md` (row 2): read `apply_default_schema_filter` and the connection schema's default before writing; name the test that guards it.
- [ ] T006 [P] [US1] (IMPL) Write record 3 `2026-12-17-one-iris-service-is-one-namespace-and-the-namespace-is-the-database.md` (row 3); name the unit test of the database name and the URL.
- [ ] T007 [P] [US1] (IMPL) Write record 4 `2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures.md` (row 4): list the five prefixes as the code uses them (grep `IRIS-` in the connector) and the sampling rule; read `sampler.py` for what is skipped and what degrades.
- [ ] T008 [P] [US1] (IMPL) Write record 5 `2026-12-17-the-iris-dialect-state-is-preset-from-plain-sql-reads.md` (row 5): the two attributes, the two reasons, the conditions (one function, no SQL rewriting, no patching, removed when fixed), and the public gap report only as a URL.
- [ ] T009 [P] [US1] (IMPL) Write record 6 `2026-12-17-iris-column-types-come-from-one-table-and-vector-is-optional-enrichment.md` (row 6): the single table, the raw `DATA_TYPE`, VECTOR as an array of its element type, the fallback to VARCHAR with one warning.
- [ ] T010 [US1] (IMPL) In `.om/ingestion/setup.py` add the comment `# ADR:2026-12-17-the-iris-driver-is-an-optional-extra-also-in-the-aggregate-extras` next to the `iris` plugin entry; check the line length and Ruff format.

**Checkpoint**: records exist in `.om/`; nothing exported yet.

---

## Phase 3: User Story 2 - No foreign citations (Priority: P1)

**Goal**: code-only rewrite, a check that keeps it, and the proof.

**Independent Test**: spec scenarios US2-1 to US2-5.

- [ ] T011 [US2] (IMPL) Rewrite the citations in the connector sources `.om/ingestion/src/metadata/ingestion/source/database/iris/{compiles,connection,metadata,queries,sampler,service_spec,test_suite_interface,types}.py` per research R3: rule 1 for the six records (cite `ADR:<date>-<slug>`), rule 2 in words, rule 3 delete the reference and keep the sentence. Include the type-table note at `types.py:61`.
- [ ] T012 [US2] (IMPL) Rewrite the citations in the tests and data: `.om/ingestion/tests/unit/topology/database/test_iris*.py` (11 files) and `.om/ingestion/tests/integration/iris/**` (13 files with references, including `data/seed.py`, `data/expected.py`, `profiler_harness.py`, `conftest.py`, `tls.py`). Handle the ten cited strings of the data-model table: reword the assertion message in `test_iris.py`, the description in `test_iris_access_guard.py` and the seven seed notes. Rewrite the comment "Query-log lineage is spec 010" in `test_metadata_core.py` without any number.
- [ ] T013 [US2] (IMPL) Run `make docs-types` then `make docs-check`; keep `docs/connector/iris/index.md` in step with the reworded type-table note.
- [ ] T014 [US2] (IMPL) Write `fixtures/iris/test_upstream_citations.py` per research R4 (forbidden tokens, resolvable `ADR:` citations in `overlay/` files and the added lines of `patches/*.patch`, record format and guards, the gap report only as a URL inside records). It reads `overlay/` after `make om-export`, so it is first run in T017. Failure messages name file, line and token.
- [ ] T015 [US2] (IMPL) Prove the rewrite is code-only: with a throwaway script (scratch area, not committed) compare each Python file's syntax tree at the previous commit and in `.om/` after dropping docstrings and replacing strings that match a forbidden token by a placeholder; expect zero differences; run the unit tests again and compare with the T002 baseline (same count, same names, all passing). Record both results in `research.md` (R4).

**Checkpoint**: the connector's files are rewritten and proven; the check is written.

---

## Phase 4: User Story 3 - One converter pattern (Priority: P1)

**Goal**: nested entry, no dedicated class, masking proven.

**Independent Test**: spec scenarios US3-1 to US3-4.

- [ ] T016 [US3] (IMPL) In `.om/openmetadata-service/src/main/java/org/openmetadata/service/secrets/converter/ClassConverterFactory.java` add the nested entry for `IrisConnection` (`authType` → `basicAuth`, `sslConfig` → `ValidateSSLClientConfig`) to `NESTED_CONFIG_CONVERTERS` and remove the `IrisConnection` line from the converter map; delete `IrisConnectionClassConverter.java` from `.om/`. Keep the `IrisConnection` import; the two other imports already exist. Run `mvn spotless:apply -pl openmetadata-service` in the Maven container.
- [ ] T017 [US3] (IMPL) Run `NestedSecretConverterCoverageTest` in the Maven container (`mvn -B -ntp -pl openmetadata-service test -Dtest=NestedSecretConverterCoverageTest`, existing image and named volume): expect 2 of 2 passing. Record the output summary in `research.md` (R5).
- [ ] T018 [US3] (IMPL) Negative control: in `.om/`, take the IRIS nested entry out (only that edit), run the same test, expect a failure that names `IrisConnection.authType` and `IrisConnection.sslConfig`; restore the file; run again, expect a pass. Record both outputs in `research.md` (R5). Check with `git -C .om diff -- openmetadata-service` that only the intended change remains before exporting.
- [ ] T019 [P] [US3] (IMPL) Optional, only if the demo stack is up: create an IRIS and a Postgres service through the API and confirm both passwords come back masked; record it in `research.md` (R5). Skip otherwise.

**Checkpoint**: the Java change is proven by the base's own test.

---

## Phase 5: User Story 4 - The rebuilt branch and the answer (Priority: P1)

**Goal**: contract and documents in step, run 4, reply text, force-push by the user.

**Independent Test**: spec scenarios US4-1 to US4-4.

- [ ] T020 [US4] (IMPL) Run `make om-export`, then `make om-check`, `pytest fixtures` (the new check included, now green) and `make docs-check`. Confirm `git status` shows exactly: six files under `overlay/docs/decisions/`, the removed Java overlay file, the edited Python overlay files, the rewritten `patches/ingestion__setup.py.patch` and `patches/…ClassConverterFactory.java.patch`, `fixtures/iris/test_upstream_citations.py`, the regenerated docs table.
- [ ] T021 [US4] (IMPL) Update `specs/009-release-upstream/contracts/om-branch.md` (research R6: the "Server masking" row, the decision-records row, the "never in the branch" wording) and `docs/release/pr-description.md` and `docs/release/pre-open-checklist.md` (the converter line and the driver rule now cited as a record in the tree). Run `pytest fixtures` again (public-text and link checks).
- [ ] T022 [US4] (USER) Commit the work as you wish (the implementer prepares a plain message without AI attribution), so that `make om-branch` can read it: the command refuses uncommitted changes in `overlay/` and `patches/`.
- [ ] T023 [US4] (IMPL) Run `make om-branch` on the committed state: expect exit 0 with every check passing; save the report as `docs/release/om-branch/report-4.md` with a line comparing it to run 3 (new commit and tree id; the diff is exactly this spec). If `main` moved and an edit conflicts (exit 2), use a reviewed copy in `patches-upstream/` as spec 009 allows.
- [ ] T024 [US4] (IMPL) Write `docs/release/review-reply-1.md`: three findings, per finding what changed, where (record names, files), and how it was checked (unit tests unchanged, the coverage test with its negative control, `make om-branch` exit 0 with the new tree id). Short, plain, no reference to anything private; run `pytest fixtures`.
- [ ] T025 [US4] (USER) Force-push the rebuilt commit to `feature/iris-connector` on the fork (a force push: the branch is one rebuilt commit), post the reply of T024 on the pull request, and check on the next bot pass that the three findings are answered.

**Checkpoint**: the pull request shows the new commit and the reply.

---

## Phase 6: User Story 5 - Self-review (Priority: P2)

**Goal**: a table of `REVIEW.md` rules against the final diff.

**Independent Test**: spec scenario US5-1.

- [ ] T026 [US5] (IMPL) Read `REVIEW.md` of the base the branch was built on (`.om-upstream/REVIEW.md`) and go through the branch's final diff (`git -C .om-upstream diff <base>..feature/iris-connector`). Write the table (rule, applies, verdict green/red/n.a., fix or reason) in `research.md` (R7). Fix every red one in the overlay (repeat T020–T023 if needed) or defer it with a reason and an issue; a finding that would change behavior is deferred, not fixed here.
- [ ] T027 [US5] (IMPL) Close item 1 of `docs/release/pre-open-checklist.md` with the table as evidence, and tick item 3's "Server masking" row for the nested entry; run `pytest fixtures`.

**Checkpoint**: the self-review is recorded and the checklist is current.

---

## Dependencies and execution order

- T001 and T002 first. T003 before T004. T004–T009 are parallel (six files); T010 after T004.
- T011 and T012 need the records' slugs (T004–T009); they can start once the slugs are final. T013 after T011. T014 can be written in parallel with T011–T012 and is first run in T020. T015 after T011 and T012.
- T016 can run in parallel with Phase 2 and 3 (Java only). T017 after T016; T018 after T017; T019 optional.
- T020 after T010, T015, T016 and T018. T021 after T020. T022 (user) after T021. T023 after T022. T024 can be drafted after T020 and finalized with T023's numbers. T025 after T023 and T024.
- T026 after T023; T027 after T026.

## Parallel opportunities

- T004–T009 (six records); T016–T018 (Java) alongside T011–T012 (Python); T014 alongside T011.

## Implementation strategy

- **MVP**: US1 + US3 (records and the converter) answer two of the three findings with the least risk; US2's rewrite is the largest edit and is proven by unit tests, so do it in one pass and run them once.
- Rebuild once: do T026's self-review before T022 if time allows, so a single `make om-branch` run and a single force-push cover everything (the order in this list keeps T026 after the first run so the main fixes can go out early; the user may prefer to wait for it).
- No image is rebuilt and no new image is pulled.

## Done when

- [ ] Six records in the branch, each with a guard that exists; the `iris` entry in `setup.py` cites the driver record (T004–T010).
- [ ] `fixtures/iris/test_upstream_citations.py` and `pytest fixtures` and `make docs-check` green; the unit tests: same 236, all passing; the syntax-tree comparison clean (T011–T015, T020).
- [ ] `IrisConnectionClassConverter.java` deleted; the nested entry registered; the coverage test 2 of 2, and the negative control failing as expected (T016–T018).
- [ ] `make om-branch` exits 0; `report-4.md` saved; the contract, the PR description and the checklist match (T021, T023).
- [ ] The reply text written; the user has force-pushed and posted it (T024, T025).
- [ ] The self-review table is in `research.md`; reds fixed or deferred with reasons (T026, T027).

## Owner table

| Owner | Tasks | Count |
|---|---|---|
| (IMPL) | T001–T021, T023, T024, T026, T027 | 25 |
| (USER) | T022, T025 | 2 |
| **Total** | | **27** |

By story: setup 2, US1 8, US2 5, US3 4, US4 6, US5 2.
