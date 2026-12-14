# Specification Quality Checklist: UI help, docs, TLS and demo

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-11-28
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- Validation run 1 (2026-11-28): all items pass.
- Audience and technical terms: the users are OpenMetadata administrators and data engineers, so
  connection fields, TLS, grants, profiler and dbt are user vocabulary. Paths such as `docs/connector/` and
  `demo/` are where the deliverables live, which is part of the request; how they are built goes to the plan.
- Acceptance lines of the request:
  - help for every field: FR-001..FR-003, SC-001;
  - TLS documented and verified against a real server at least once (reopened 2026-11-30, after the
    2026-11-28 document-only decision was withdrawn): FR-004..FR-010d, FR-020, SC-002, SC-005;
  - demo in about 30 minutes from written steps: FR-016..FR-022, SC-003, SC-007;
  - generated type table and gap links: FR-012, FR-014, SC-004.
- Decisions taken as defaults, not markers (listed for the user):
  1. The 30 minutes start at the compose command, with the overlay images already built. Image publishing is
     out of scope.
  2. The demo's dbt step and the GAP-021/022 links need spec 007 merged first.
  3. The dry-run tester is the reviewer unless someone newer is available.
  4. The profiler limits are stated as spec 006 built them: aborted with a warning, not a wrong verdict.
- No spike feeds this spec, so the constitution's spike gate does not apply.

## T026 final validation (2026-12-03, implementation session)

Run on `008-ui-docs-demo` at `46406b3` plus the uncommitted work, images from `make om-image`, demo stack `iris-demo` up.

- Q1 passed: `test_help_panel.py` and `test_docs_links.py` (4 tests), `make docs-check` up to date.
- Q2 passed: `test_iris_tls.py`, 12 tests. `test-cell` on `latest-em` passed for `reader` and `admin` (97 passed, 13 skipped each),
  including `test_tls.py`. `pytest fixtures`: 67 passed. `om-check` twice: no diff.
- Demo: `make demo-up` (ports remapped, see `demo/compose.override.yml`), `make demo-seed` (`FIXTURES OK v7`), then
  metadata 12 tables, profiler 98.85% (stream columns abort with SQLCODE -37, GAP documented), dbt 100%.

| SC | State | Reason |
|---|---|---|
| SC-001 | ticked | `test_help_panel.py` passes |
| SC-004 | ticked | `docs-check` and `test_docs_links.py` pass. The GAP-006 entry was decided on 2026-12-03 (T024/T025): it is shown to users as a line in `docs/connector/iris/index.md`, no longer hidden |
| SC-002 | open | The manual TLS run (T020, Q3) belongs to `cli_implementadora`. Automated `test_tls.py` passes against a real IRIS |
| SC-005 | open | Same run (log grep). The unit test for no secret in logs passes |
| SC-003 | open | Dry run of 2026-12-13 by an automated agent (research R11): about 4 minutes of commands, 10–15 minutes estimated with a person in the UI; README fixed. Counts as T022 only if the reviewer accepts it |
| SC-006 | open | Needs the walkthrough (T023) |
| SC-007 | ticked | `make demo-down` run on 2026-12-03: 0 containers, 0 volumes and 0 networks named `iris-demo`; the `omd000` stack and the test containers are untouched |
| Q5 | ticked | Checked in the R11 dry run (headless browser): each field's section shows; for Username, Host and Port, and Namespace it sits below the requirements (scroll the panel) |
