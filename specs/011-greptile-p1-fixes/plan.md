# Implementation Plan: Greptile P1 fixes

**Branch**: `011-greptile-p1-fixes` (cut from `010-upstream-review-fixes` at `dade58d`, pull request #52, not merged) | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/011-greptile-p1-fixes/spec.md`

**Depends on spec 010 (#52).** The same files were rewritten there (citations in `iris/metadata.py` and `iris/sampler.py`),
and the record this spec amends exists only on that branch. Do not start until 010's `make om-branch` run has finished:
`.om/` and `.om-upstream/` are shared and have one writer at a time. If #52 merges first, rebase this branch onto `main`.

## Summary

Two small behavior fixes, proven by offline tests, carried to the pull request through the overlay.

- **Finding 1 (VECTOR cache)**: `iris/metadata.py`, `_vector_columns` (about lines 234–253 on the 010 branch) assigns
  `self._vector_cache = {}` before the dictionary read and replaces it afterwards; another worker that passes the
  `"_vector_cache" in self.__dict__` check meanwhile returns the empty dict and `enrich_vector_columns` (about lines 203–232)
  leaves its VECTOR columns as VARCHAR. Fix: a lock created at construction, a double-checked fast path, the read into a
  local variable, and one assignment when it is complete (R1).
- **Finding 2 (percentage skip)**: `iris/sampler.py`, `_check_percentage` (about lines 85–101) skips on a percentage below
  100 without looking at `self.sample_query`. Fix: return early when a sample query is set, as the constructor already does for
  the randomized warning (R2).
- **Record and docs**: amend the record on warnings and skips (v2) and one sentence each in the connector docs page and the
  gap entry (R2, R4).
- **Rebuild and reply**: `make om-export`, `make om-check`, `pytest fixtures`, `make docs-check`, then `make om-branch` run 5,
  `docs/release/review-reply-2.md`, and the user's force-push (R5).

## Technical Context

**Language/Version**: Python 3.11; Markdown; POSIX shell and GNU make.

**Primary Dependencies**: none new. `threading` from the standard library for the lock; the test uses `threading.Event` for
the interleaving.

**Storage**: N/A.

**Testing**: pytest, offline: `ingestion/tests/unit/topology/database/test_iris_vector.py` (3 new) and
`test_iris_sampler.py` (3 new); the existing 236 stay green. `pytest fixtures`, `make docs-check`, `make om-check`,
`make om-branch`.

**Target Platform**: macOS or Linux with Docker; GitHub Actions for the project's own CI.

**Project Type**: connector overlay (two files), tests, a decision record, docs and release documents.

**Performance Goals**: no measurable change; the lock is taken only until the cache is published, then the fast path reads it
without locking.

**Constraints**:
- no workaround for an IRIS limitation; no behavior change except the two stated;
- files the branch adds carry no citation of this repository's records, specs or gap ids (the check of spec 010 stays green);
- edits to OpenMetadata files only in `.om/`, exported with `make om-export`;
- English artifacts; no AI attribution; no private correspondence.

**Scale/Scope**: 2 source files edited (about 25 lines), 2 test files extended (6 tests), 1 record amended, 2 docs paragraphs,
1 reply text, 1 run report.

## Constitution Check

Constitution v1.2.2 read on 2026-12-18; the implementer re-reads the file at the start in case an amendment landed.

| Gate | Plan | Status |
|---|---|---|
| I. Framework First | The sampler follows the base sampler's priority for a sample query; nothing is reimplemented | ✅ |
| II. Official Driver Only | Untouched | ✅ |
| III. IRIS Fidelity | Untouched (the cache key stays `(schema, table, column)`, exact case) | ✅ |
| IV. Least Privilege | A login without the dictionary grant still gets one hint and an empty result; no prerequisite is added | ✅ |
| V. Nothing Silent | The skip and its warning remain for the unsupported case; the exemption for a profile query is stated in the record and the docs; no workaround added | ✅ |
| VI. Tested on the Matrix | Offline tests in every cell; three fail before the fix; no new matrix cell | ✅ |
| VII. Upstream-Ready | Answers a review on the upstream pull request; the fix mirrors the base sampler's rule | ✅ |
| VIII. English Artifacts | ✅ | ✅ |
| Licensing | Added files keep OpenMetadata's header; the driver stays out of the core | ✅ |
| Workflow | `make om-export` before every commit; no AI attribution | ✅ |

**Post-design re-check**: unchanged. No new ADR in this repository; the amended record lives in OpenMetadata's tree.

## Project Structure

### Documentation (this feature)

```text
specs/011-greptile-p1-fixes/
├── plan.md
├── research.md      # R1 the cache fix and its test, R2 the sampler fix and its test, R3 the bound (P2 a), R4 record and docs, R5 flow
├── checklists/requirements.md
└── tasks.md
```

### Source code

```text
# OpenMetadata tree (edited in .om/, exported to overlay/)
overlay/ingestion/src/metadata/ingestion/source/database/iris/metadata.py     # _vector_columns, __init__ (the lock)
overlay/ingestion/src/metadata/ingestion/source/database/iris/sampler.py      # _check_percentage
overlay/ingestion/tests/unit/topology/database/test_iris_vector.py            # +3 tests
overlay/ingestion/tests/unit/topology/database/test_iris_sampler.py           # +3 tests, the _sampler helper takes sample_query
overlay/docs/decisions/2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures.md   # amendment v2

# Dev-repository files
docs/connector/iris/index.md                                                  # the Sampling paragraph
GAP-REPORT.md                                                                 # the connector-behavior line of the no-random-function entry
docs/release/om-branch/report-5.md                                            # the new run
docs/release/review-reply-2.md                                                # the reply for the two findings
docs/release/pre-open-checklist.md                                            # one evidence line for run 5
```

**Structure Decision**: both fixes stay inside the connector's own files; no patch to a shared OpenMetadata file is touched.
The tests sit beside the existing ones and reuse their fakes.

## Docker Footprint

| Item | Change | Size |
|---|---|---|
| Images, new or rebuilt | **none**; unit tests only, no Java change, so no Maven run | 0 |
| Images used | the Node image of `make om-branch`, already on disk | 0 |
| Disk outside Docker | the second OpenMetadata tree (about 3 GB), reused from run 4 if kept; `make om-branch` stops below 4 GB free | up to ~3.2 GB |
| Containers, volumes | none kept; the optional integration check reuses the existing IRIS image for one container, removed afterwards | 0 |
| No-cache rebuilds | none | — |

## Complexity Tracking

No constitution violations to justify.
