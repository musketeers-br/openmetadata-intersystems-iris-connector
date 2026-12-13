# Implementation Plan: Release and upstream

**Branch**: `009-release-upstream` (from `main` at `23fba07`, which has specs 000–008) | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/009-release-upstream/spec.md`

## Summary

Make the repository publishable and the upstream pull request openable, with three small offline checks that keep
both honest, a branch contract for Henrique Dias, and a short list of human steps with dates.

- **Public repository** (US1): finish the README (no "stub" text, licences, install, demo, limitations, how to
  report), scrub the one document that depends on an undecided support channel, and add two offline checks:
  public text (secrets, personal paths, status text, private-correspondence and undecided-channel statements) and
  licences (R2, R3).
- **Upstream branch** (US2): `contracts/om-branch.md` is the whole specification of `make om-branch`:
  inputs, outputs, contents, exit codes, determinism, the checks it runs on its own result. Henrique builds it
  against that contract (R1).
- **Upstream PR package** (US3): four short documents under `docs/release/` (pre-open checklist, PR description,
  maintenance routine, listing) so the user opens the pull request from evidence, not memory (R4, R5, R6).
- **Gap report** (US4): extend the existing gap-link check to the README, the help panel and the release
  documents, and add the "limitation wording needs a gap link" rule; decide GAP-006 with the reviewer (R7).
- **Open Exchange** (US5): a listing checklist and the listing text in `docs/release/`, passing the same checks
  (R8). Submission and approval are the user's.
- **Follow-ups** (US6): the demo token comes from the environment (in); the TLS helper's `hosts` parameter stays
  out (R9).

No change to the connector, the schema, the overlay or the images.

## Technical Context

**Language/Version**: Python 3.11 (offline checks, run with `.om/env` or any 3.11), Markdown, POSIX shell and GNU make.

**Primary Dependencies**: none new. pytest and `git ls-files` for the checks; OpenMetadata's own tooling for
the branch checks (`make py_format_check`, `mvn spotless:check`, UI lint in a Node container, generated-file
freshness), as run by `make om-branch`.

**Storage**: N/A.

**Testing**: offline pytest in `fixtures/` (runs in every CI cell, no IRIS needed): `test_public_text.py`,
`test_licences.py`, and an extended `test_docs_links.py`. The branch contract is tested by Henrique's build
(contract checklist, quickstart Q3).

**Target Platform**: macOS or Linux with Docker; GitHub Actions for CI.

**Project Type**: release engineering for a connector overlay (documents, checks, a build contract).

**Performance Goals**: the offline checks add under 5 s to a CI cell; `make om-branch` has one target: a dry
run on current main by 2026-12-09, so the review checkpoint has a branch to look at.

**Constraints**:
- no reference to private correspondence, no statement that depends on an undecided support channel;
- no secrets, tokens, personal paths or AI attribution in any tracked file;
- the branch contains no driver code and the driver entering only through the optional `iris` plugin entry, never as a core dependency;
- every limitation named has a gap entry;
- no new images, no uncached full rebuild.

**Scale/Scope**: 3 offline checks (2 new files, 1 extended), 4 documents under `docs/release/`, 1 README
rewrite, 3 demo workflow files, 1 scrubbed document, 1 contract for Henrique, human-only tasks listed in the owner table of tasks.md.

## Constitution Check

Constitution v1.2.2.

| Gate | Plan | Status |
|---|---|---|
| I. Framework First | The branch is built by the existing overlay workflow; no OpenMetadata file is patched for this spec | ✅ |
| II. Official Driver Only | The driver enters the branch only through the optional `iris` plugin entry, never as a core dependency, and the branch carries no driver code (FR-008, contract) | ✅ |
| III. IRIS Fidelity | Unchanged; docs keep stating Namespace → Database | ✅ |
| IV. Least Privilege | The README and listing give the least-privilege grants already in the docs | ✅ |
| V. Nothing Silent | The extended gap check makes every named limitation link an entry; hidden entries keep a written reason; GAP-006 gets a decision | ✅ |
| VI. Tested on the Matrix | The new checks are offline and run in every cell; no behavior changes, so no new matrix cell | ✅ |
| VII. Upstream-Ready | The whole spec: OpenMetadata's guides, `REVIEW.md`, a test per change, a screen recording, formatting and generated-file checks on the produced branch | ✅ |
| VIII. English Artifacts | ✅ | ✅ |
| Licensing | A check enforces the licence layout; the branch keeps OpenMetadata's headers on every overlay Python file | ✅ |
| Workflow: no AI attribution | The branch contract and the checklist forbid it; a check scans tracked text for the trailer patterns | ✅ |

**Post-design re-check**: unchanged. No new ADR: the choices are release procedure, recorded in
research.md (R1–R11). ADR-0014 gains a pointer to the branch contract when the spec is implemented.

## Project Structure

### Documentation (this feature)

```text
specs/009-release-upstream/
├── plan.md               # this file
├── research.md           # R1 branch contract, R2 public-text check, R3 licence check, R4 pre-open checklist,
│                         #   R5 PR text, R6 maintenance routine, R7 gap check, R8 listing, R9 follow-ups,
│                         #   R10 OpenMetadata docs location and guide versions, R11 schedule and risks
├── data-model.md         # release documents, check rules, gap entry fields, checklist items
├── quickstart.md         # Q1–Q6
├── contracts/
│   ├── om-branch.md      # the contract Henrique builds against
│   └── checks.md         # what each offline check enforces and how it fails
├── checklists/requirements.md
└── tasks.md              # /speckit-tasks
```

### Source code

```text
# Dev-repository files only; no overlay or patch changes
README.md                                   # rewritten (US1)
docs/release/pre-open-checklist.md          # new: evidence per item (US3)
docs/release/pr-description.md              # new: the upstream pull request text, from the checklist (US3)
docs/release/maintenance.md                 # new: watch routine and nudge text (US3)
docs/release/open-exchange.md               # new: listing checklist and the listing text (US5)
docs/upstream/README.md                     # scrubbed: optional inventory, no channel statements (US4)
docs/connector/iris/index.md                # + GAP-006 row if the reviewer wants it (US4)
demo/workflows/{metadata,profiler,dbt}.yaml # token from the environment (US6)
demo/README.md                              # one step: export the token variable (US6)
fixtures/iris/test_public_text.py           # new, offline (US1)
fixtures/iris/test_licences.py              # new, offline (US1)
fixtures/iris/test_docs_links.py            # extended scope and wording rule (US4)
GAP-REPORT.md                               # GAP-019 re-check result; GAP-006 decision (US4)
Makefile                                    # `om-branch` target is Henrique's; nothing else changes
.github/workflows/iris-matrix.yml           # no new step: the checks sit under `pytest fixtures`
```

**Structure Decision**:

- **Documents for the pull request live in `docs/release/`**, in the public repository, so the checks cover them
  and the user edits text rather than assembling it on the day.
- **The two new checks are plain pytest files in `fixtures/`**, like `test_repo_rules.py`: they already run in
  every cell, so there is no new CI step and no new tool.
- **`make om-branch` has one owner (Henrique)**; the plan only fixes its contract and gives him a task and a date.

## Docker Footprint

| Item | Change | Size |
|---|---|---|
| Images, new | **none** | 0 |
| Images, rebuilt | **none**. No task needs `make om-image` again, and no demo image changes (the token change is in tracked YAML only) | 0 |
| Images used, existing | `node:22-bookworm` (UI codegen, lint) and the Maven image (spotless) are already on disk; `make om-branch` reuses them | 0 |
| Containers | none kept | 0 |
| Volumes | none created | 0 |
| Disk outside Docker | **`make om-branch` needs a second OpenMetadata tree**: a shallow clone of the chosen base (about 1.2 GB) plus, for the UI codegen and lint, a Node dependency install and the generated files (the work directory measured about 3.5 GB). The contract lets it reuse `.om/`'s `node_modules` when the lock files are equal, says to build in a directory outside `.om/` so `make om-import` is never disturbed, and **checks 5 GB of free space first (exit code 6)** | about 3.5 GB of work directory (measured), plus about 3 GB of Docker images the first time; deletable after the branch is pushed. A full run measured 10 GiB free -> 6.9 GiB free |
| Compose files | none | — |
| `.dockerignore` | unchanged | — |
| No-cache rebuilds | none | — |

## Complexity Tracking

No constitution violations to justify.
