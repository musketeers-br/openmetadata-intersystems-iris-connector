# Requirements checklist: dbt-iris 2.1.0 revalidation

- [x] Three user stories, each independently testable, with acceptance scenarios
- [x] FR-001 to FR-012 each map to a task (pins T004; driver T004/T002; script T005; per-track record T002/T015; artifacts T010/T011; catalog T007/T008; tests T012/T013; gaps T016; policy T017; docs T017/T018; no dbt in `iris/` T019; delivery T019)
- [x] Success criteria measurable (SC-001 to SC-006)
- [x] Public facts separated from facts to be measured (spec table; research R1)
- [x] Out of scope listed (Python models, snapshots, merge strategies, dbt 2, CI dbt)
- [x] Five decisions for the user listed in plan.md, each with its alternative
- [x] No connector code change; no shared-file patch; upstream through overlay and `make om-branch` (run 8)
- [x] Catalog change additive only (v8), conditional on the spike
- [x] Gap entries resolved only with evidence per track
- [x] No person, sponsor, correspondence, local path or token in any artifact
- [ ] User approval of the five decisions (pending)
