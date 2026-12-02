# Specification Quality Checklist: dbt lineage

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

- Validation run 1 (2026-11-28): all items pass; no clarification marker was needed, because SPIKE-05
  settled the questions the demand listed (database = Namespace, the `Analytics` fixture, the gaps).
- Audience and technical terms: the users of this feature are data engineers who already use dbt and
  OpenMetadata, so dbt and OpenMetadata terms (model, source, materialization, manifest, catalog, run
  results, lineage edge, test case) are user vocabulary. Package names and versions appear only where
  they are the requirement itself (FR-006 pins, FR-016 the missing artifact parser, FR-020 the gaps);
  file layout, the command name and the test design go to `/speckit-plan`.
- Acceptance lines of the request, where they are covered:
  - models match existing assets by full name: FR-010, US1, SC-001;
  - upstream and downstream lineage edges: FR-011, US2 scenarios 1–3, SC-002;
  - dbt descriptions on the assets: FR-012, US2 scenarios 4–5, SC-003;
  - dbt tests as test results: FR-013, US2 scenario 6, SC-004;
  - one documented command regenerates the artifacts: FR-005, US3, SC-006;
  - sample project as a fixture requirement: FR-001..FR-004, FR-007..FR-009;
  - dbt-iris gaps in the gap report (GAP-021, GAP-022, after GAP-020): FR-020, SC-008.
- Open items for the user (not clarification markers; the spec states a default for each):
  1. Fixture owner's review of the `Analytics` catalog change (FR-007, FR-008) is pending (Henrique Dias).
  2. SPIKE-05's findings are not yet reviewed by the other developer; the constitution asks for reviewed
     findings before a spec starts. The spec proceeds on the user's go-ahead and is updated if the review
     changes anything.
  3. The full ingestion test (FR-018) needs an OpenMetadata server and is skipped in CI, as in spec 002;
     every cell runs only the artifact check (FR-017). Adding a server to CI is a separate decision
     (billed minutes and disk).
- Final validation (T029, 2026-12-01, rebased on main 0679111, `latest-em` only, local server):
  - [x] SC-001: 5 of 5 nodes matched by full name, as `admin` and as `reader` (`test_dbt.py` part B).
  - [x] SC-002: exactly 4 `DbtLineage` edges after one run and after a second run.
  - [x] SC-003: model and column descriptions on the model tables; `Clinic.Patient` unchanged.
  - [x] SC-004: 3 of 3 dbt tests are test cases with `Success`.
  - [ ] SC-005: open until the pull request's CI matrix is green (part A passed locally on `latest-em`
    as `admin`, `reader` and `reader_dict`).
  - [x] SC-006: `make dbt-artifacts` regenerates the artifacts in seconds; only allowed fields change.
  - [x] SC-007: with `Analytics` excluded, each model FQN is in a warning and the run ends without error.
  - [x] SC-008: no dbt reference under `iris/` (Q6); GAP-021 and GAP-022 pass `test_gap_report.py`.
  - Gates T001 and T002 closed. Q5 reproduced both gaps on `latest-em` only (the other tracks were not
    started, to save disk; the gap entries keep the earlier results for `latest-cd` and `latest-preview`).
- Not changed: specs 000..006. Fixture and gap-report changes are additive.
