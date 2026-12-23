# Pre-open checklist for the OpenMetadata pull request

The ten things that must hold before the connector's pull request is opened against OpenMetadata's main
repository. An empty **Evidence** cell means not done. The user walks this list at the review checkpoint
(2026-12-11), ticks the items that have evidence, and gives every open item an owner and a date.

Owners: **planner**, **implementer**, **Henrique** (Henrique Dias), **user**.

| # | Item | Owner | Date | Evidence | Done |
|---|---|---|---|---|---|
| 1 | OpenMetadata's connector guide, review guide and `REVIEW.md` re-read at the base commit; the versions are recorded | implementer | 2026-12-05 | [research R10](../../specs/009-release-upstream/research.md): read at commit `49979d8` on 2026-12-03. `REVIEW.md` re-read at OpenMetadata `c4a1c86` on 2026-12-18 and the branch's diff checked against it, no red finding: [self-review table](../../specs/010-upstream-review-fixes/research.md) | [ ] |
| 2 | The branch is the checked output of `make om-branch`, based on a recorded OpenMetadata commit, with its report attached | Henrique | 2026-12-09 | [Run 3](om-branch/report-3.md), 2026-12-17: from this repository's `4beacb0` on OpenMetadata `main` at `5769fe5`, branch commit `38451bf`, tree `331a04f024c506948ca320daaff75dded4eabec3`, exit 0, every check passed. Earlier: [dry-run reports](om-branch/README.md): base `295c81d`, tree `76b7bf4`, 7 checks PASS, run twice; the full run on macOS bash 3.2.57 is in [research R1](../../specs/009-release-upstream/research.md). The branch is rebuilt on the day the pull request opens | [X] | |
| 3 | A test for each change (see the table below) | implementer | 2026-12-10 | [the table below](#item-3-each-change-and-its-test): every row names its test | [X] |
| 4 | UI evidence: the demo's screen recording, re-recorded if the UI changed | user | 2026-12-14 (moved from 2026-12-11) | [the walkthrough video](https://youtu.be/rUEN6D7BZRc), recorded on the final build, where the service shows as InterSystems Iris | [X] |
| 5 | Licences and headers: the licence check is green and the driver enters only through the optional `iris` plugin entry | implementer | 2026-12-08 | [`test_licences.py`](../../fixtures/iris/test_licences.py) | [ ] |
| 6 | Formatting and generated files are fresh on the branch | Henrique | 2026-12-09 | [check 2 and check 3 of run 3](om-branch/report-3.md): formats and generated files PASS. In check 2 the Python logging-debt guard is red on OpenMetadata's own base (331 findings on the base, 331 on the branch, none added by the branch), so the check passes on "no finding added" and `ruff format --check` on the branch's Python files; the earlier reports are [report 1](om-branch/report-1.md) | [X] | |
| 7 | The project's own CI matrix is green on the commit the branch was built from | user | 2026-12-11 | iris-matrix, success, checked 2026-12-14: [run on `1901cfc`, current `main`](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/actions/runs/49265347135); [run on `4bcbc7d`, the commit of the om-branch reports](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/actions/runs/48218626422). Run 3 was built from `4beacb0`: [iris-matrix run on `4beacb0`](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/actions/runs/50144283172), completed, success (checked 2026-12-17). Repeat for the commit the branch is rebuilt from on the day the pull request opens | [X] |
| 8 | Issue #21743 is linked and the contributor announcement is posted | user | 2026-12-12 | Issue: [comment on #21743](https://github.com/open-metadata/OpenMetadata/issues/21743#issuecomment-7718325435), 2026-12-14 (UTC 2026-12-15). Announcement: [Slack #contributor post](https://openmetadata.slack.com/archives/C05GTJW8P1S/p1797293205899669), 2026-12-14 about 21:06 local. The maintainers' answer to the documentation question in that post is T018, not this item | [X] |
| 9 | Every gap named in the description has a gap link, and the regular-expression gap was re-checked on OpenMetadata's main | implementer | 2026-12-10 | [`test_docs_links.py`](../../fixtures/iris/test_docs_links.py); the re-check is in [GAP-019](../../GAP-REPORT.md#gap-019--no-regular-expression-predicate-in-iris-sql) (re-checked 2026-12-11 on main `295c81d`) | [ ] |
| 10 | No private correspondence, no channel dependence and no AI attribution in the description or the commits | implementer | 2026-12-08 | [`test_public_text.py`](../../fixtures/iris/test_public_text.py) | [ ] |

The offline checks of items 5, 9 and 10 run in `pytest fixtures`, in every CI cell.

## Item 3: each change and its test

| Change | Where it lives | Tested by |
|---|---|---|
| The connector (metadata, lineage, queries, types, sampler, test-suite interface) | `ingestion/src/metadata/ingestion/source/database/iris/` | `ingestion/tests/unit/topology/database/test_iris*.py`; `ingestion/tests/integration/iris/` against IRIS |
| The connection schema | `openmetadata-spec/.../connections/database/irisConnection.json`, and the `databaseService.json` patch | `test_connection.py`, `test_tls.py` (integration); the help panel check `fixtures/iris/test_help_panel.py` |
| The test-connection definition | `openmetadata-service/.../testConnections/database/iris.json` | `test_connection.py` (the steps run against IRIS) |
| The server's secrets converter | the nested entry for `IrisConnection` in the `ClassConverterFactory.java` patch (no converter class of its own since spec 010) | OpenMetadata's own `NestedSecretConverterCoverageTest` (openmetadata-service), which checks every connection schema whose secrets sit behind a `oneOf`. Run on 2026-12-19 on the output `454a77f` (run 6, OpenMetadata `main` at `db3a646`, tree `0874f0e`): 2 tests pass. Run on 2026-12-18 on the output `3ea1874` (run 5, OpenMetadata `main` at `c4a1c86`, tree `5e5cdeb`): 2 tests pass. Run on 2026-12-18 on the output `f4d688c` (OpenMetadata `main` at `c4a1c86`, tree `d5bf648`): 2 tests pass. Run on 2026-12-17 on the output `38451bf` (OpenMetadata `main` at `5769fe5`, tree `331a04f`): 2 tests pass (`mvn package -pl openmetadata-service -am -Dtest=NestedSecretConverterCoverageTest`; the tree is the one the final run built). On 2026-12-14 on `e4345fc` (OpenMetadata `main` at `295c81d`): 2 tests pass, and with the IRIS entry taken out of `ClassConverterFactory` it fails and names `IrisConnection.authType` and `IrisConnection.sslConfig`, so it does cover this converter |
| The UI registration (icon, service type, help panel) | the `openmetadata-ui` patches (the registration and the card and explore name "InterSystems Iris"), the icon and `Iris.md` | `fixtures/iris/test_help_panel.py`; the recording of item 4 |
| The profiler's registry and the skip hook | `ingestion__src__metadata__profiler__orm__*.patch` and the three `ingestion__src__metadata__profiler__{processor,source}__*.patch` of the profiler step (a table the sampler skips is a warning, not a failure); the median is in `iris/compiles.py` | `test_iris_median.py`, `test_iris_profiler_skip.py`, `test_profiler.py`, `test_sampling.py`. Run 7 (2026-12-19, OpenMetadata `main` at `7f98c3d`, branch `71cb297`, tree `b698a42`): every check passed, 270 unit tests |
| The data-quality step's skip hook | the two `ingestion__src__metadata__data_quality__*.patch` files (a table the sampler skips is a warning, not a failure) | `test_iris_dq_skip.py`, `test_sampling.py`. Run 9 (2026-12-23, OpenMetadata `main` at `91dd1b1`, branch `53cb2ee`, tree `b8b704f`): every check passed, 290 unit tests |
| The `iris` extra | `ingestion__setup.py.patch` and `ingestion__uv.lock.patch` | `test_licences.py` |

## Done

When the pull request is delivered (item list complete, pull request open and linked in the README's
Upstream section), the user records "delivered" here with the date.

- 2026-12-17: delivered. The pull request is [open-metadata/OpenMetadata#40929](https://github.com/open-metadata/OpenMetadata/pull/40929), opened as a Draft from
  `feature/iris-connector` (commit `38451bf`, base `main` at `5769fe5`), titled "Fixes 21743: Add an InterSystems IRIS
  database connector". It stays a Draft until the screen recording is checked and it is marked ready.
- 2026-12-19: delivery check done (T038). The repository is public with a complete README, the pull request is open (no longer a
  Draft) and linked in the README's Upstream section, and the Open Exchange listing is submitted and live, with approval pending.
  The upstream branch has been rebuilt since (see the om-branch reports); the pull request is kept alive per `maintenance.md`.
