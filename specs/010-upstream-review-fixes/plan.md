# Implementation Plan: Upstream review fixes

**Branch**: `010-upstream-review-fixes` (from `origin/main` at `aeeaa86`) | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/010-upstream-review-fixes/spec.md`

## Summary

Answer the three review findings with changes that live in the overlay, then rebuild the upstream branch.

- **Records** (finding 1 and 2): six short records in OpenMetadata's `docs/decisions/` format, written in `.om/`
  and exported as `overlay/docs/decisions/<date>-<slug>.md`; one comment next to the `iris` entry of
  `ingestion/setup.py` (patch) cites the driver record (research R1, R2; [data-model.md](data-model.md)).
- **Citations** (finding 2): a code-only rewrite of every comment, docstring and cited string in the connector, its
  tests and its test data, proved by the unchanged unit tests plus a syntax-tree comparison, and held in place by
  a new offline check (R3, R4).
- **Converter** (finding 3): delete `IrisConnectionClassConverter.java`, register a nested entry, and prove the
  masking with the base's own coverage test, including a negative control (R5).
- **Rebuild and reply** (US4): update the `om-branch` contract and the PR documents, run `make om-branch`, save the
  report, write the reply text; the user force-pushes and answers (R6).
- **Self-review** (US5): the final diff against `REVIEW.md` (R7).

No behavior of the connector changes, and nothing is added to what the driver or dialect do.

## Technical Context

**Language/Version**: Python 3.11 (connector, checks), Java 21 (server, in the existing Maven container),
Markdown (records), POSIX shell and GNU make.

**Primary Dependencies**: none new. OpenMetadata `2.1.1` as the development base (it already has
`NestedConfigClassConverter` and its coverage test); `main` at a recorded commit as the upstream base.

**Storage**: N/A.

**Testing**: the connector's unit tests (236 on the branch); `NestedSecretConverterCoverageTest` (2 tests, Maven
container); one new offline check in `fixtures/iris/`; `make docs-check`; `pytest fixtures`; `make om-branch`
(exit 0, with the Java and Python format checks and the Python guard).

**Target Platform**: macOS or Linux with Docker; GitHub Actions for the project's own CI.

**Project Type**: connector overlay, build contract and release documents.

**Performance Goals**: one rebuild (`make om-branch`, about 6 minutes in run 3) and one Maven test run.

**Constraints**:
- no behavior change (unit tests unchanged and green);
- every OpenMetadata file is edited in `.om/` and exported; the `.om-upstream` work directory is never edited;
- no citation of this repository's records, specs or gap ids in anything the branch adds;
- no vendored driver, no workaround for an IRIS limitation, no AI attribution, no private correspondence;
- records are short, self-contained, in English and in OpenMetadata's format.

**Scale/Scope**: 6 new records, 1 patch line, about 8 source files and 24 test or data files with comment edits,
1 Java file deleted, 1 patch rewritten, 1 new offline check, 1 contract edit, 2 release documents edited, 1 reply
text, 1 run report.

## Constitution Check

Constitution v1.2.2 read on 2026-12-17; the implementer re-reads the file at the start in case an amendment landed.

| Gate | Plan | Status |
|---|---|---|
| I. Framework First | The server uses the framework's nested-converter registration instead of a private class (finding 3 is this principle) | ✅ |
| II. Official Driver Only | The driver record states: never a core dependency, never vendored, optional extra | ✅ |
| III. IRIS Fidelity | The Namespace and type-table records state the identity and type rules the code already follows | ✅ |
| IV. Least Privilege | The warning record states that a missing grant is a warning, never a prerequisite | ✅ |
| V. Nothing Silent | The dialect record states the one narrow exception (state preset) with its conditions and the public gap URL; no other workaround is added | ✅ |
| VI. Tested on the Matrix | No behavior change; unit tests unchanged; the offline check runs in every cell; the Java coverage test is the guard for the converter | ✅ |
| VII. Upstream-Ready | The change answers a review on the upstream PR and follows OpenMetadata's record format | ✅ |
| VIII. English Artifacts | ✅ | ✅ |
| Licensing | New records carry no licence header requirement; added Python files keep OpenMetadata's header; the driver stays out of the core | ✅ |
| Workflow | `make om-export` before every commit; no AI attribution | ✅ |

**Post-design re-check**: unchanged. No new ADR in this repository: the records are written for OpenMetadata's tree,
and the repository's own ADRs stay as they are (they are the sources, not edited here).

## Project Structure

### Documentation (this feature)

```text
specs/010-upstream-review-fixes/
├── plan.md
├── research.md        # R1 where and how, R2 the driver record, R3 citation rewrite, R4 the check and the proof,
│                      #   R5 the converter and its guard, R6 rebuild and reply, R7 self-review, R8 schedule and risks
├── data-model.md      # the six records, the forbidden tokens, the ten cited strings
├── checklists/requirements.md
└── tasks.md
```

### Source code

```text
# OpenMetadata tree (edited in .om/, exported to overlay/ and patches/)
overlay/docs/decisions/<date>-<slug>.md                                 # 6 new records
patches/ingestion__setup.py.patch                                       # + one comment citing the driver record
overlay/ingestion/src/metadata/ingestion/source/database/iris/*.py      # comments, docstrings, 1 literal (types.py)
overlay/ingestion/tests/unit/topology/database/test_iris*.py            # comments, docstrings, 2 literals
overlay/ingestion/tests/integration/iris/**                             # comments, docstrings, 7 literals in data/seed.py
overlay/openmetadata-service/.../secrets/converter/IrisConnectionClassConverter.java   # DELETED
patches/openmetadata-service__...__ClassConverterFactory.java.patch     # nested entry instead of the converter line

# Dev-repository files
fixtures/iris/test_upstream_citations.py                                # new, offline (R4)
docs/connector/iris/index.md                                            # regenerated type table (make docs-types)
specs/009-release-upstream/contracts/om-branch.md                       # contents table, "never in the branch" list
docs/release/pr-description.md, docs/release/pre-open-checklist.md      # match the new state
docs/release/om-branch/report-4.md                                      # the new run
docs/release/review-reply-1.md                                          # the reply text
```

**Structure Decision**:

- **Records live in the overlay as new OpenMetadata files**, so `make om-branch` carries them without a new mechanism;
  check 1 derives its expected paths from `overlay/`, so the new paths and the missing Java file need no script change.
- **The citation check sits in `fixtures/`** like the other offline checks and runs in every CI cell; it needs no
  OpenMetadata tree.
- **The Java change is one patch rewrite and one deleted overlay file**; nothing else in the server changes.

## Docker Footprint

| Item | Change | Size |
|---|---|---|
| Images, new | **none** | 0 |
| Images, rebuilt | **none**; `make om-image` is not needed (no behavior change; the demo images stay as they are) | 0 |
| Images used | the Maven image and its named volume (Java test and format check), the Node image (`make om-branch`): all already on disk | 0 |
| Disk outside Docker | the second OpenMetadata tree of `make om-branch` (about 3 GB, exists from run 3 if kept); `make om-branch` stops below 4 GB free (exit code 6) | up to ~3.2 GB |
| Containers, volumes | none kept | 0 |
| No-cache rebuilds | none | — |

## Complexity Tracking

No constitution violations to justify.
