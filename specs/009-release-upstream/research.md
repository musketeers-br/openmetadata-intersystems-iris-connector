# Research: Release and upstream

Decisions for spec 009. Questions marked **Open** need the user's or Henrique's answer; each has a
recommendation. Nothing here cites private correspondence or depends on an undecided support channel.

## R1. The contract for `make om-branch` (Henrique builds it)

- **Decision**: [contracts/om-branch.md](contracts/om-branch.md) is the full specification: inputs (base,
  overlay, patches), outputs (a local branch and a report), contents list, exit codes, determinism, and the
  checks the command runs on its own result. Internals are his.
- **Rationale**: the spec's decision was that he owns the build; a contract lets him start on 2026-12-04 and lets
  us accept the result by checklist.
- **Base**: **Decided 2026-12-04** (Henrique's answer below): OpenMetadata's current `main` at a commit the command
  records, because the upstream pull request must apply to main; the pinned 2.1.1 stays the development base. If
  main breaks an edit, exit code 2 names the file and patch, and the fix is a reviewed copy in `patches-upstream/`.
  The newest release tag is no alternative for the pull request; it only tests the command.
- **Alternatives**: building on 2.1.1 only (the pull request would not apply to main); specifying the internals
  (not ours to plan).
- **Risk**: the schedule. He confirms the date; if it slips past 2026-12-09 the review checkpoint (2026-12-11)
  has no branch to look at. Fallback: the user opens the pull request from a hand-made branch, using the same
  contract list as a checklist.
- **Henrique's answer (T001, 2026-12-04)**. The contract works for me with the edits below; each needs agreement
  before it goes into `contracts/om-branch.md`. The facts were checked by building the command (T011) and running it
  on `main` on 2026-12-04.
  - **Base**: agreed. OpenMetadata `main` at a commit the command records. The newest release tag is not a
    fallback for the pull request: it is `2.1.1-release`, our pin, and it has diverged from `main` (117 commits
    on the tag are not on `main`), so a branch on it does not apply to `main`. The tag stays useful to test the
    command itself, because the patches apply there by construction. Plan: the dry run on the `main` of
    2026-12-08, and a rebuild on the newest `main` on the day the pull request opens. Each report records its base.
  - **Edits that do not apply to `main`**: two do not (checked against `main` 456e505b on 2026-12-02 and e00b7ef
    on 2026-12-04): `ingestion/uv.lock` and `DatabaseServicePureUtils.ts` (`main` added Informix where our edit adds
    IRIS). The other seven patches apply as they are. The branch is never edited by hand (ADR-0014), so the contract
    needs two rules:
    1. `ingestion/uv.lock` is never patched. The command regenerates it with `uv lock` and OpenMetadata's pinned uv.
       uv keeps every pin of the base's lock file and the two driver packages are pinned exactly, so the same base
       gives the same file. A date cut-off (`--exclude-newer`) is not used: uv would write it into the lock file.
    2. Each patch applies with a three-way merge against the pinned version's file, so context that moved does not
       break it. An edit that still conflicts uses a reviewed copy rebased on `main`, kept in this repository as
       `patches-upstream/<same name>.patch`. It cannot live under `patches/`, because `make om-export` replaces
       that folder. The copies are deleted when the pin moves past the base. The copy for
       `DatabaseServicePureUtils.ts` exists (IRIS after Informix, in the file's alphabetical order).
    Exit code 2 then means: a conflict with no upstream copy, or an upstream copy that does not apply either.
  - **Contents table**: it misses the two profiler edits of spec 006 (ADR-0010):
    `ingestion/src/metadata/profiler/orm/functions/median.py` (the IRIS median) and
    `ingestion/src/metadata/profiler/orm/registry.py` (`Iris` in the dialect registry). Without a row, check 1 fails
    on the first run. Proposed row: "Profiler | the two edits under `ingestion/src/metadata/profiler/orm/`".
  - **`ingestion/LICENSE`**: `overlay/ingestion/LICENSE` is a reference copy (`scripts/om-export-always`), the same
    blob as upstream's on 2.1.1 and on `main` today (`4219eda`). The command never copies it. If upstream's text
    ever differs, the report says so.
  - **Generated UI files**: OpenMetadata's pull-request CI regenerates all of them (`json2ts-generate-all.sh -l true`,
    then `yarn parse-schema`) and fails on any difference, so the branch commits the full regeneration, made with
    those scripts and the Node version of the base's `.nvmrc`. Before our edits, the command regenerates on the
    untouched base. If that changes a committed file, our tools differ from CI's (or the base is stale), and the run
    stops at check 3 (exit 4) with the list. On 2026-12-04 the untouched `main` regenerated to its committed files
    (Node 22.23.5; `main` installs the UI with Yarn 4.18.1, pinned in its root `.yarnrc.yml`). The generated files
    carry the current year in their header, so a rebuild in a new year changes them all.
  - **Check 4 and the broad extras**: on `main` (and on 2.1.1), `setup.py` builds the `all`, `all-dev-env` and
    `slim` extras from every plugin except a short list (`airflow`, `db2`, `great-expectations`, and `pymssql` or
    `sklearn` for two of them). So the driver of the `iris` extra also lands in those three extras, and in any
    image built from them. The two drivers under their vendors' own terms that ADR-0003 cites as precedent land
    there today too: `hdbcli` and `teradatasql` are in `all`, `all-dev-env` and `slim`. Only Db2's `ibm-db` is kept
    out, and Db2's connector wraps its driver import in `try/except ImportError`. OpenMetadata's `test`, `types` and
    `test-classification` environments install `all`, so keeping `iris` out the same way would leave OpenMetadata's
    CI without the driver, while our connector stops with the missing-extra message (ADR-0003).
    **Decision (Henrique, 2026-12-04)**: keep it, as for `hdbcli` and `teradatasql`, and say in the pull request
    description where it lands, for the maintainers to decide (ADR-0003). `make om-branch` checks this reading, and
    its report lists the extras that install the driver next to those that install `hdbcli` and `teradatasql`. The
    texts that say "only the `iris` extra" need new wording:
    - contract check 4: "The driver enters only through the `iris` plugin entry of `ingestion/setup.py`, and no
      core dependency changed. The report lists the extras that install it.";
    - FR-008 in `spec.md`, the same phrase in `plan.md` (summary and constitution check) and R4 item 5: "only
      through the optional `iris` plugin entry, never as a core dependency";
    - item 5 of `docs/release/pre-open-checklist.md`: "the driver enters only through the optional `iris` plugin
      entry";
    - `docs/release/pr-description.md`: the driver and dialect enter only through the `iris` extra, are never
      vendored and are not a core dependency; like `hdbcli` and `teradatasql`, they also land in `all`,
      `all-dev-env` and `slim`, which `setup.py` builds from every plugin not on its exclusion lists, and the
      maintainers say whether they want `iris` on those lists instead, as `db2` is.
  - **Inputs**: `overlay/`, `patches/` and `patches-upstream/` are read from the commit (`git archive HEAD`), not
    from the working tree. An ignored `__pycache__` folder sits in `overlay/` today and would otherwise be copied.
  - **Network**: not only for the base. `uv lock` needs the package index, the UI install needs the npm registry,
    and the format tools need their images and plugins on a first run.
  - **Exit codes**: agreed, with exit 2 as above and one more code: 1 for a missing tool or Docker not running,
    with the tool named. Exit 5 also covers uncommitted changes under `patches-upstream/`. On exit 2 the fetched
    base stays as a cache, and no branch or commit is left.
  - **Checks**: agreed, with OpenMetadata's own tools where they run on a developer machine: `make py_format_check`
    (the nox `lint` session), `spotless:check` in the Maven image, the UI's `lint:base`, `pretty:base` and
    `license-header-check` on the touched files, the UI generation on the untouched base, and `make generate` with
    `scripts/check_generated_models.py --check` for the Python models. OpenMetadata's `make unit_ingestion` and
    `make static-checks` install its `test-classification` and `types` profiles, whose `all` extra compiles native
    drivers (`mysqlclient`, through `pydoris`, needs `pkg-config` and the MySQL headers) with the system libraries
    of its CI runners, and takes several GB. So the connector's unit tests (OpenMetadata's pytest settings) and
    basedpyright (its configuration and baseline, on the Python files the branch adds or changes) run in an
    environment synced from the branch's `uv.lock` with the `test` and `typing` groups and the `iris` extra.
    OpenMetadata's CI still runs the full profiles on the pull request. A Java compile of the server stays out
    (disk and time): the branch touches only the converter and its registration, and upstream's CI compiles them.
    The command installs OpenMetadata's pinned uv in the work directory (`OM_UV_EXECUTABLE`) and runs ANTLR through
    this repository's Docker wrapper, as `make om-import` does, so the host needs neither `python3-venv` nor Java.
    On 2026-12-04 basedpyright found 3 errors in `connection.py`, in `_append_tls_section` (spec 008's TLS code): the
    untyped settings-file state makes the file path `str | None` where a `str` is needed. OpenMetadata's CI fails on
    a new error. The fix types the state and narrows the path with a local variable, with no change in behaviour.
    It is a separate change, outside T011, and the dry run needs it.
  - **Disk**: measured on 2026-12-04, the work directory takes 3.4 GB: Git objects 0.3, UI `node_modules` 1.3, the
    Python environment 1.1 (hard links into uv's cache, so stored once), OpenMetadata's tool environments 0.1. A
    first run also pulls about 3 GB of Docker images (Node 1.6, Maven 0.8, a Java runtime for ANTLR 0.5) and fills
    a 0.6 GB Maven volume, which Docker stores outside the checked filesystem on Docker Desktop. Proposal: a 5 GB
    threshold. Under WSL, `df` sees the Linux virtual disk, not the Windows drive that holds it, so there the check
    cannot see the host's free space.
  - **Report**: relative paths only, so it can be attached to the pre-open checklist without tripping the
    personal-path rule.
  - **Date**: the dry run is delivered by **2026-12-08**, one day before the plan's date.
  - **T026**: the GAP-019 re-check is on **2026-12-10** (T027), against the base commit of the dry run. If the
    branch is rebuilt on a newer `main` for the pull request, the read of the validators is repeated that day,
    so the gap entry and the pull request name the same commit.

- **Full run on the user's Mac (2026-12-09)**: `make om-branch` with bash 3.2.57 (macOS's own), base OpenMetadata
  `main` at `bd23b28` (2026-12-09), exit 0 in 9 min 44 s, the 7 checks PASS. Produced commit `2db91af0796c`, tree
  `ea127800da119515084641b1b1575a6f4d9db893`. Disk: 10 GiB free before, 6.9 GiB after (about 3.5 GB of work
  directory, plus about 3 GB of Docker images the first time). This is the evidence for the contract's disk figure
  and for the acceptance checklist; the two reports go to the pre-open checklist (T036) when the pull request that
  adds them (`docs/release/om-branch/`) is merged. Item 2 of the checklist stays open until then.

- **Review of the dry-run reports (T012, 2026-12-11)**: `docs/release/om-branch/` (README, `report-1.md`,
  `report-2.md`), merged in #36. Base `main` at `295c81dc40c70778e3a439d7c9b8eba67a1876f6` (committed
  2026-12-08), this repository at `4bcbc7d`. **Accepted, nothing sent back.**
  - Both runs exited 0 with the same tree `76b7bf455d0ca33122b4d4888c7d64272accb77b`; the commits differ only by
    date (`d335473a217e` and `e4345fc93e79`). The acceptance checklist in the README is all Pass (equal trees,
    exit 2 / 1 / 3 / 6 cases, `.om/` untouched).
  - Check 1 (diff paths equal the contents table): PASS in both, 10 + 34 + 2 + 1 + 2 + 2 + 5 + 20 + 1 + 2 files
    by group, 52 added and 27 edited or deleted.
  - All 7 checks PASS: formats, generated files, the driver only in the `iris` plugin entry (the `all`,
    `all-dev-env`, `iris` and `slim` extras, as `hdbcli` and `teradatasql` are), licence headers on 41 Python files,
    236 unit tests, basedpyright with 0 errors.
  - The commit message is one line, `Add the InterSystems IRIS database connector`: no trailers, no attribution.
  - Two edits do not apply as they are on this base: `ingestion__uv.lock.patch` (regenerated with `uv lock`) and
    `DatabaseServicePureUtils.ts` (the reviewed copy in `patches-upstream/`). Both are as the contract says.
  - Linux (WSL2, bash 5.2) only; the bash 3.2.57 run on macOS is the one recorded above (base `bd23b28`).
  - **Gap found, not a failure**: the 34 test files include no test for the Java `IrisConnectionClassConverter`.
    Item 3 of the pre-open checklist stays "to map: no test found" for T036.
  - **Base commit for the gap re-check and the pull request text: `295c81d`** (the macOS run used `bd23b28`; the
    pull request is rebuilt on the newest `main` the day it opens).

## R2. The public-text check

- **Decision**: one offline pytest file, `fixtures/iris/test_public_text.py`, scanning every tracked text file
  (`git ls-files`, like `test_repo_rules.py`), with four rule groups and a reviewed allow-list that names a
  reason per exception:
  1. secrets: JWT-shaped strings, private-key blocks, cloud-key prefixes; the demo's fixed throwaway credentials
     are on the allow-list, by file;
  2. personal paths: home-directory paths of a person's machine (macOS and Linux);
  3. status text in the README, `docs/` and `demo/`: "work in progress", "this README is a stub", "coming soon";
  4. private-correspondence and undecided-channel wording: a deliberately narrow word list (decision of 2026-12-03):
     the name of the support channel, support mailbox patterns, and phrases that quote or summarize a message,
     call or meeting. It excludes generic words (for example "collaborator"). The list lives in the test file,
     built from split strings so the file does not trip itself; the artifacts of this spec describe the rule
     by category and never quote the phrases.
  A fifth rule scans for the commit-trailer patterns of AI attribution in tracked text, since the documents
  describe commit rules.
- **Rationale**: it is the cheapest check that makes three constraints (no secrets, no correspondence, no
  channel dependence) fail closed. It reuses the pattern already accepted in 001 (a repository-rules test).
- **Scope** (decided 2026-12-03): every tracked file outside `.specify/` and the test itself, with a reviewed
  exception list of `(file, rule, reason)`. Specs are included: they are public.
- **Alternatives**: a pre-commit hook (not enforced in CI); a secret scanner service (new tool, new image).
- **Consequence**: `docs/upstream/README.md` currently describes how reports to the dialect's and engine's
  owners would be sent. It is scrubbed (task): it becomes an optional inventory ("reports that could be
  made") with the channel left to the user, and the check keeps it that way.

- **Result (T008 and T035, 2026-12-03)**: `pytest fixtures` without IRIS (everything except `test_seed.py` and
  `test_cell_login.py`, which need a running container): 66 passed. The five offline files together
  (`test_public_text`, `test_licences`, `test_docs_links`, `test_repo_rules`, `test_gap_report`): 59 passed in
  0.37 s of test time (0.98 s wall, interpreter start included); the three new or extended files add about 0.3 s,
  under the 5 s limit. `make docs-check`: table up to date. No workflow change is needed: the step "Fixture
  tests" of `.github/workflows/iris-matrix.yml` runs `python -m pytest fixtures`.
  - Reviewed exceptions at this date: `test_public_text.py` `EXCEPTIONS`: none (no demo credential matches a rule).
    `test_docs_links.py` `WORDING_ALLOWED`: five lines (the README heading "Limitations", the "Known limitations"
    heading of the docs page, the help panel's Connection Options text, and two lines of the upstream inventory that
    quote a message draft and an IRIS error text), each with its reason in the file. `HIDDEN_FROM_USERS`: GAP-004,
    005, 006, 020 (GAP-006 waits for the decision of T024).
  - The public-text rule `correspondence` leaves out the words "mailbox" and "support contract" that the
    first draft had: the spec artifacts name the rule by those words, and specs are scanned. The rule keeps the
    channel's name, support addresses and phrases that quote or summarize a message, call or meeting.

## R3. The licence check

- **Decision**: `fixtures/iris/test_licences.py`, offline: the root `LICENSE` is Apache-2.0; `overlay/ingestion/LICENSE`
  equals the Collate Community License 1.0 text; every Python file under `overlay/ingestion/` carries
  OpenMetadata's header; no driver or dialect source is tracked (no `intersystems`/`iris` driver directory, no
  vendored wheel); the `iris` extra is the only place the driver is named in packaging patches.
- **Rationale**: it enforces the constitution's licensing rule (FR-003) and ADR-0003 in CI, before OpenMetadata's
  maintainers look at headers.
- **First step of the task**: list what `test_repo_rules.py` and earlier specs already assert, and only add what is
  missing, to avoid duplicates.

- **Findings (T004, 2026-12-03)**: what exists at base 23fba07, and what is new.
  - `fixtures/iris/test_repo_rules.py` asserts two things: connector tests write only to `Scratch` and create no
    users or grants, and no tracked file names the planning repository (self-contained documents). Nothing on
    secrets, personal paths, status text, correspondence, attribution or licences.
  - `fixtures/iris/test_gap_report.py` asserts the format of `GAP-REPORT.md` (headings, labels, ids in sequence,
    components, tracks).
  - `fixtures/iris/test_docs_links.py` asserts the GAP links of `docs/connector/iris/*.md` (R7).
  - The other tests under `fixtures/iris/` cover the seed, the cell's login, the dialect check and the help panel.
  - No test reads `LICENSE`, `overlay/ingestion/LICENSE`, file headers or packaging patches.
  - CI runs `python -m pytest fixtures -q -rs` in the step "Fixture tests" of `.github/workflows/iris-matrix.yml`,
    on every cell, so new files under `fixtures/` run without a workflow change.

  | Rule of `contracts/checks.md` | Status |
  |---|---|
  | secret, personal path, status text, correspondence or channel, attribution | new (`test_public_text.py`) |
  | root licence, ingestion licence, headers, driver, extra | new (`test_licences.py`) |
  | scope (README, help panel, release docs, upstream inventory) and wording | new (extends `test_docs_links.py`) |
  | existence, coverage | already covered by `test_docs_links.py` |
  | self-contained documents (no planning repository name) | already covered by `test_repo_rules.py`; not repeated |

## R4. The pre-open checklist

- **Decision**: `docs/release/pre-open-checklist.md`, one line per item with an evidence link, written so the
  user can tick it on the review checkpoint day (2026-12-11):
  1. OpenMetadata's connector development guide, review guide and `REVIEW.md` re-read at the base commit; the
     versions are recorded (R10).
  2. The produced branch is the checked output of `make om-branch` (report attached), based on a recorded commit.
  3. A test for each change: the connector's unit and integration tests, the schema, the test-connection
     definition, the server converter and the UI registration, each mapped to a test.
  4. UI evidence: the demo's screen recording (re-recorded if the UI changed).
  5. Licences and headers: the licence check green; the driver enters only through the optional `iris` plugin entry, never as a core dependency.
  6. Formatting and generated-file freshness green on the branch.
  7. The project's own CI matrix green on the commit the branch was built from.
  8. Issue #21743 linked; the Slack announcement posted (human).
  9. Every limitation in the description has a gap link; the regular-expression gap re-checked on main (R7).
  10. No private correspondence, no channel dependence, no AI attribution in the description or commits.
- **Rationale**: it turns FR-009 into something testable and puts the evidence in one place.

## R5. The pull request text

- **Decision**: `docs/release/pr-description.md`, written from the checklist: what it adds, scope by user story,
  how it was tested (matrix cells, tracks), supported versions, the optional extra and its separate terms,
  known limitations with gap links (absolute links to the public repository's report, because the report is
  not part of the OpenMetadata tree), the demo and recording, and "CI not yet enabled for first-time
  contributors" if so. The public-text and gap checks run on it.
- **Alternatives**: writing it on the day (risk of an unchecked claim).

## R6. The maintenance routine

- **Decision**: `docs/release/maintenance.md`: owner the user (Henrique as backup); check the pull request
  every 7 days and always within 2 days of a CI or review notification; post an update or a nudge before 14
  days of silence; the stale bot's 37-day limit is the hard stop, never approached. Every requested change is
  made in the overlay and the branch rebuilt with `make om-branch` (FR-013). A nudge template lives in the file.
- **Rationale**: FR-012 as a written routine; the human cadence is the user's, the repository only fixes the rule.

## R7. The gap check, GAP-006 and the regular-expression re-check

- **Decision**: extend `fixtures/iris/test_docs_links.py` (it already checks GAP links in
  `docs/connector/iris/*.md` and the hidden-entry allow-list):
  1. add the README, the help panel, `docs/release/*.md` and `docs/upstream/README.md` to the scanned files;
  2. add the wording rule: a line that says "limitation", "known issue", "not supported", "no effect" or
     "workaround" must contain a gap link or sit on a reviewed allow-list with a reason. The word list is tuned
     on the existing docs in the first task, so the rule starts green and only new text can break it.
- **GAP-006** (stray `print` in the dialect): **Decided 2026-12-03 by the user: a docs row** (T024). Applied in T025: a row in
  the known-limitations table of `docs/connector/iris/index.md` linking GAP-006, and GAP-006 removed from
  `HIDDEN_FROM_USERS`. The recommendation below was followed.
  Earlier text: Recommendation: give it a docs row
  ("one extra line per column in ingestion logs") instead of hiding it. It costs one row, and reviewers read logs.
- **GAP-019 re-check**: before the upstream issue or pull request, run the entry's reproduction on the matrix
  and read OpenMetadata main's regex test validators to see whether the fallback to `LIKE` on an error still
  exists. Record the commit and the date in GAP-019 and in the upstream inventory's section D. Henrique
  confirms the date; the step is a task with that dependency.
- **GAP-019 re-check done (T027, 2026-12-11)**: base `295c81dc40c70778e3a439d7c9b8eba67a1876f6`, read by a sparse,
  blob-less fetch of the two validators. Both `sqlalchemy/columnValuesToMatchRegex.py` and
  `columnValuesToNotMatchRegex.py` still catch `CompileError` and `SQLAlchemyError` and fall back to `LIKE`. The
  reproduction on `latest-em` (2026.1, Build 234U) still gives `SQLCODE -14` (`REGEXP`) and `-359` (`REGEXP_LIKE`).
  Recorded in GAP-019 and in `docs/upstream/README.md` D1.
- **Reproduction rerun done (T028, 2026-12-11)**: `docs/upstream/gap_repros.py` and the GAP-019 reproduction on
  `latest-em` (2026.1, Build 234U), `latest-cd` (2026.3, Build 212U) and `latest-preview` (2027.1.0L, Build 152U),
  one container at a time. Every entry behaved as written: GAP-020 does not reproduce on 2026.1 and reproduces
  (`SQLCODE -378`) on the other two. `latest-preview` is no longer the image of `latest-cd`; the paragraph in
  GAP-REPORT says so.
- **Recording check done (T037, 2026-12-11)**: no recording exists yet (spec 008 T023). The UI registration is
  unchanged since `23fba07`, and the `patches-upstream/` copy carries the same changes as `patches/`, so a
  recording of the current demo is valid evidence for checklist item 4, which stays open with the user.
- **Reproduction currency (FR-015)**: the gap entries are rerun with `docs/upstream/gap_repros.py` on the tracks
  in use before the checkpoint; entries that cannot be rerun already say why.

- **Findings (T022, 2026-12-03)**: what `test_docs_links.py` asserts at base 23fba07.
  - Scanned folder: `docs/connector/iris/*.md` only. Links are matched with `(\S*GAP-REPORT.md#gap-NNN`.
  - Existence: a linked GAP must be an entry of `GAP-REPORT.md`. Coverage: every entry must be linked or be in
    `HIDDEN_FROM_USERS`, with a non-empty reason, naming only existing entries. Entry format is in
    `test_gap_report.py`.
  - `HIDDEN_FROM_USERS`: GAP-004 and GAP-005 (dialect state the connector presets, ADR-0015), GAP-006 (stray
    print in the dialect, "debatable"), GAP-020 (compiled around, no user-visible effect).
  - Lines with the words of the wording rule (before the rule exists), outside `GAP-REPORT.md`:

    | File | Line | Words | Gap link on the line |
    |---|---|---|---|
    | `README.md` | 22 | Limitations | no (the README is rewritten in T007) |
    | `docs/connector/iris/index.md` | 89, 90 | not supported | no (two profiler rows; the second says how to exclude the columns) |
    | `docs/connector/iris/index.md` | 150 | Known limitations | no (section heading, the table below it links the entries) |
    | `docs/connector/iris/index.md` | 172, 205 | no effect | yes |
    | help panel `Iris.md` | 82 | no effect | no (Connection Options; the link is in the docs, the panel is plain text) |
    | `docs/upstream/README.md` | 55 | workarounds | no (intro of report A, inside a quoted message draft) |
    | `docs/upstream/README.md` | 176 | not supported | no (quotes an IRIS error text) |

    T023 starts green by allow-listing, with a reason, the lines that are headings, quoted error text or a message
    draft, and by adding a gap link to the rows that can carry one (profiler rows, help panel text).

## R8. The Open Exchange listing

- **Decision**: `docs/release/open-exchange.md` with the checklist and the text, written from technical facts:
  name; one-line and long description; the IRIS and OpenMetadata versions it works with; install steps
  (the optional extra and its separate terms); licence; repository, docs and demo links; the recording;
  least-privilege grants; known limitations by link; where to report a problem (the repository's issue tracker).
- **Open (small)**: the exact form fields are the user's to check against the submission form; the checklist
  says so and is adjusted by the user when they start the submission.
- **Alternatives**: none; approval is external.

## R9. The 008 follow-ups

- **Demo token from the environment: IN.** Reason: three workflow files ask the user to paste a token into
  tracked YAML, which is exactly the habit the secret check forbids and reviewers dislike; OpenMetadata's
  workflow loader expands environment variables, so the change is `jwtToken: "${OM_JWT}"` plus one README step
  that exports it. Cost: small. Test: the secret rule of R2 stays green with the placeholder gone.
- **`hosts` parameter on `IrisTls`: OUT.** Reason: it edits a fixture owner's helper used only by the demo's
  TLS script and the TLS tests; the shortcut is documented in the script, works, and is demo-only. It does not
  affect the pull request. Revisit after the release.

- **Note (T033, 2026-12-03)**: the loader is `ingestion/src/metadata/config/common.py` (`load_config_file`, line 108:
  `os.path.expandvars` on the raw file text), so the reference is `${OM_JWT}`; the name `OM_JWT` is ours. Checked
  offline: all three workflow files load with `OM_JWT` set and give its value as `jwtToken`. `make demo-ingest`
  passes the variable with `docker compose exec -e OM_JWT` and stops with a message when it is empty. Not run
  against a demo stack (no start, no image).
- **Decisions recorded (T034)**: the `hosts` follow-up is out, as above, on 2026-12-03. The comment in
  `demo/tls/enable-tls.py` that names the SAN shortcut as demo-only stays unchanged. No code change.

## R10. OpenMetadata docs location and guide versions

- **Open**. What the OpenMetadata tree shows (2.1.1): the contributor guide points to documentation hosted on
  their site for setup, the development guide for connectors lives in `DEVELOPER.md` and `skills/`, the review
  bar in `REVIEW.md`, and the UI help panel markdown is in the UI tree (already in our overlay). The user docs
  are outside the code tree.
- **Recommendation**: the code pull request carries the help panel (in the UI tree); the connector page
  (`docs/connector/iris/`) goes as a companion pull request to OpenMetadata's documentation, after maintainers
  say where and in which format, which the Slack announcement asks first. Task: record the commit and date of
  `CONTRIBUTING.md`, `DEVELOPER.md` and `REVIEW.md` read at the base.
- **Findings (T002, 2026-12-03)**: read at `open-metadata/OpenMetadata` `main`, commit
  `49979d8177c705651b09b0b218db804f748ee110` (committed 2026-12-03), through a sparse, blob-less, shallow clone of
  `CONTRIBUTING.md`, `DEVELOPER.md`, `REVIEW.md` and `skills/` (6.4 MB; the scratch directory is deleted).
  - The connector guide `skills/connector-building/SKILL.md` lists seven registration points. The only
    documentation among them is the field-level help markdown at
    `openmetadata-ui/.../public/locales/en-US/{ServiceType}/{Name}.md`, "rendered in the Add Service form"
    (table row 7, checklist line "docs markdown in public/locales/en-US"). That is our `Iris.md`.
  - None of the files read names a place or a format for a connector's user documentation page, and none points to a
    separate documentation repository. `REVIEW.md` and `skills/pr-checklist/SKILL.md` say a durable decision (a
    contract, a default, a limit) belongs in a `docs/decisions/` record, because the squash-merge drops the pull
    request description. That is about decisions in the code repository, not user pages.
  - So the evidence supports the recommendation: the code pull request carries the help panel; the connector page
    stays outside the code pull request until the maintainers say where it goes (the question of T018). The
    open point stays open: the files are silent, not against.
  - New point for the checklist (T014): `REVIEW.md` expects a decision record for durable decisions. The pull request
    may need a short `docs/decisions/` entry if it adds a contract; to ask in T018.
- **Alternatives**: put the page in the code pull request (it would be rejected if docs live elsewhere).

## R11. Schedule and risks

| Date | What | Owner |
|---|---|---|
| 2026-12-04 | Contract handed to Henrique; README rewrite and the three checks start | planner, implementer |
| 2026-12-08 | Checks green on the default branch; demo token in; docs/release drafts ready | implementer |
| 2026-12-09 | `make om-branch` dry run on current main; report attached | Henrique |
| 2026-12-10 | GAP-019 and gap reproductions re-run; GAP-006 decided | implementer, reviewer |
| 2026-12-11 | Review checkpoint: pre-open checklist walked | everyone |
| 2026-12-12 | Repository made public (if not yet); Slack announcement | user |
| ~2026-12-14 | Upstream pull request opened (and the issue, if needed) | user |
| 2026-12-18 | Delivery: pull request open and linked, listing submitted | user |

The branch build checks free disk first (contract exit code 6): the host has been close to full during this
project, so a failed build must not leave a half-built tree.

Risks: the branch build slips (fallback in R1); main moves under the patches (exit code 2, rebuild); CI is not
enabled for first-time contributors (description says so, our CI is the evidence); the second OpenMetadata tree
uses about 3.5 GB of disk, plus about 3 GB of images the first time (Docker Footprint).
