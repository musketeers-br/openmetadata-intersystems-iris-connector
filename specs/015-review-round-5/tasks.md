# Tasks: Review round 5

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md)
**Format**: `- [ ] T### [P] [US#] description. Accept: <check>`. `[P]` = no dependency on an unfinished task. IMPL = the implementer session; USER = only the user acts.
**Rules**: tests first and seen failing; edits to base files only through `.om/` then `make om-export`; nothing is committed or pushed without the user's explicit yes. Finding 1 is decided: option B (anchor the default). T011 to T013 are live.

## Phase 1: Setup

- [X] T001 IMPL Confirm that no other session holds `.om/` and `.om-upstream/`, run `make om-import`, and record the base test run. Accept: `make om-check` passes before any edit; the baseline count of the overlay unit tests is written in the report

## Phase 2: US1, a view-only Namespace passes GetTables (finding 2)

- [X] T002 [US1] Test first, `test_iris_connection_checks.py`: with a fake `inspect` and a schema filter, four cases: a table only passes; a view only passes; neither raises with a message naming "table or view"; an empty schema list raises on `GetViews` as before. Accept: the view-only case fails before T003
- [X] T003 [US1] In `iris/connection.py` change `_check_tables` per research R2 (a table or a view; the lookup of views only for a schema with no table; the new message). Accept: T002 passes; `test_connection.py` (integration) still passes on a fixture instance
- [X] T004 [P] [US1] New record `2026-12-22-iris-test-connection-passes-when-a-table-or-a-view-is-visible` (Status, Revisions v1, Guard, Context, Decision, Consequences), cited as `ADR:2026-12-22-iris-test-connection-passes-when-a-table-or-a-view-is-visible` next to `_check_tables`; update the Test Connection paragraph and the troubleshooting row in `docs/connector/iris/index.md`. Accept: `make docs-check` passes

## Phase 3: US2, data quality skips a table the sampler skips (finding 3)

- [X] T005 [US2] Test first, `test_iris_dq_skip.py`: the real `TestCaseRunner` on a fake source whose `get_test_suite_runner` raises: (a) a percentage skip, (b) an `IRIS-ACCESS` skip, each giving `Either(right=TestCaseResults(test_results=[]))`, no failure, one warning naming the table and the reason; (c) a `ValueError` still a failure. Accept: (a) and (b) fail before T006 and T007; (c) passes before and after
- [X] T006 [US2] In `.om`, add `BaseTestSuiteRunner.is_skippable_sampling_error(exc)` in `data_quality/runner/base_test_suite_source.py` (research R3), as a small method that resolves the sampler class as `create_data_quality_interface` does. Accept: a unit call returns True for `IrisSamplingSkippedError` and False for `ValueError`
- [X] T007 [US2] In `.om`, wrap `get_test_suite_runner` in `TestCaseRunner._run` (`data_quality/processor/test_case_runner.py`) and add `TestCaseRunner.is_skippable_sampling_error(table, exc)`; on a skip, `status.warning` and an empty `TestCaseResults`; otherwise re-raise. Accept: T005 passes; `make om-export` writes the two new patch files, each a few lines, and nothing else under `patches/` changes
- [X] T008 [US2] Run the existing data-quality unit tests of the base tree that import the two files, and `test_data_quality.py` on a fixture instance; extend the integration test with one case (a table profiled at a 50 percent sample gives a warning and no failure) if its harness can run the processor, otherwise note why not. Accept: the base tests pass; the integration result is in the report
- [X] T009 [P] [US2] Amend `…iris-access-gaps-and-unsupported-features-are-warnings-never-failures` to v5 (the data-quality step), update its `Guard:` line, and update the GAP-014 connector-behavior line and the limitations row in `docs/connector/iris/index.md` to say "no failure" for data quality too. Accept: `make docs-check` and `pytest fixtures/iris/test_gap_report.py` pass

## Phase 4: US3, defaults and the `^Ens` false positive recorded (finding 1; option B, decided by the user on 2026-12-22)

- [X] T010 [US3] Amend `…the-iris-default-schema-filter-yields-to-the-pipelines-schema-filter` to v2 (case-insensitive prefix matching, why `^Ens` over-matched, the anchored default and its residual false positive `EnsFoo`) and `…one-iris-service-is-one-namespace…` to v2 (the `USER` prefill). Accept: both name the three excludes and the default; `make docs-check` passes
- [X] T011 [US3] Test first: a test in `test_iris.py` runs the real `filter_by_schema` over `Ens`, `Ens_Config`, `EnsLib_HL7`, `EnsPortal` (excluded) and `Ensure`, `Ensemble_Notes`, `ens_data`, `%SYS`, `INFORMATION_SCHEMA`, `Clinic` (the first three kept, the last three as expected) with the default from `irisConnection.json`. Accept: `Ensure`, `Ensemble_Notes` and `ens_data` fail before T012
- [X] T012 [US3] Change the default exclude in `irisConnection.json` to `(?-i:^Ens(?:$|[A-Z_]))`, update `test_system_schemas_excluded_by_default`, `docs/connector/iris/yaml.md`, the filter paragraph of `docs/connector/iris/index.md`, `docs/adr/0009` (an amendment) and the GAP-REPORT lines that quote the pattern. Accept: T011 passes; `make docs-check` and `make docs-types` pass
- [X] T013 [P] [US3] Live evidence (read-only, any IRIS image): list the schemas of the Community image's `USER` Namespace with `INFORMATION_SCHEMA`, apply the default filter, and record how many `Ens*` schemas are excluded and that none of them is kept. Accept: the result is in `research.md`; if any Ensemble schema is now kept, stop and report to the controller before T012 is committed

## Phase 5: US4, helpers and caps (findings 4 and 5)

- [X] T014 [US4] Test first, `test_iris_sampler.py`: `table_fqn` for an entity with a fully qualified name, with only a name, and with neither (`"unknown"`). Accept: passes before and after T015 (it pins the behavior); a grep test or a reviewer check confirms no `getattr(..., "root")` remains
- [X] T015 [US4] In `iris/sampler.py`, `table_fqn` through `model_str` (research R4). Accept: T014 passes; `grep -rn 'getattr(.*"root"' overlay/ingestion/src/metadata/ingestion/source/database/iris/` prints nothing
- [X] T016 [US4] Test first: with `dedup.REPORT_CAP` set to 2, `report_once` called with three keys logs each once and its set stays at 2; a repeated stored key logs once; `UnknownTypes` the same with `first_seen`. Accept: the two cap cases fail before T017
- [X] T017 [US4] Create `iris/dedup.py` (`REPORT_CAP`, `first_report`, moved verbatim from `metadata.py`); `metadata.py` imports them; `report_once` uses `first_report`; `UnknownTypes.first` stops storing past the cap; the two existing tests patch `dedup.REPORT_CAP`. Accept: T016 and the existing `test_iris_access.py`, `test_iris_vector.py`, `test_iris_types.py` pass
- [X] T018 [P] [US4] Amend `…warning-dedup-sets-are-capped-at-1000-keys` to v2 (the two structures; a repeat past the cap may log twice) and cite it next to `report_once` and `UnknownTypes`. Accept: `make docs-check` passes

## Phase 6: Delivery

- [X] T019 IMPL `make om-export`, `make om-check`, `make om-branch` (run 9); write `docs/release/om-branch/report-9.md` with the two new shared-file patches listed and basedpyright and patch-hygiene results. Accept: `om-check` passes; the report names `test_case_runner.py` and `base_test_suite_source.py` and no other new shared file
- [X] T020 IMPL Full run: the overlay unit tests, `pytest fixtures/iris`, `make test-cell` on at least `latest-em` for `admin`, `reader` and `reader_dict` (the full matrix if time allows), `make docs-check`, `make docs-types`; scan the new and changed files for local paths, tokens, person or sponsor names. Accept: all pass; the scan is empty
- [X] T021 IMPL Draft the reply texts for the bots in chat only (no file in the project). Accept: each of the five findings has one short reply that states what changed, or why a partial verdict applies
- [X] T022 USER Review, then commit (explicit yes only). Accept: the user's yes
- [X] T023 USER One push with `--force-with-lease=feature/iris-connector:<sha>` and the replies to the bots. Accept: the user's yes and the push result

## Dependencies

T001 -> (T002 -> T003, T004) , (T005 -> T006 -> T007 -> T008, T009), (T014 -> T015), (T016 -> T017 -> T018), (T010 -> T011 -> T013 -> T012) -> T019 -> T020 -> T021 -> T022 -> T023.
The four groups are independent of each other; finding 3 (T005 to T009) can ship alone. T011 to T013 follow T010 (option B).
