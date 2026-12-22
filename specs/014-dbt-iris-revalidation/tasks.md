# Tasks: Revalidate dbt lineage against dbt-iris 2.1.0

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md)
**Tests**: required, written before the change they guard (offline first).
**Format**: `- [ ] T### [P] [US#] description. Accept: <check>`. `[P]` = no dependency on an unfinished task.
**Roles**: IMPL = the implementer session; USER = only the user acts. Nothing is committed or pushed without the user's explicit yes.
**Order rule**: T001 to T003 change no repository file. Phases 2 to 4 start only after T003, and the user approves the five decisions of plan.md before T004.

## Phase 1: Spike (read-only, scratch directory outside the repository)

- [ ] T001 IMPL Confirm the working state: spec 013's `make om-branch` run 7 is closed, `.om` has one writer (this one), and the three IRIS images are local. Accept: stated in the report; if run 7 is open, stop here
- [ ] T002 IMPL [US1] Run research R1 on `latest-em`, `latest-cd` and `latest-preview` with a scratch venv and a scratch copy of `fixtures/dbt/`, and fill the "Revalidation record" of research.md: versions (`uv pip list`), IRIS build, relation type of both models from `INFORMATION_SCHEMA.TABLES` and `.VIEWS`, the artifacts' `database`, `schema`, `relation_type` and `dbt_schema_version`, new fields against the committed 1.9.2 artifacts, reader visibility of the view, replacement of an existing v7 table, and the profile alias. Accept: every cell of the record is filled or says "not tested" with the reason; no repository file other than research.md changed
- [ ] T003 IMPL [US3] From the record, state in research.md which branch applies: **A** (the view is a view: catalog v8) or **B** (still a table: no catalog change), and for GAP-021 and GAP-022 which tracks reproduce. Report to the controller. Accept: the branch is written down with the evidence rows that support it

## Phase 2: Pins and regeneration command (US1)

- [ ] T004 [P] [US1] Update `fixtures/dbt/requirements.txt` to the three pins of research R5 (`dbt-core` and `dbt-adapters` as T002 resolved, `dbt-iris==2.1.0`); no driver pin, no `sqlalchemy-*`. Accept: in a scratch venv `uv pip install -r` succeeds; `dbt --version` shows the three versions; `uv pip list` shows `intersystems-irispython` with a version and no `sqlalchemy-iris`
- [ ] T005 [US1] In `fixtures/dbt/build-artifacts.sh`: make the guard match the catalog version of T003, and recreate `.venv` when its installed dbt-iris differs from `requirements.txt` (a stale 1.9.2 venv must not be reused). Accept: with a venv built from 1.9.2 present, the script rebuilds it and ends with `dbt-artifacts: wrote …`; with the matching venv it does not rebuild
- [ ] T006 [P] [US3] Update `fixtures/dbt/README.md`: the pins, why the venv stays separate (research R5), the real view if branch A, the driver now declared by dbt-iris. Accept: every command in it runs as written

## Phase 3: Fixtures, branch A only (US1, US2)

- [ ] T007 [US2] Test first in `fixtures/iris/test_seed.py` (offline): `CATALOG_VERSION == 8`, `VERSION_HISTORY[8]` exists, `EXPECTED["objects"]` says `VIEW` for `Analytics.stg_active_patient` and `BASE TABLE` for `patient_balance`, `EXPECTED["columns"]` matches what T002 recorded for the view, every v1 to v7 entry is otherwise unchanged. Live: both readers can `SELECT COUNT(*)` from the view. Accept: the offline tests fail before T008
- [ ] T008 [US2] In the loader (`overlay/ingestion/tests/integration/iris/data/seed.py`): `CATALOG_VERSION = 8`, `VERSION_HISTORY[8]`, `Analytics.stg_active_patient` created with `CREATE VIEW … AS <the model's SELECT>`, cleanup drops it with `DROP VIEW`, `EXPECTED` updated; add the grant only if T002 showed the schema grant does not cover the view. Accept: T007 passes; a load prints `PASS` for the view under C1, C2, C5, C8 and C9 on the three tracks; after `DROP VIEW Analytics.stg_active_patient` a self-check fails naming C1 and that object
- [ ] T009 [US2] Run `pytest fixtures/iris` against a `latest-em` container loaded at v8, and `test_access.py`, `test_types.py`, `test_vector.py` (they iterate `READER_SCHEMAS`). Accept: all pass; the existing v7 vector and type tests are unchanged

## Phase 4: Artifacts and tests (US1, US2)

- [ ] T010 [US1] `make iris-up iris-seed`, then `make dbt-artifacts` on `latest-em`, then `make om-export`. Accept: the guard sees the new version; dbt reports 2 models and 3 tests passing in under 5 minutes; the diff of the three artifacts shows only spec 007's allowed fields plus the 2.x changes, each listed
- [ ] T011 [US1] Add to `specs/007-dbt-lineage/contracts/dbt-artifacts.md` a short section "Changes with dbt-iris 2.x" listing every new or changed field from T010 (schema versions, `relation_type`, anything else). Accept: each difference in the T010 diff beyond the old allowed list is named there
- [ ] T012 [US2] Test first in `test_dbt.py` part A: check 7, each model's relation type in the catalog artifact equals IRIS's `TABLE_TYPE` for it; check 2 (columns) keeps comparing artifact against IRIS, now for the view. Accept: on the old 1.9.2 artifacts (git stash of T010) check 7 fails for `stg_active_patient`; with the new artifacts it passes on every cell
- [ ] T013 [US2] Update part B: `stg_active_patient` `tableType == View`, `patient_balance` Regular, the rest as in spec 007. Accept: against a local server (`make om-image`, Elasticsearch up, `OM_HOST_PORT` a full URL) part B passes for `admin` and `reader`; the US4 warning test still passes for the right reason (Elasticsearch up)
- [ ] T014 [US2] Run `make test-cell TAG=<track> LOGIN=<login>` for part A on all 9 cells (or the matrix as spec 001 defines it). Accept: all 9 pass, and no cell runs dbt

## Phase 5: Gaps, docs, policy (US3)

- [ ] T015 [US3] Run the GAP-021 and GAP-022 reproductions on 2.1.0 on each track, record the output in research.md. Accept: output pasted per track; a track not run is "not tested"
- [ ] T016 [US3] Update `GAP-REPORT.md` per research R3: each entry marked resolved in dbt-iris 2.x only for tracks with a clean 2.1.0 reproduction, 1.9.2 evidence kept as history, `IRIS tracks` showing `not reproduced` or `not tested` per track, labels and numbering unchanged. Accept: `pytest fixtures/iris/test_gap_report.py` passes
- [ ] T017 [P] [US3] Update the connector docs (`docs/connector/iris/index.md`: dbt section and the limitations rows) and `README.md` (known gaps, running tests, the dbt line) for the policy of research R4. Accept: `make docs-check` and `make docs-types` pass; no sentence says "resolved" for an untested track
- [ ] T018 [P] [US3] Add the `## Amendment` to `docs/adr/0011-native-dbt-ingestion.md` and the pointer lines to spec 007's `quickstart.md`, `research.md` (R6) and `data-model.md` (research R7). Accept: no spec 007 history is rewritten; `grep -rn "1.9.2" docs README.md fixtures` shows only history and the policy sentence

## Phase 6: Delivery

- [ ] T019 IMPL `make om-export`, `make om-check`, `make om-branch` (run 8), write `docs/release/om-branch/report-8.md` and the reviewed `patches-upstream/` copy if the flow asks for one. Accept: `om-check` passes; the report lists every changed overlay file; `grep -rli dbt overlay/ingestion/src/metadata/ingestion/source/database/iris/` prints nothing
- [ ] T020 IMPL Final scan: no `/Users/`, token, person or sponsor name in the new or changed files; the full fixture suite and `make docs-check` pass. Accept: the scan output is empty and the results are in the report
- [ ] T021 USER Review, then commit (explicit yes only). Accept: the user's yes
- [ ] T022 USER Push the upstream branch with `--force-with-lease=feature/iris-connector:<sha>` and post any needed note on the pull request. Accept: the user's yes and the push result

## Dependencies

T001 -> T002 -> T003 -> (T004, T006) -> T005 -> T007 -> T008 -> T009 -> T010 -> T011, T012 -> T013 -> T014 -> T015 -> T016 -> (T017, T018) -> T019 -> T020 -> T021 -> T022.
Branch B skips T007 to T009 and T012's view case; T010 still runs.
