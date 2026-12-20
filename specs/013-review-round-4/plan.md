# Implementation Plan: Review round 4

**Branch**: `013-review-round-4` (cut from `main` at `49b23b3`) | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md)

**Order of value**: finding 1 (the skip recorded as a failure) first and able to ship alone; then the median; then the record.
After any phase the delivery tasks still apply to what is done.

## Summary

| # | Finding | File | Change | New tests |
|---|---|---|---|---|
| 1 | Greptile P1: skip recorded as failure | `profiler/processor/processor.py`, `profiler/source/database/base/profiler_source.py` (two small patches), warning record v4, docs row, integration expectation | the profiler step honors the base skip hook, as the sample-data step does | 3 |
| 2 | Gitar bug: NULL median for one row | `iris/compiles.py` | clamp the target row to at least 1 | 13 (1 shape + 12 executed cases) |
| 3 | Gitar quality: no record for the cap | `overlay/docs/decisions/` + `iris/metadata.py` | new record, cited next to `REPORT_CAP` | 0 |

16 new cases; 254 + 16 = **270**.

## Technical Context

**Language/Version**: Python 3.11; Markdown; POSIX shell and GNU make. **Dependencies**: none new (SQLite from the standard library
runs the executed median cases). **Testing**: pytest offline in `ingestion/tests/unit/topology/database/` (`test_iris_sampler.py`
or a new `test_iris_profiler_skip.py`, `test_iris_median.py`, `test_iris_compiles.py`); `pytest fixtures`, `make docs-check`,
`make om-check`, `make om-branch`.

**Constraints**: no workaround for an IRIS limitation; shared files changed only by minimal patches; edits in `.om/` then
`make om-export`; English; no AI attribution; replies in chat only.

**Scale/Scope**: about 20 lines in two shared files, 1 expression, 1 record, 1 revision, 1 docs row, 16 test cases.

## Constitution Check

Constitution v1.2.2 read on 2026-12-19; the implementer re-reads it first.

| Gate | Plan | Status |
|---|---|---|
| I. Framework First | Reuses the base `is_skippable_sampling_error` hook (used by the sample-data step and the Databricks sampler); the patch generalizes it to the profiler step | ✅ |
| II–IV | Untouched | ✅ |
| V. Nothing Silent | The skipped table keeps its warning; only the false failure goes; no sampling workaround | ✅ |
| VI. Tested on the Matrix | Offline tests in every cell; each fails before; optional IRIS check | ✅ |
| VII. Upstream-Ready | Two small generic patches that help other samplers too; stated in the reply | ✅ |
| VIII. English Artifacts / Workflow | ✅ | ✅ |

## Project Structure

```text
specs/013-review-round-4/{spec.md, plan.md, research.md, tasks.md, checklists/requirements.md}

patches/ingestion__src__metadata__profiler__processor__processor.py.patch                 # new
patches/ingestion__src__metadata__profiler__source__database__base__profiler_source.py.patch   # new
overlay/ingestion/src/metadata/ingestion/source/database/iris/compiles.py     # median clamp
overlay/ingestion/src/metadata/ingestion/source/database/iris/metadata.py     # citation next to REPORT_CAP
overlay/ingestion/tests/unit/topology/database/                               # 16 cases
overlay/ingestion/tests/integration/iris/test_profiler.py                     # a skip is no longer a failure
overlay/docs/decisions/                                                       # 1 new record; v4 of the warning record
docs/connector/iris/index.md, GAP-REPORT.md                                   # the percentage row and the GAP-014 behavior line
docs/release/om-branch/report-7.md, docs/release/pre-open-checklist.md
```

## Docker Footprint

None: unit tests only, no image built or pulled, no Maven run. The second OpenMetadata tree (about 3 GB) is reused from run 6 if
kept; `make om-branch` stops below 4 GB free. The optional IRIS check reuses the existing image for one container, removed afterwards.

## Complexity Tracking

The two patches touch shared files; the upstream rule keeps patches of shared files minimal and allows them where no overlay point exists, and
research R1 shows none does (the exception is raised before any connector code can intercept it).
