# Contract: `make om-branch`

Built by Henrique Dias. This is the whole interface; internals are his. The plan accepts the result by the
checklist at the end.

## Inputs

| Input | Form | Default |
|---|---|---|
| Base | `OM_BASE=<tag or commit>` of `open-metadata/OpenMetadata` | current `main`; the command resolves it to a commit and records it |
| Overlay | `overlay/` of this repository | the working tree |
| Patches | `patches/*.patch` of this repository | the working tree |
| Work directory | `OM_BRANCH_DIR=<path>` | `.om-upstream/`, outside `.om/` (never touches `.om/`; ignored by git) |
| Branch name | `OM_BRANCH_NAME=<name>` | `feature/iris-connector` |

Network is needed only to fetch the base. The command refuses to run with uncommitted changes in `overlay/` or
`patches/`, so the branch always corresponds to a commit of this repository (recorded in the report).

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
| Server masking | `IrisConnectionClassConverter.java` and its registration in `ClassConverterFactory.java` |
| Packaging | the `iris` extra in `ingestion/setup.py` and the matching `ingestion/uv.lock` |
| UI registration | the three registration files, the icon and its licence note |
| UI generated files | `src/generated/**`, `src/jsons/ingestionSchemas/*`, `public/jsons/connectionSchemas/**` **regenerated for the chosen base** (they are committed upstream; this repository never stores them) |
| Help panel | `public/locales/en-US/Database/Iris.md` |
| Licence | `ingestion/LICENSE` stays OpenMetadata's; every added Python file carries its header |

Never in the branch: `.specify/`, `specs/`, `docs/adr/`, `demo/`, `fixtures/`, `GAP-REPORT.md`, `README.md` of this
repository, scripts, any driver or dialect source, any build artifact (`target/`, `node_modules/`, caches),
any file outside the table. The connector docs page is not in this branch (research R10).

## Exit codes

| Code | Meaning | Required message |
|---|---|---|
| 0 | branch built and every check passed | the report path |
| 2 | an edit does not apply to the base | the file and the patch name; nothing left behind |
| 3 | the base cannot be fetched or resolved | the base given |
| 4 | a check failed on the result | the check and its output; the branch is kept for inspection and named |
| 5 | uncommitted changes in `overlay/` or `patches/` | the paths |
| 6 | not enough free disk for the work directory | the free and the required space, and the directory checked |

## Checks the command runs on its own result

1. The diff paths match the contents table (nothing extra, nothing missing).
2. OpenMetadata's Python format check, Java format check and UI lint/format check on the touched modules.
3. Generated-file freshness: the generated Python models and the committed UI generated files match what the
   branch's schemas produce.
4. The `iris` extra is the only place the driver appears; no core dependency changed.
5. Licence headers on every added Python file.
6. The connector's unit tests pass in the branch's own environment.

## Determinism

The same inputs (base commit, overlay, patches) give the same tree: `git rev-parse HEAD^{tree}` is equal on a
second run, and the report lists it. Timestamps and absolute paths are not written into any file of the branch.

## Disk

Build outside `.om/` in `OM_BRANCH_DIR`. A shallow clone of the base is enough. Reuse `.om/`'s `node_modules` only
when the UI lock files are byte-equal; otherwise install once. **Free-space check**: the build needs about 3 GB
(a shallow clone of about 1.2 GB plus a Node install of about 2 GB, less when `node_modules` is reused). Before
fetching anything, the command checks the free space of the filesystem that holds `OM_BRANCH_DIR` and stops with
exit code 6 below 4 GB (`OM_BRANCH_MIN_FREE_GB` changes the threshold), so a full disk never leaves a half-built
tree. `make om-branch-clean` is not required; the
directory can be removed after the branch is pushed.

## Acceptance checklist (used on the dry run)

- [ ] Run twice on the same inputs: equal tree id.
- [ ] Diff paths equal the contents table.
- [ ] An edit made to fail (a patch against a moved line) gives exit 2 with the file and the patch.
- [ ] The base unreachable gives exit 3.
- [ ] The report lists the base, this repository's commit, the files and every check.
- [ ] No trailers or AI attribution in the commit message.
- [ ] `.om/` is untouched (its status before and after is the same).
- [ ] With the threshold set above the free space (`OM_BRANCH_MIN_FREE_GB`), exit 6 with the numbers and no download.
