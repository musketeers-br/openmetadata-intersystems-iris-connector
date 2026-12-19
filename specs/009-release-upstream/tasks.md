---

description: "Task list for the release and upstream spec"
---

# Tasks: Release and upstream

**Input**: Design documents from `/specs/009-release-upstream/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/om-branch.md, contracts/checks.md, quickstart.md

**Tests**: REQUIRED (Constitution VI). The new offline checks are the tests: `test_public_text.py`, `test_licences.py` and the extended `test_docs_links.py`. The branch contract is tested by its acceptance checklist.

**Organization**: grouped by user story. Every task names its owner in parentheses:

- **(IMPL)**: the implementer, in the worktree `../oic-009`.
- **(HENRIQUE)**: Henrique Dias.
- **(USER)**: only the user can do it (publishing, accounts, outside channels).

Work happens in this repository only. Nothing here edits `overlay/`, `patches/`, the images or the planning repository. Run `make om-export` before any commit that touches OpenMetadata files (none is expected). No AI attribution in commits, pull requests or issues.

## Format: `[ID] [P?] [Story] (Owner) date: description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- Dates are the latest day for the task; they come from plan R11.

## Constraints that apply to every task

- Never cite, summarize or refer to private correspondence, and never state anything that depends on a support channel that is not decided.
- No tokens, secrets or personal paths in any file. Demo credentials already fixed in the repository are throwaway and stay on the checks' reviewed list.
- No new image, no `make om-image` rebuild, no no-cache build. The only extra disk is the second OpenMetadata tree of `make om-branch` (Docker Footprint).
- A reviewed exception in any check needs a `(file, rule, reason)` entry.

---

## Phase 1: Setup

- [X] T001 (HENRIQUE) 2026-12-04: Read `specs/009-release-upstream/contracts/om-branch.md` and answer in `specs/009-release-upstream/research.md` under R1: the base to use by default (recommended: current OpenMetadata `main`, recorded by commit), whether the exit codes and the contents table work for him, and the date he can deliver the dry run (needed by 2026-12-09). Change the contract file only for agreed edits.
- [X] T002 [P] (IMPL) 2026-12-05: Record in `specs/009-release-upstream/research.md` (R10) the commit and date of OpenMetadata's `CONTRIBUTING.md`, `DEVELOPER.md`, `REVIEW.md` and the connector standards under `skills/` read at the base. Fetch only those files with a sparse, blob-less shallow clone of `open-metadata/OpenMetadata` into a scratch directory outside the repository (about 20 MB, not a full clone); delete the scratch directory afterwards. Also write down what the files say about where connector user documentation goes (the open question of R10) and state the recommendation again with the evidence.

**Checkpoint**: Henrique has the contract and a date; the guides' versions are recorded.

---

## Phase 2: Foundational (blocks the checks)

- [X] T003 (IMPL) 2026-12-05: Scrub `docs/upstream/README.md` so no statement depends on a support channel: remove the channel descriptions and mailbox names from "Channels", change the status table's "Channel" and "When" columns for reports A–C to "the user decides", and keep the entries, the reproductions and `docs/upstream/gap_repros.py`. Reword the introduction as an optional inventory ("reports that could be made"; nothing is planned; nothing has been sent). Keep the OpenMetadata and dbt-iris sections factual (public trackers, what the issue would say). Accept: no mention of the channel name, a support contract or a mailbox remains (the check of T005 will enforce it).

**Checkpoint**: nothing in the tracked docs depends on an undecided channel.

---

## Phase 3: User Story 1 - A stranger can find, trust and run the project (Priority: P1) 🎯 MVP

**Goal**: a public-ready repository: finished README, public-text and licence checks green.

**Independent Test**: quickstart Q1 and Q2.

- [X] T004 [US1] (IMPL) 2026-12-05: List what already exists before writing the checks. In `specs/009-release-upstream/research.md` (R2 and R3), record what `fixtures/iris/test_repo_rules.py`, `fixtures/iris/test_gap_report.py` and the other tests under `fixtures/iris/` already assert (self-contained documents rule, licence or header rules if any), and where `.github/workflows/iris-matrix.yml` runs `pytest fixtures`. Accept: each rule in `contracts/checks.md` is marked "new" or "already covered by <test>".
- [X] T005 [P] [US1] (IMPL) 2026-12-08: Write `fixtures/iris/test_public_text.py` per `contracts/checks.md`: every tracked file from `git ls-files` (decision of 2026-12-03), skipping `.specify/`, binary files and itself; rules for secrets (JWT-shaped strings, private-key blocks, cloud-key prefixes), personal paths, status text (README, `docs/`, `demo/`), correspondence and undecided-channel wording (a narrow word list, no generic words, built from split strings, so the file does not match itself) and AI-attribution trailer patterns. Failure messages name file, line and rule. Put the demo's throwaway credentials on a reviewed allow-list per file with a reason. Run it; fix real findings in the files; keep each exception reviewed. Accept: it passes on the branch, and fails when a scratch line with a personal path is added (then revert).
- [X] T006 [P] [US1] (IMPL) 2026-12-08: Write `fixtures/iris/test_licences.py` per `contracts/checks.md`, adding only what T004 found missing: root `LICENSE` is Apache-2.0; `overlay/ingestion/LICENSE` equals the Collate Community License 1.0 text; every Python file under `overlay/ingestion/` carries OpenMetadata's header; no tracked driver or dialect source or vendored wheel; the driver is named in packaging patches only inside the `iris` extra. Accept: it passes, and fails when a header is removed in a scratch copy (then revert).
- [X] T007 [US1] (IMPL) 2026-12-08: Rewrite `README.md` as the public front page (FR-001). Remove the "work in progress" and "stub" status text. Sections: what the connector is and the OpenMetadata version it targets (2.1.1); features by spec in one short list; install (the `iris` extra as `pip install "openmetadata-ingestion[iris]"`, with the extra's separate terms stated); the licences (repository root, the part under OpenMetadata's licence, the driver extra); the demo (`make demo-up`, link to `demo/README.md`) and the docs (`docs/connector/iris/`); the limitations (link to `GAP-REPORT.md`, and each limitation named links its entry); the least-privilege logins; how to report a problem (the repository's issue tracker); the developer workflow (keep the existing `om-import` text); an "Upstream" section that will hold the pull request link (filled by T038). Keep the existing plaintext/TLS warning only if it is still true after spec 008. Accept: quickstart Q2 questions are all answered by the README alone; the checks of T005 and T008 pass.
- [X] T008 [US1] (IMPL) 2026-12-08: Run `pytest fixtures` offline (no IRIS) and `make docs-check`; confirm the new tests run in CI without a workflow change (`pytest fixtures` is already in `.github/workflows/iris-matrix.yml`); record the result in `specs/009-release-upstream/research.md` R2. Accept: green, and the added time is under 5 s.
- [ ] T009 [US1] (USER) 2026-12-10: Have someone who has not seen the project read only the README and answer the six questions of quickstart Q2 (what, version, licence, install, demo, limitations) within 10 minutes (SC-001); send the gaps to the implementer.
- [X] T010 [US1] (USER) 2026-12-12: Make the GitHub repository public (after T008 and T009), set its description and topics, and enable its issue tracker (the README names it as the place to report problems). Evidence 2026-12-13: repository public, description set, issue tracker enabled, topics set (connector, data-catalog, data-governance, intersystems-iris, iris, metadata, openmetadata); checked with `gh repo view`.

**Checkpoint**: US1 is independently testable; the repository can go public.

---

## Phase 4: User Story 2 - An upstream-ready branch can be built from the overlay (Priority: P1)

**Goal**: `make om-branch` exists and its output matches the contract.

**Independent Test**: quickstart Q3.

- [X] T011 [US2] (HENRIQUE) 2026-12-09: Build `make om-branch` against `specs/009-release-upstream/contracts/om-branch.md` (inputs, outputs, contents, exit codes, checks on its own result, determinism, disk rules including the free-space check with exit code 6). Add the Makefile target and its script. Run the contract's acceptance checklist on current OpenMetadata `main`: twice with an equal tree id, the diff-paths check, a deliberately failing patch (exit 2), an unreachable base (exit 3), `.om/` untouched. Attach the two reports to the pre-open checklist (T014) as evidence. Do not push.
- [X] T012 [US2] (IMPL) 2026-12-10: Review Henrique's result: read both `om-branch-report.md` files and confirm the diff paths equal the contents table, the checks ran, and the commit message carries no trailers. Record the result and the base commit in `specs/009-release-upstream/research.md` R1. If the produced branch fails a check, name the failing check and send it back to Henrique; do not edit the branch by hand.
- [X] T013 [P] [US2] (IMPL) 2026-12-10: Add a pointer to `contracts/om-branch.md` and the `make om-branch` usage in `docs/adr/0014-repository-topology.md` and in the developer section of `README.md`. Accept: the public-text and licence checks stay green.

**Checkpoint**: a branch can be built and its checks are recorded.

---

## Phase 5: User Story 3 - The upstream pull request is ready to open and stays alive (Priority: P1)

**Goal**: the user opens the pull request from evidence and keeps it alive.

**Independent Test**: quickstart Q4.

- [X] T014 [US3] (IMPL) 2026-12-08: Write `docs/release/pre-open-checklist.md` from research R4 and `data-model.md`: the ten items, each with owner, date and an evidence link (empty until done). Fill every link that already exists (tests, licence check, gap check, the demo recording) and leave the rest open with its owner.
- [X] T015 [US3] (IMPL) 2026-12-08: Write `docs/release/pr-description.md` from the checklist (research R5): what it adds by spec, how it was tested (tracks and cells), supported versions, the optional extra and its separate terms, known limitations with absolute links to the public repository's `GAP-REPORT.md` entries, the demo and recording, the reference to issue #21743, and a line about CI not being enabled for first-time contributors if that is the case. Accept: the public-text check passes on it and every limitation line has a gap link.
- [X] T016 [P] [US3] (IMPL) 2026-12-08: Write `docs/release/maintenance.md` (research R6): owner the user (Henrique as backup), check every 7 days and within 2 days of a CI or review notification, post an update or a nudge before 14 days of silence, the 37-day stale limit as the hard stop, every requested change made in the overlay and the branch rebuilt with `make om-branch`, a request that would put a workaround for a gap or conflict with the constitution raised with the user instead of accepted, and a nudge template. Accept: the public-text check passes.
- [ ] T017 [US3] (USER) 2026-12-11: Walk `docs/release/pre-open-checklist.md` at the review checkpoint with the implementer and Henrique. Tick the items that have evidence; give each open item an owner and a date.
- [ ] T018 [US3] (USER) 2026-12-12: Post the announcement in OpenMetadata's contributor Slack channel that the connector pull request is coming (issue #21743), and ask where the connector's user documentation should go (research R10). Record the answer in `specs/009-release-upstream/research.md` R10.
- [X] T019 [US3] (USER) 2026-12-14 (opened 2026-12-17 as a Draft, [#40929](https://github.com/open-metadata/OpenMetadata/pull/40929)): Open the upstream pull request against OpenMetadata's main repository from the branch produced by `make om-branch`, with the text of `docs/release/pr-description.md` and the reference to issue #21743; open the issue first if the maintainers want one. Do not open it before T017 and T018.
- [ ] T020 [US3] (USER) 2026-12-18: Keep the pull request alive per `docs/release/maintenance.md` until it is merged or closed by maintainers (recurring: every 7 days; nudge before 14 days of silence). Every change a reviewer asks for is made in the overlay and the branch rebuilt.
- [X] T021 [US3] (IMPL) 2026-12-17 (README "Upstream" and the checklist now link #40929; the per-review-change part is ongoing, see T020) on request, after T019: When the pull request number is known, replace the placeholder in the README's "Upstream" section and in `docs/release/pre-open-checklist.md` with the link; for each change a reviewer requests, make it in the overlay (with its test) and tell Henrique or the user to rebuild the branch.

- [ ] T039 [US3] (IMPL) 2026-12-13: Prepare the connector page for OpenMetadata's documentation (FR-018), after T018 records where and in which format the maintainers want it. Make an export of `docs/connector/iris/index.md` and `yaml.md` in that format into `docs/release/openmetadata-docs/` (a copy, regenerated, not a second source), with every limitation link made absolute to the public repository's `GAP-REPORT.md`. If the maintainers say the page belongs in the code pull request, add it to the contract's contents table instead and tell Henrique. Accept: the public-text and gap checks pass on the copy.
- [ ] T040 [US3] (USER) 2026-12-16: Open the companion documentation pull request in the place and format the maintainers named, referencing the code pull request (T019); the code pull request carries only the help panel (decision 2 of 2026-12-03). Keep it alive with the same routine as the code pull request.

**Checkpoint**: the pull request is open with its evidence and a maintenance routine, and the documentation companion is prepared.

---

## Phase 6: User Story 4 - Every limitation has a gap entry (Priority: P1)

**Goal**: no limitation without an entry; entries current.

**Independent Test**: quickstart Q1 and Q5.

- [X] T022 [US4] (IMPL) 2026-12-05: In `specs/009-release-upstream/research.md` (R7), record what `fixtures/iris/test_docs_links.py` and `fixtures/iris/test_gap_report.py` assert today (the scanned folder, the existence and coverage rules, `HIDDEN_FROM_USERS` and its reasons, the entry format), and list the lines in the README, the help panel and `docs/` that use the words of the wording rule (limitation, known issue, not supported, no effect, workaround).
- [X] T023 [US4] (IMPL) 2026-12-08: Extend `fixtures/iris/test_docs_links.py` per `contracts/checks.md`: scan `README.md`, the help panel, `docs/release/*.md` and `docs/upstream/README.md` as well as `docs/connector/iris/*.md`; add the wording rule with a reviewed allow-list; tune the word list on the T022 findings so it starts green. Accept: it passes, and fails on a scratch line that says "not supported" without a gap link (then revert).
- [X] T024 [US4] (USER) 2026-12-08 (decided 2026-12-03: "a docs row"): Decide GAP-006 (stray `print` in the dialect): keep it on the hidden list with its written reason (`HIDDEN_FROM_USERS`), or give it a docs row ("one extra line per column in ingestion logs"). The recommendation is the docs row.
- [X] T025 [US4] (IMPL) 2026-12-09: Apply the T024 decision: add the docs row in `docs/connector/iris/index.md` and remove GAP-006 from `HIDDEN_FROM_USERS`, or keep it and rewrite its reason in the test; keep `GAP-REPORT.md` consistent. Accept: the gap check passes.
- [X] T026 [P] [US4] (HENRIQUE) 2026-12-08 (answer: 2026-12-10, recorded in R1): Confirm the date for the re-check of GAP-019 on OpenMetadata's current main (it must be before the issue or pull request is opened, and after the base commit is chosen in T001).
- [X] T027 [US4] (IMPL) 2026-12-10: Re-check GAP-019 on the date from T026: run the entry's reproduction on the tracks in use, and read the regex test validators in OpenMetadata's current main (a sparse, blob-less shallow fetch of the validators' folder only, deleted afterwards) to see whether an error still falls back to `LIKE`. Record the commit and the date in `GAP-REPORT.md` GAP-019 and in `docs/upstream/README.md` section D, and update the connector docs if the result changed anything.
- [X] T028 [US4] (IMPL) 2026-12-10: Rerun the gap reproductions before the checkpoint: `docs/upstream/gap_repros.py` and the `Reproduction` blocks of the entries, on the tracks in use, using the existing IRIS images and the fixtures target (one container at a time: `make iris-up`, `make iris-seed`; stop the container with `make iris-down` afterwards; no pull of new images unless a tag moved). Update the "IRIS tracks checked on" line and any entry whose result changed; for an entry that cannot be rerun, keep or write the reason (FR-015). Accept: `pytest fixtures` stays green.
- [ ] T029 [P] [US4] (USER, optional) none dependent: Decide whether to send any of the reports in `docs/upstream/README.md` (to IRIS, the dialect, OpenMetadata or dbt-iris), and through which channel. Nothing in this spec waits for it. If one is sent, replace "not raised yet" with the link in `GAP-REPORT.md`.

**Checkpoint**: the gap report matches the docs in both directions and its entries are current.

---

## Phase 7: User Story 5 - The Open Exchange listing is ready to submit (Priority: P2)

**Goal**: a complete listing the user can paste.

**Independent Test**: quickstart Q4, the listing items.

- [X] T030 [US5] (IMPL) 2026-12-08: Write `docs/release/open-exchange.md` (research R8): the checklist (name, short and long description, supported IRIS and OpenMetadata versions, install steps with the optional extra and its terms, licence, repository, docs and demo links, the recording, least-privilege grants, known limitations by gap link, where to report a problem) and the listing text for each item, from technical facts only. State in the file that the user checks the field names against the submission form. Accept: the public-text and gap checks pass on it.
- [X] T031 [US5] (USER) 2026-12-17: Check the listing's fields against Open Exchange's submission form, adjust `docs/release/open-exchange.md` if needed, and submit it (after T010, when the repository is public). Approval is external.
- [ ] T032 [US5] (USER) when a review answers: If the listing needs changes, update `docs/release/open-exchange.md` and the README together so they never disagree; record the approval date in the file when it happens.

**Checkpoint**: the listing is submitted; approval is outside our control.

---

## Phase 8: User Story 6 - Known follow-ups from the demo are decided (Priority: P3)

**Goal**: the token follow-up done, the helper follow-up recorded as out.

**Independent Test**: quickstart Q6.

- [X] T033 [US6] (IMPL) 2026-12-08: Make the demo read its token from the environment (decision 4 of 2026-12-03: the token follow-up is in; the `hosts` follow-up is out, T034). In `demo/workflows/metadata.yaml`, `profiler.yaml` and `dbt.yaml`, replace the pasted `jwtToken` placeholder with `"${OM_JWT}"` (use the variable name OpenMetadata's loader expands; check it offline in `.om/ingestion/src/metadata/config/common.py` first and write the name you found into the task's note in `research.md` R9). In `demo/README.md`, add the step that exports the variable from the ingestion bot's token, and delete the instruction to paste a token. Check offline that a workflow file loads with the variable set (call the loader from `.om/env/bin/python`; no demo start, no image). Accept: `grep -rn jwtToken demo/workflows` shows only the variable reference, and the public-text check passes.
- [X] T034 [P] [US6] (IMPL) 2026-12-08: Record in `specs/009-release-upstream/research.md` R9 that the `hosts` parameter on `IrisTls` stays out, with its reason, and keep the existing comment in `demo/tls/enable-tls.py` that names it as the demo-only shortcut. No code change.

**Checkpoint**: both follow-ups decided and recorded.

---

## Phase 9: Polish and cross-cutting

- [X] T035 (IMPL) 2026-12-08: With T005, T006, T008, T015, T016, T023, T030 and T033 done, run `pytest fixtures` and `make docs-check` once more on the whole branch; record the result and the list of reviewed exceptions in `specs/009-release-upstream/research.md`. This is the "checks and drafts green" date. T025 (2026-12-09) is not a prerequisite here; the final run after it is in T036.
- [ ] T036 (IMPL) 2026-12-10: Rerun `pytest fixtures` and `make docs-check` once more with T025, T027 and T028 applied (the last green run before the checkpoint), then walk quickstart Q1, Q5 and Q6; fill every evidence link of `docs/release/pre-open-checklist.md` that now exists (including Henrique's reports from T011 and the gap reruns from T028); leave open items with owner and date for the checkpoint.
- [X] T037 (IMPL) 2026-12-10: Check the screen recording: the demo recording from spec 008 is the UI evidence reviewers ask for. Compare the UI it shows with the produced branch's UI registration; if the UI changed, record the difference in the checklist and tell the user to re-record. Done 2026-12-11: no recording exists yet (spec 008 T023); the UI registration is unchanged since 23fba07 (overlay UI, UI and spec patches, `irisConnection.json`; the `patches-upstream/` copy has the same changes), so a recording of the current demo is valid; checklist item 4 stays open (user).
- [X] T041 (USER) 2026-12-04: Create the issue for spec 009 on the "IRIS connector" GitHub Project and keep it in step with the work (constitution, Development Workflow): Spec & plan done now, Implement when work starts, Review at the checkpoint (2026-12-11), Done at delivery (2026-12-18). *Done: issue #10 is on the board, moved to Implement on 2026-12-11; the card still moves to Review and Done with the work.*
- [X] T038 (USER) 2026-12-18 (checked 2026-12-19: repository public with description and topics, README "Upstream" links #40929, listing live with approval pending): Delivery check: the repository is public with a complete README, the pull request is open and linked in the README's "Upstream" section (T021), and the listing is submitted. Record "delivered" with the date in `docs/release/pre-open-checklist.md`.

---

## Dependencies and execution order

- T001 (Henrique) and T002 start at once; T003 needs nothing and unblocks T005's channel rule.
- US1: T004 → T005, T006 (parallel) → T007 → T008 → T009 → T010.
- US2: T011 needs T001; T012 needs T011; T013 can run once the contract is stable.
- US3: T014 needs T005/T006 evidence to link; T015 needs T014 and T023; T016 is independent; T017 needs T014–T016 and T012; T018 can run before T017 (earlier is better); T019 needs T017, T018, T010 and T027; T039 needs T018's answer; T040 needs T019 and T039; T020 follows T019; T021 follows T019.
- US4: T022 → T023 → T024 (decision) → T025; T026 → T027 → T028 (T028 can start after the base date); T029 optional and independent.
- US5: T030 needs T007 and T015 (shared facts); T031 needs T010; T032 follows a review answer.
- US6: T033 and T034 are independent of the other stories.
- Polish: T041 first (it tracks everything else); T035 after the implementer tasks above (not T025, which is later); T036 and T037 after T011, T028; T038 last.

## Parallel opportunities

- Day 1: T001 (Henrique) with T002 and T003 (implementer).
- US1: T005 and T006 together.
- US3: T014 with T016; US6: T033 with T034; US4: T026 (Henrique) with T022 and T023.
- Henrique's T011 runs in parallel with all the implementer work.

## Implementation strategy

- **MVP**: US1 (T004–T010) — a public-ready repository — plus T011 (the branch), because the pull request is the main outward goal and `make om-branch` is the longest pole.
- Order of risk: T011 first (Henrique), then the checks (T005, T006, T023), then the documents (T014–T016, T030), then the follow-ups (T033, T034).
- Commit after each phase checkpoint only when the user asks; no push.
- No task rebuilds images; the only external fetches are the sparse OpenMetadata file fetches of T002 and T027 and the base fetch of `make om-branch`.

## Done when

- [ ] `pytest fixtures` and `make docs-check` green on the branch (T008, T035), with the new checks `test_public_text.py` and `test_licences.py` and the extended `test_docs_links.py` in CI.
- [ ] The README answers the six questions of quickstart Q2 and has no status text; the repository is public (T010).
- [ ] `make om-branch` runs against the contract with two equal tree ids and the report attached (T011, T012).
- [ ] `docs/release/pre-open-checklist.md` has an evidence link or a named owner and date for every item at the checkpoint (T017).
- [ ] Every limitation named in the README, the docs, the help panel and the release documents links a gap entry; GAP-006 decided; GAP-019 re-checked on OpenMetadata's main with commit and date (T025, T027).
- [ ] The pull request is open (about 2026-12-14), linked from the README (T019, T021), and kept alive per the maintenance routine (T020); the documentation companion is prepared and opened where the maintainers said (T039, T040).
- [ ] The Open Exchange listing is submitted (T031); approval is recorded when it happens (T032).
- [ ] The demo token comes from the environment; the `hosts` decision is recorded (T033, T034).
- [ ] The spec's issue on the project board follows the work and ends in Done (T041).

## Owner table

| Owner | Tasks | Count |
|---|---|---|
| (IMPL) | T002, T003, T004, T005, T006, T007, T008, T012, T013, T014, T015, T016, T021, T022, T023, T025, T027, T028, T030, T033, T034, T035, T036, T037, T039 | 25 |
| (HENRIQUE) | T001, T011, T026 | 3 |
| (USER) | T009, T010, T017, T018, T019, T020, T024, T029 (optional), T031, T032, T038, T040, T041 | 13 |
| **Total** | | **41** |

By story: setup 2, foundational 1, US1 7, US2 3, US3 10, US4 8, US5 3, US6 2, polish 5.
