# Implementation Plan: Review round 3

**Branch**: `012-review-round-3` (cut from `main` at `5dd0d2c`, specs 010 and 011 merged) | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/012-review-round-3/spec.md`

**Order of value**: finding 2 (default lineage run fails) first and able to ship alone; then the listing and TLS fixes; then
the two records; then the older P2 items. If time runs out, stop after any phase: each phase leaves a green tree, and the
rebuild (run 6) can be done on whatever is complete.

## Summary

| # | Item | File | Change | Tests |
|---|---|---|---|---|
| 1 | Greptile P1: default lineage run fails | `iris/lineage.py` | override `yield_table_query`: one `IRIS-LINEAGE-UNSUPPORTED` warning, no read | 3 |
| 2 | Gitar: lazy listing escapes the handler | `iris/metadata.py` | `list(...)` inside the block, both listings | 2 |
| 3 | Greptile P2: TLS files remain | `iris/connection.py` | `weakref.finalize(engine, cleanup)` next to `_on_close` | 2 |
| 4a | Gitar: no record for the VECTOR rule | `overlay/docs/decisions/` + `iris/metadata.py` | new record, cited in `_vector_columns` | 0 |
| 4b | Gitar: no record for profile query wins | `overlay/docs/decisions/` + `iris/sampler.py` | new record, cited in the docstring | 0 |
| 5a | Greptile P2: unbounded caches | `iris/metadata.py` | cap the two dedup sets; record for `_vector_cache` | 3 |
| 5b | Greptile P2: median SQL in shared file | `iris/compiles.py`, `patches/` | move the compile hook; drop the patch | 1 |
| 5c | Greptile P2: icon import | `ServiceIconUtils.ts` patch | checked: follows the file's pattern; no change (R7) | 0 |
| 5d | Greptile P2: docstring; two nits | `iris/lineage.py`, others | reword; reasons on suppressions; narrow `pytest.raises` | 0 |

New tests: 3 + 2 + 2 + 3 + 1 = **11** in total (items 1, 2, 3, 5a, 5b). Existing 243 stay green: **254**.

## Technical Context

**Language/Version**: Python 3.11; Markdown; POSIX shell and GNU make.

**Primary Dependencies**: none new (`weakref`, `threading` are standard library).

**Testing**: pytest, offline, in `ingestion/tests/unit/topology/database/` (`test_iris.py`, `test_iris_tls.py`,
`test_iris_vector.py`, `test_iris_access.py`, `test_iris_compiles.py`, `test_iris_median.py`); `pytest fixtures`,
`make docs-check`, `make om-check`, `make om-branch`.

**Target Platform**: macOS or Linux with Docker; GitHub Actions for the project's own CI.

**Project Type**: connector overlay, one patch removed, records, docs.

**Constraints**: no workaround for an IRIS limitation (the unsupported query log is a warning and a gap entry, not an emulation);
no new citation of this repository's records, specs or gap ids by path in files the branch adds; edits to OpenMetadata files only
in `.om/` then `make om-export`; English; no AI attribution; replies only in chat.

**Scale/Scope**: about 60 changed lines of source, 11 tests, 2 new records, 1 revision, 1 gap entry, 2 docs lines, 1 patch removed.

## Constitution Check

Constitution v1.2.2 read on 2026-12-19; the implementer re-reads the file first.

| Gate | Plan | Status |
|---|---|---|
| I. Framework First | Overrides one base method (`yield_table_query`) and uses `weakref.finalize` and the base's own ExitStack hook; the median moves to the connector's hook module | ✅ |
| II. Official Driver Only | Untouched | ✅ |
| III. IRIS Fidelity | Untouched | ✅ |
| IV. Least Privilege | No new grant; the missing query log is stated, not worked around | ✅ |
| V. Nothing Silent | The unsupported lineage becomes a visible status warning and a gap entry; no warning is lost at the cache cap | ✅ |
| VI. Tested on the Matrix | Offline tests in every cell; each fails before the change | ✅ |
| VII. Upstream-Ready | Answers review comments; removes a patch of a shared file | ✅ |
| VIII. English Artifacts | ✅ | ✅ |
| Workflow | `make om-export` before every commit; no AI attribution | ✅ |

## Project Structure

```text
specs/012-review-round-3/{spec.md, plan.md, research.md, tasks.md, checklists/requirements.md}

# OpenMetadata tree (edited in .om/, exported to overlay/ and patches/)
overlay/ingestion/src/metadata/ingestion/source/database/iris/lineage.py      # query-log override, docstring
overlay/ingestion/src/metadata/ingestion/source/database/iris/metadata.py     # listings, caps, record citation
overlay/ingestion/src/metadata/ingestion/source/database/iris/sampler.py      # record citation
overlay/ingestion/src/metadata/ingestion/source/database/iris/connection.py   # finalizer
overlay/ingestion/src/metadata/ingestion/source/database/iris/compiles.py     # + median
overlay/ingestion/tests/unit/topology/database/*.py                           # 11 new tests; nits
overlay/ingestion/tests/integration/iris/test_tls_fixture.py                  # narrow pytest.raises
overlay/docs/decisions/                                                       # 2 new records; 1 revision
patches/ingestion__src__metadata__profiler__orm__functions__median.py.patch   # removed

# Dev-repository files
GAP-REPORT.md                                                                 # new entry: no query log (after GAP-025)
docs/connector/iris/index.md                                                  # lineage row, link to the entry
docs/release/om-branch/report-6.md                                            # the new run
docs/release/pre-open-checklist.md                                            # one evidence line
```

**Structure Decision**: all changes stay in the connector's own files, except the removal of one patch.

## Docker Footprint

| Item | Change | Size |
|---|---|---|
| Images, new or rebuilt | none (unit tests; no Java change, no Maven run) | 0 |
| Images used | the Node image of `make om-branch`, already on disk | 0 |
| Disk outside Docker | the second OpenMetadata tree (about 3 GB) reused from run 5 if kept; `make om-branch` stops below 4 GB free | up to ~3.2 GB |
| Containers, volumes | none kept; the optional integration check reuses the IRIS image for one container, removed afterwards | 0 |

## Complexity Tracking

No constitution violations to justify.
