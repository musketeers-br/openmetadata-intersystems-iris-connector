# Implementation Plan: Review round 5

**Branch**: `015-review-round-5` (from `main` at `f3a9e9e`) | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

## Summary

| Finding | Change | Where | Shared file? |
|---|---|---|---|
| 1 Defaults unrecorded, `^Ens` over-match | Records v2; decision A or B below | `overlay/docs/decisions`, `irisConnection.json`, docs | no |
| 2 View-only Namespace | `_check_tables` accepts a visible table or view | `iris/connection.py` | no |
| 3 Data-quality skip | A hook plus a guarded call, the profiler design of spec 013 | two data-quality files | **yes, 2 patches** |
| 4 `model_str` | one function | `iris/sampler.py` | no |
| 5 Dedup caps | leaf module `iris/dedup.py`; `report_once`, `UnknownTypes` | `iris/` | no |

Findings 2 to 5 are independent of each other. Finding 3 is the only one that changes shared files. Finding 1 waits for the
user's decision.

## Decisions for the user

1. **`^Ens` default (finding 1)**. **Decided by the user on 2026-12-22: option B, anchor the default.** Option A is kept below as the rejected alternative.
   - **A, record only (not chosen).** Keep `^Ens`. The record states that it is a case-insensitive prefix and that it
     also hides user schemas such as `Ensure` or `ens_data`; the workaround is a pipeline pattern, which replaces the
     default. No behavior change, no schema or fixture change. Smallest, and keeps a known false positive.
   - **B, anchor it (chosen).** Replace `^Ens` with `(?-i:^Ens(?:$|[A-Z_]))`. Ensemble's SQL schemas are `Ens`,
     `Ens_…`, `EnsLib_…`, `EnsPortal_…`, `EnsHL7_…` (an `Ens` followed by an uppercase letter, an underscore or the end),
     so they stay excluded; `Ensure`, `Ensemble_Notes` and `ens_data` are kept. Case-sensitive on purpose, because the
     framework matches with `re.IGNORECASE` and the scoped `(?-i:…)` switches it off for this pattern only. **Trade-off**:
     it is a behavior change of a default (a service with no pipeline pattern starts cataloging schemas such as `Ensure`);
     a user schema named `EnsFoo` is still hidden (no prefix rule can tell it from `EnsLib`); and the pattern is less
     readable than `^Ens`. It touches `irisConnection.json`, the generated `serviceConnection.json` (by `make om-branch`),
     `docs/connector/iris/yaml.md`, the docs paragraph and ADR-0009 (an amendment). It needs no fixture change: the offline
     test runs the real filter over a list of names, and an optional live check lists the real `Ens*` schemas of the
     Community image's `USER` Namespace (about 100, per SPIKE-01) and shows they are all still excluded.
2. **`GetTables` rule (finding 2).** A table **or** a view in any in-scope schema passes. A Namespace with neither still
   fails (recommended: it means a wrong Namespace or a login without `SELECT`, and a pass would hide it). The alternative,
   accept an empty list, is rejected as a silent pass.
3. **Data-quality skip design (finding 3).** Same as the profiler: a hook on the runner that asks the sampler class, one
   guarded call in the processor, a warning instead of a failure, other errors re-raised. Two small shared-file patches.
   Alternative rejected: making `IrisSampler` return no rows (a workaround; the interface would still run every test).
4. **Cap helper location (finding 5).** Move `REPORT_CAP` and `first_report` to a leaf module `iris/dedup.py`; `metadata.py`
   re-imports them, and the two tests that set the cap patch `dedup.REPORT_CAP`. Alternative: import from `metadata.py`,
   which is a cycle for `types.py`.
5. **One force-push for the round**, after the user approves the commit (as in spec 013). Commit and push stay with the user.

## Technical Context

**Language/Version**: Python 3.11 (overlay and tests). **Dependencies**: none new.
**Testing**: offline pytest under `overlay/ingestion/tests/unit/topology/database/`, the Test Connection and data-quality
integration tests on the fixtures, `make om-check`, `make om-branch`, `make docs-check`, `make docs-types`.
**Constraints**: tests first and failing first; no IRIS gap workaround; English; no private material; patches of shared files
minimal.
**Scale/Scope**: about 20 new test cases, 2 shared-file patches, 4 record edits and an ADR-0009 amendment, 1 new record, 1 new module.

## Constitution Check (v1.2.2)

| Principle | Result |
|---|---|
| Official driver only | Holds; no driver or dialect change. |
| No workaround for IRIS gaps | Holds: the percentage stays unsupported; only how a skip is recorded changes (same as spec 013). |
| Nothing silent | Holds: a skip is a warning with the table and reason; a Namespace with no table or view still fails. |
| Upstream rule | Overlay plus `patches/` plus `make om-branch`; two minimal shared-file patches, because the data-quality runner has no overlay extension point (spec 013 research). |
| Fixtures additive | No catalog change. |

## Project Structure

```text
specs/015-review-round-5/                     spec, plan, research, tasks, checklist
overlay/ingestion/src/metadata/ingestion/source/database/iris/
    connection.py   _check_tables (finding 2)
    sampler.py      table_fqn, report_once (findings 4, 5)
    types.py        UnknownTypes (finding 5)
    dedup.py        NEW leaf: REPORT_CAP, first_report (finding 5)
    metadata.py     imports first_report from dedup
overlay/openmetadata-spec/.../irisConnection.json     default excludes (option B)
overlay/ingestion/tests/unit/topology/database/       test_iris_connection_checks.py, test_iris_dq_skip.py, additions
overlay/docs/decisions/                                4 records extended, 1 new
patches/ingestion__src__metadata__data_quality__processor__test_case_runner.py.patch        NEW
patches/ingestion__src__metadata__data_quality__runner__base_test_suite_source.py.patch     NEW
docs/connector/iris/{index,yaml}.md, docs/adr/0009-*, GAP-REPORT.md, README.md              wording
```

## Docker footprint

None: no new image, volume or build; the live checks use the local IRIS images already present.

## Complexity Tracking

| Item | Why | Simpler option rejected because |
|---|---|---|
| Two shared patches | The runner creates the sampler before any `try`, with no overlay point | A sampler that returns no rows is a workaround and still runs every test |
| Leaf module `dedup.py` | `types.py` and `sampler.py` cannot import `metadata.py` (cycle) | Three copies of the same cap rule |
