# Implementation Plan: Revalidate dbt lineage against dbt-iris 2.1.0

**Branch**: `014-dbt-iris-revalidation` (from `main` at spec 009's merge) | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md)

## Summary

Spec 007 proved dbt lineage with `dbt-iris==1.9.2` and recorded two gaps against it. This spec reruns the
same sample project on 2.1.0 and changes only what the run proves.

| Step | What | Where |
|---|---|---|
| 1. Spike | Build `fixtures/dbt/` on 2.1.0 on three tracks and record versions, relation types, artifact fields | R1, R2 (read-only, no repository change) |
| 2. Fixtures | Pins; catalog v8 if `stg_active_patient` is now a view; loader and `EXPECTED` | `fixtures/dbt/`, `seed.py`, `test_seed.py` |
| 3. Artifacts and tests | Regenerate the artifacts; part A type check; part B `tableType` | `test_dbt.py`, overlay data |
| 4. Gaps and docs | GAP-021, GAP-022, ADR-0011 amendment, connector docs, README, spec 007 pointers | R3, R4, R5 |
| 5. Delivery | `make om-export`, `om-check`, `om-branch` run 8 | spec 009's flow |

No connector (`iris/`) code changes. Steps 2 to 4 start only after step 1 says what changed; if the run shows a
table, the catalog stays v7 and only pins, gaps and docs move.

## Decisions for the user

Each is written in the artifacts as the recommended choice; a different answer changes only the part named.

1. **Support policy**: pin and test **only 2.1.0**; the docs say "tested with dbt-iris 2.1.0 (needs dbt-core 1.10+
   and Python 3.10+)" and that 1.9.x is not tested. The alternative, a second 1.9.2 environment kept as a matrix
   column, doubles the dbt venv and the regeneration time for a version the maintainers have replaced. (R4)
2. **Real view in the fixtures**: if 2.1.0 builds a view, catalog **v8** makes `stg_active_patient` a view in the
   loader, so the committed artifacts, the IRIS relation and the part B assertion (`tableType = View`) agree. The
   alternative keeps a table in the loader and drifts from what dbt builds. Changed part: only fixtures and
   tests. (R2)
3. **Gap wording**: GAP-021 and GAP-022 keep their ids and history, and are marked resolved in dbt-iris 2.x **only
   with** a clean reproduction on every track run; any track not run stays "not tested". Not deleted: ids are
   never reused (`test_gap_report.py`). (R3)
4. **Environment**: `fixtures/dbt/.venv` stays separate from `.om/env`. The reason changes: not a file collision
   (gone with 2.x) but dbt-core's own pins and an isolated toolchain. It now holds the official driver, installed
   by dbt-iris itself. (R5)
5. **dbt-core pin**: keep the exact version that the run resolved (1.12.x, as in spec 007) and pin
   `dbt-adapters` with it; dbt-iris 2.1.0 only sets minimums. A different resolved pair is recorded, not guessed.
   (R5)

## Technical Context

**Language/Version**: Python 3.11 (dbt venv and tests); POSIX shell. dbt-iris 2.1.0 needs 3.10+.
**Primary Dependencies (dbt venv only)**: `dbt-iris==2.1.0`, `dbt-core`, `dbt-adapters`, and
`intersystems-irispython>=5.4.0` through dbt-iris. Nothing is added to `.om/env`.
**Storage**: the fixture IRIS instance (catalog v7, v8 if R2 applies); committed artifacts in the overlay.
**Testing**: `pytest fixtures/iris` (seed, gap report), `pytest tests/integration/iris/test_dbt.py -m iris` (part A
on every cell, part B against a server), `make docs-check`, `make docs-types`, `make om-check`.
**Target Platform**: macOS and Linux developers; CI cells run part A with the committed artifacts, never dbt.
**Constraints**: catalog is additive only; artifacts keep spec 007's contract; no `iris/` change; English.
**Scale/Scope**: about 20 tasks, 3 IRIS tracks, 2 models, 3 tests, 2 gap entries.

## Constitution Check (v1.2.2)

| Principle | Result |
|---|---|
| Official driver only (ADR-0002) | Holds, and improves: the dbt venv now has the official driver as a declared dependency, not a vendored copy. No community dialect anywhere. |
| No workaround for IRIS gaps | N/A: both gaps are in dbt-iris, and the connector does nothing about them. |
| Driver never vendored | Holds; the wheel no longer vendors it either. |
| Fixtures additive only | Catalog v8, if any, adds a `VERSION_HISTORY` entry and changes no v1-v7 statement except re-creating one relation as a view. |
| Upstream rule (overlay + `make om-branch`) | Followed (FR-012). No shared-file patch. |
| English artifacts, no private material | Followed (SC-006). |

## Project Structure

```text
specs/014-dbt-iris-revalidation/   spec, plan, research, tasks, checklist
fixtures/dbt/                      requirements.txt, README.md, build-artifacts.sh (guard and Python version)
fixtures/iris/test_seed.py         v8 expectations (if R2 applies)
fixtures/iris/test_gap_report.py   unchanged; must still pass
overlay/.../iris/data/seed.py      DERIVED view statement, CATALOG_VERSION 8, EXPECTED, VERSION_HISTORY
overlay/.../iris/data/dbt/         regenerated artifacts
overlay/.../iris/test_dbt.py       part A type check, part B tableType
GAP-REPORT.md, README.md, docs/connector/iris/index.md, docs/adr/0011-native-dbt-ingestion.md
specs/007-dbt-lineage/             pointer notes only (history kept)
```

## Docker footprint

None: the three IRIS images are already local, and dbt runs outside Docker. No new image, volume or build.

## Complexity Tracking

| Item | Why needed | Simpler option rejected because |
|---|---|---|
| Catalog v8 | The loader must create the same relation type that dbt builds, or part A and part B drift from reality | Keeping a table makes the committed artifacts say `view` while IRIS says `BASE TABLE`: the part A check fails by design |
| A part A type check | It is the only guard that ties the artifact's types to IRIS | Relying on part B alone leaves the 9 cells unguarded |
