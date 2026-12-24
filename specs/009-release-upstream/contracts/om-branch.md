# Contract: `make om-branch`

Built by Henrique Dias. This is the whole interface; internals are his. The plan accepts the result by the
checklist at the end.

## Inputs

| Input | Form | Default |
|---|---|---|
| Base | `OM_BASE=<commit or tag>` of `open-metadata/OpenMetadata` | current `main`; the command resolves it to a commit and records it. The upstream pull request is always built on `main` at a recorded commit: a release tag only tests the command (the patches apply there by construction) |
| Overlay | `overlay/` of this repository | read from the commit (`git archive HEAD`), not from the working tree |
| Patches | `patches/*.patch` of this repository | read from the commit |
| Upstream copies | `patches-upstream/<same name>.patch`: a reviewed copy of a patch rebased on `main`, used only when the patch in `patches/` conflicts. Never in `patches/` (`make om-export` replaces that folder); deleted when the pin moves past the base | read from the commit |
| Work directory | `OM_BRANCH_DIR=<path>` | `.om-upstream/`, outside `.om/` (never touches `.om/`; ignored by git) |
| Branch name | `OM_BRANCH_NAME=<name>` | `feature/iris-connector` |

Network is needed to fetch the base, for `uv lock` (the package index), for the UI install (the npm registry) and,
on a first run, for the format tools' images and plugins. The command refuses to run with uncommitted changes in
`overlay/`, `patches/` or `patches-upstream/`, so the branch always corresponds to a commit of this repository
(recorded in the report). Each patch applies with a three-way merge against the pinned version's file, so context
that moved does not break it.

## Outputs

1. A local git branch `OM_BRANCH_NAME` in `OM_BRANCH_DIR`, based on the recorded base commit, with **one commit**
   whose message is plain (no AI attribution, no trailers of any kind). Its author is the configured git user.
2. `OM_BRANCH_DIR/om-branch-report.md` with: the base commit and date, the commit of this repository, the file
   list (added and edited), the patches applied, each check run with its result, and the sizes.
3. The command does not push and does not open a pull request.

## Contents of the branch

The diff against the base lists exactly these paths and nothing else.

| Group | Paths (relative to the OpenMetadata root) |
|---|---|
| Connector | `ingestion/src/metadata/ingestion/source/database/iris/**` |
| Tests | `ingestion/tests/unit/topology/database/test_iris*.py`; `ingestion/tests/integration/iris/**` |
| Schema | `openmetadata-spec/.../connections/database/irisConnection.json`; the `Iris` entries in `databaseService.json` |
| Test connection | `openmetadata-service/.../testConnections/database/iris.json` |
| Server masking | the nested entry for `IrisConnection` in `ClassConverterFactory.java` (`authType` and `sslConfig`); no converter class of its own |
| Decision records | `docs/decisions/<date>-*.md`: the connector's records (the driver rule, the schema filter, the Namespace, the warnings, the dialect state, the column types, the VECTOR map, the profile query) |
| Packaging | the `iris` plugin entry in `ingestion/setup.py`; `ingestion/uv.lock` is never patched: the command regenerates it with `uv lock` and OpenMetadata's pinned uv (no `--exclude-newer`) |
| Profiler | `ingestion/src/metadata/profiler/orm/registry.py` (`Iris` in the dialect registry), and the three files of the profiler step's skip hook (`processor/processor.py`, `source/database/base/profiler_source.py`, `source/profiler_source_interface.py`); the IRIS median is compiled in the connector's own `iris/compiles.py` |
| Data quality | the two files of the data-quality step's skip hook: `ingestion/src/metadata/data_quality/processor/test_case_runner.py` and `ingestion/src/metadata/data_quality/runner/base_test_suite_source.py` |
| UI registration | the three registration files, the two display-name files (the name "InterSystems Iris" in the cards and in the explore labels), the icon and its licence note |
| UI generated files | `src/generated/**`, `src/jsons/ingestionSchemas/*`, `public/jsons/connectionSchemas/**` **regenerated for the chosen base** (they are committed upstream; this repository never stores them) |
| Help panel | `public/locales/en-US/Database/Iris.md` |
| Licence | `ingestion/LICENSE` stays OpenMetadata's; every added Python file carries its header |

Never in the branch: `.specify/`, `specs/`, this repository's `docs/adr/` (the records the branch needs are written again, for OpenMetadata, in its own `docs/decisions/`), `demo/`, `fixtures/`, `GAP-REPORT.md`, `README.md` of this
repository, scripts, any driver or dialect source, any build artifact (`target/`, `node_modules/`, caches),
any file outside the table. The connector docs page is not in this branch (research R10).

Demo-only patches: `scripts/om-demo-only-patches` lists patches that stay in `patches/` (so `make om-import` and the demo image
use them) but that `make om-branch` does not apply; the report names each one as "not applied; it is demo only". Today
they are the four that show the name "InterSystems Iris" in the page title, the breadcrumb, the help panel header and
the type column, card and filter of the services list, because they change how every connector name is displayed.

## Exit codes

| Code | Meaning | Required message |
|---|---|---|
| 0 | branch built and every check passed | the report path |
| 1 | a tool is missing or Docker is not running | the tool named |
| 2 | an edit conflicts with the base and has no copy in `patches-upstream/`, or its copy does not apply either | the file and the patch name; no branch or commit is left (the fetched base stays as a cache) |
| 3 | the base cannot be fetched or resolved | the base given |
| 4 | a check failed on the result | the check and its output; the branch is kept for inspection and named |
| 5 | uncommitted changes in `overlay/`, `patches/` or `patches-upstream/` | the paths |
| 6 | not enough free disk for the work directory | the free and the required space, and the directory checked |

## Checks the command runs on its own result

1. The diff paths match the contents table (nothing extra, nothing missing).
2. OpenMetadata's Python format check, Java format check and UI lint/format check on the touched modules. The Python
   check stops at its logging-debt guard (`check_ruff_suppressions.py`), which can be red on the untouched base itself.
   When `ruff check` passes and only that guard fails, the command runs the guard on the base too and passes the check
   only if the branch adds no finding (compared by file and message, not by line) and `ruff format --check` passes on
   the Python files the branch adds or changes. The report prints both counts (base and branch). Any other failure of
   the Python check fails check 2.
3. Generated-file freshness: the generated Python models and the committed UI generated files match what the
   branch's schemas produce. When the base's own committed UI files are stale (regenerating on the untouched base
   changes them), that is the base's drift: the report lists it as a NOTICE with the file count and every file, it does
   not fail the check, and the branch carries only what the connector's schemas change relative to the base's own
   regeneration (`git merge-tree` of the base, the base's regeneration and the branch's regeneration). A failed
   generation, a drift that overlaps the connector's change so it cannot be separated, or generated files of the branch
   that differ from that regeneration still fail the check.
4. The driver enters only through the `iris` plugin entry of `ingestion/setup.py`, and no core dependency changed. The report lists the extras that install it (`iris`, and `all`, `all-dev-env` and `slim`, which `setup.py` builds from every plugin not on its exclusion lists), next to those that install `hdbcli` and `teradatasql`.
5. Licence headers on every added Python file.
6. The connector's unit tests pass in the branch's own environment.

## Determinism

The same inputs (base commit, overlay, patches) give the same tree: `git rev-parse HEAD^{tree}` is equal on a
second run, and the report lists it. Timestamps and absolute paths are not written into any file of the branch.

## Disk

Build outside `.om/` in `OM_BRANCH_DIR`. A shallow clone of the base is enough. Reuse `.om/`'s `node_modules` only
when the UI lock files are byte-equal; otherwise install once. **Free-space check**: the work directory measured
about 3.5 GB (a shallow clone of about 1.2 GB plus the Node install and the generated files, less when
`node_modules` is reused), and the first run also pulls about 3 GB of Docker images. A full run on 2026-12-09 went
from 10 GiB to 6.9 GiB free. The threshold is 5 GB, so a first run on a nearly full disk stops instead of failing late. Before
fetching anything, the command checks the free space of the filesystem that holds `OM_BRANCH_DIR` and stops with
exit code 6 below 5 GB (`OM_BRANCH_MIN_FREE_GB` changes the threshold), so a full disk never leaves a half-built
tree. `make om-branch-clean` is not required; the
directory can be removed after the branch is pushed.

## Acceptance checklist (used on the dry run)

- [ ] Run twice on the same inputs: equal tree id.
- [ ] Diff paths equal the contents table.
- [ ] An edit made to fail (a patch against a moved line, with no copy in `patches-upstream/`) gives exit 2 with the file and the patch.
- [ ] A missing tool gives exit 1 and names the tool.
- [ ] The base unreachable gives exit 3.
- [ ] The report lists the base, this repository's commit, the files and every check.
- [ ] No trailers or AI attribution in the commit message.
- [ ] `.om/` is untouched (its status before and after is the same).
- [ ] With the threshold set above the free space (`OM_BRANCH_MIN_FREE_GB`), exit 6 with the numbers and no download.
