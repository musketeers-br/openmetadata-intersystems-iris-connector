# `make om-branch` dry run, 2026-12-09

This is the dry run of `make om-branch` against its contract,
[`om-branch.md`](../../../specs/009-release-upstream/contracts/om-branch.md). It was built from this repository's
commit `4bcbc7d` on OpenMetadata `main` at `295c81d`, which was committed on 2026-12-08.

- [Run 1](report-1.md) used the base `main`, which resolved to `295c81dc40c70778e3a439d7c9b8eba67a1876f6`.
- [Run 2](report-2.md) used the same base, given as the full commit.

Both runs exited 0, passed every check and produced the tree `76b7bf455d0ca33122b4d4888c7d64272accb77b`. Their
commits differ only by date.

The runs were on Linux (WSL2, Ubuntu 24.04, bash 5.2, Docker 29.10.1, Python 3.12). The script is written for bash
3.2, the one macOS ships, but it was not run on bash 3.2 here. Pull request #35 records a complete run on macOS's
bash 3.2.57 from the same commit `4bcbc7d`, on OpenMetadata `main` at `bd23b28`: exit 0, every check passed.

## Run 3, 2026-12-17

[Run 3](report-3.md) is the run on the merged `main`: this repository's `4beacb0` on OpenMetadata `main` at `5769fe5`,
exit 0, every check passed, branch commit `38451bf`, tree `331a04f024c506948ca320daaff75dded4eabec3`. The base moved
to Node 26 and Yarn 4, and its Python logging-debt guard is red on the base itself; check 2 judges that guard against
the base (see the contract).

## Run 4, 2026-12-18

[Run 4](report-4.md) answers the first review of the pull request: this repository's `dade58d` on OpenMetadata `main`
at `c4a1c86` (the base moved from `5769fe5`), exit 0, every check passed, branch commit `f4d688c`, tree
`d5bf6484506d7423f6d869adf0f26810d680823e`. `NestedSecretConverterCoverageTest` on that output: 2 tests, 0 failures
(`mvn clean package -pl openmetadata-service -am -Dtest=NestedSecretConverterCoverageTest`).

## Run 5, 2026-12-18

[Run 5](report-5.md) carries the two fixes of the second review: this repository's `e24e5da` on OpenMetadata `main` at
`c4a1c86` (the base did not move), exit 0, every check passed, branch commit `3ea1874`, tree
`5e5cdeb2d6952cc7093b6a86c9305e6f5242251e`. Against run 4's branch (`f4d688c`) the diff is exactly five files: the
sampler, the VECTOR cache, their two unit-test files and the amended record. `NestedSecretConverterCoverageTest` on that
output: 2 tests, 0 failures (`mvn clean package -pl openmetadata-service -am -Dtest=NestedSecretConverterCoverageTest`).

## Run 6, 2026-12-19

[Run 6](report-6.md) carries the third review round: this repository's `32695bd` on OpenMetadata `main` at `db3a646` (the
base moved from `c4a1c86`), exit 0, every check passed, branch commit `454a77f`, tree
`0874f0ed454d3f525e75b9b6473e745f9bfa6308`. Against run 5's branch (`3ea1874`) the connector's own files differ in 15
paths: the two new decision records and the amended warnings record, the connector's sources (lineage, listings, TLS
finalizer, caps, the IRIS median now in `compiles.py`), their unit tests, and one integration test. `median.py` is no
longer touched. Check 3 reports a NOTICE: 15 generated UI files are stale on the base itself, none from this connector,
and the branch holds none of that drift (three of those files are not in the diff at all; in the others the diff holds
only the connector's lines and the renumbering and merge they cause). `NestedSecretConverterCoverageTest` on that
output: 2 tests, 0 failures (`mvn clean package -pl openmetadata-service -am -Dtest=NestedSecretConverterCoverageTest`).

## Run 7, 2026-12-19

[Run 7](report-7.md) carries the fourth review round: this repository's `f72df2d` on OpenMetadata `main` at `7f98c3d` (the
base moved from `db3a646`), exit 0, every check passed, branch commit `71cb297`, tree
`b698a4255e3eb332bc829e1cc25a9321552c11a3`. A first build of the round (`38bd326`) failed check 7 with two basedpyright
errors in the profiler step patch; the fix is `f72df2d`. Against run 6's branch (`454a77f`) the connector's own paths
differ in 12 files: the cap record and the amended warnings record, `iris/compiles.py` and `iris/metadata.py`, the unit
tests (new `test_iris_profiler_skip.py`, the median tests) and the integration expectations, plus three profiler files
of OpenMetadata (`processor/processor.py`, `source/database/base/profiler_source.py`,
`source/profiler_source_interface.py`) that let the profiler step record a table the sampler skips as a warning and not
as a failure. Check 3 reports the same 15 stale generated files of the base as a notice; the generated UI diff of the
branch is the same 28 files, +1775 -79, as run 6's, so none of those files enters it. Check 6: 270 passed. The masking
test was not rerun: no Java file differs from run 6.

## Run 8, 2026-12-21

[Run 8](report-8.md) carries the dbt revalidation: this repository's `1f87fc8` on OpenMetadata `main` at `0128e1e`
(the base moved from `7f98c3d`), exit 0, every check passed, branch commit
`8175544b5b2899e0494b9a6e4b3f3973b91b30cc`, tree `da89ecabbe5f83336ee37cab42fcce748547cd52`. Against run 7's branch
(`71cb297`) the connector's own paths differ in five files, all integration test data: the three dbt artifacts, the
fixture loader (catalog v8) and `test_dbt.py`. Check 3 reports one stale generated file of the base
(`restConnection.json`, none from this connector) as a notice, and it stays out of the branch. Check 6: 270 passed.

## Run 9, 2026-12-23

[Run 9](report-9.md) carries the fifth review round: this repository's `bf720f8` on OpenMetadata `main` at `91dd1b1`
(the base moved from `0128e1e`), exit 0, every check passed, branch commit
`53cb2ee7dba37668771336f8e7c743fff062fa77`, tree `b8b704fd75bc69fd1aa2b78066d42798319df973`. Against run 8's branch
(`8175544`) the connector's own paths differ in 21 files: the new decision record and four amended ones, the
connector's sources (new `iris/dedup.py`), their unit tests (new `test_iris_connection_checks.py` and
`test_iris_dq_skip.py`), one integration test, the connection schema with its generated UI copy, and the help panel.
Two shared files are new to the branch, `data_quality/processor/test_case_runner.py` and
`data_quality/runner/base_test_suite_source.py`: they let the data-quality step record a table the sampler skips as a
warning and not as a failure. The base changed `profiler_source.py`, so its patch was applied with a three-way merge;
the branch adds the same method to it as in run 8. Check 6: 290 passed. The masking test was not rerun: no Java file of
the branch differs from run 8.

The run needs git 2.45 or newer: check 3 gives tree ids to `git merge-tree --merge-base`, which git 2.43 (Ubuntu
24.04) refuses.

## Run 10, 2026-12-24

[Run 10](report-10.md) moves the branch to a newer base and changes nothing else: this repository's `5c00d16` on
OpenMetadata `main` at `c125a15` (the base moved from `91dd1b1`), exit 0, every check passed, branch commit
`33f8d6ba460eb9985c29b4f529892fe7279c072c`, tree `014beadfab7b6ee569af2a19d507ed59bef40b30`. The patch is the same as
run 9's (`53cb2ee`), line by line. Check 6: 290 passed.

The reason for the run is OpenMetadata's `Compatibility checks`, which failed on `53cb2ee` in its `build` and
`unit-tests` suites and passed on `33f8d6b` in all four. With the same patch on both, the old base was the cause. If
that check fails again on an unchanged branch, first run `make om-branch` on the current `main`.

## Stale generated files on the base

The base's own committed UI files can be stale: on OpenMetadata `main` at `c082d11`, regenerating them with OpenMetadata's
own generator changes 15 files, none of them from this connector. Check 3 reports that as a notice (count and every
file), not as a failure, and the branch commit holds only what the connector's schemas change relative to the base's own
regeneration, so the drift never enters the pull request.

## Acceptance checklist

| Item | Result |
|---|---|
| Run twice on the same inputs: equal tree id | Pass. Both runs produced `76b7bf455d0ca33122b4d4888c7d64272accb77b`. |
| Diff paths equal the contents table | Pass. Check 1 passes in both reports. |
| An edit made to fail, with no copy in `patches-upstream/`, gives exit 2 with the file and the patch | Pass. A local commit removed the `DatabaseServicePureUtils.ts` copy. The pinned patch then conflicts with `main`, and the run exits 2, naming the file and the patch. It leaves no build branch and no commit. |
| A missing tool gives exit 1 and names the tool | Pass. Without `uv` on `PATH`, the run exits 1 with `a tool is missing: uv`. |
| The base unreachable gives exit 3 | Pass. An unknown branch and an unreachable repository URL each give exit 3. |
| The report lists the base, this repository's commit, the files and every check | Pass. Both reports list all four. |
| No trailers or AI attribution in the commit message | Pass. The message is the single line `Add the InterSystems IRIS database connector`. |
| `.om/` is untouched | Pass. Its commit and its status are the same before and after. |
| With the threshold above the free space, exit 6 with the numbers and no download | Pass. The run exits 6 with the free and the required space. The base is not fetched. |
