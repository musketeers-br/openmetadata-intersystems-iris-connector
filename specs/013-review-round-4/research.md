# Research: Review round 4

Read on 2026-12-19 in the overlay on `main` (`49b23b3`) and the base tree in `.om/`. Line numbers are indicative. Nothing here
cites private correspondence.

## R1. Greptile P1: the skip is recorded as a failure (claim: TRUE)

- **Call path in the base** (verified by reading it):
  1. The profiler workflow's steps are the profiler step and the sink (`workflow/profiler.py`: `self.steps = (profiler_processor, sink)`);
     there is no separate sampler step in it.
  2. `ProfilerProcessor._run` calls `record.profiler_source.get_profiler_runner(...)` **before** its `try` block
     (`profiler/processor/processor.py`, about lines 82–86). Only `profiler_runner.process()` is inside the `try`.
  3. `get_profiler_runner` → `create_profiler_interface` → `sampler_class.create(...)` (`profiler_source.py`, about lines 189–206)
     constructs `IrisSampler`, whose constructor raises `IrisSamplingSkippedError` (`iris/sampler.py`, `_check_percentage` and
     `_check_readable`).
  4. The exception leaves `_run` and reaches `ReturnStep.run` (`ingestion/api/step.py`), whose generic `except Exception` records
     `status.failed(StackTraceError(name="Unhandled", ...))`: one **failure** per skipped table.
- **The base already has the right hook, in another step**: `SamplerInterface.is_skippable_sampling_error(exc)` (default `False`),
  honored by `SamplerProcessor._run_for_entity` (sample-data step: warning, no result) and overridden by the Databricks sampler.
  `IrisSampler` already overrides it (`iris/sampler.py`, about line 140), and the sample-data step skips correctly. The profiler
  step does not consult it. So the reviewer is right about the profiler path, and wrong only in saying we "did not handle" the
  skip: we handled it for the step that has the hook.
- **What our own tests expected**: the integration test `test_run_meets_the_success_threshold` says in its docstring that "a table
  the sampler skips counts as one failure, as Step.run records it"; `test_unreadable_table_is_skipped_with_one_access_warning`
  calls the harness directly and expects the exception. So the failure count was known and accepted for the privilege skip; the
  record's wording ("skips ... with one warning") and the docs row ("skips the table") promise a skip without a failure. The
  percentage case makes it worse: a pipeline-wide percentage below 100 skips every table, every one counts as a failure, and the
  workflow's success threshold (90 %) fails the run.
- **Options**:
  1. **Patch the profiler step to honor the base hook (chosen)**: in `ProfilerProcessor._run` wrap `get_profiler_runner` in a `try`;
     on an exception the resolved sampler class marks skippable, `self.status.warning(<table fqn>, <message>)`, return `Either()`
     (no result, no failure); re-raise any other. To know the sampler class, add a small method on `ProfilerSource`
     (`is_skippable_sampling_error(exc)`) that resolves the class the same way `create_profiler_interface` does and delegates to the
     hook; the processor calls it through `record.profiler_source`. Generic (any sampler may use it), mirrors the sample-data step,
     about 20 lines in two files, default behavior unchanged for every other connector.
  2. Connector only: have `IrisSampler` not raise and return no rows. Rejected: the profiler would still run every metric query
     against an empty or broken sample (a failure per metric, worse than today), and "no rows" is indistinguishable from an
     empty table; it would also be a workaround for a gap, which the constitution forbids.
  3. Catch the exception in a connector subclass of `ProfilerProcessor`/`ProfilerSource` registered by the service spec: not possible,
     the profiler step is the framework's and the service spec's profiler resolution covers sampler and interface classes only
     (the implementer confirms in T004; if a spec hook exists it replaces the patch).
- **Other call sites**: the data-quality runner (`data_quality/runner/base_test_suite_source.py`, about lines 128–182) also creates
  the sampler and has its own `except Exception`; IRIS has its own test-suite interface (`iris/test_suite_interface.py`,
  `test_iris_test_suite.py`). T006 reads that path and records whether a skip there is also a failure; the fix for it is **out of this
  spec** unless it is the same two-line pattern, in which case it is added to the same patch and a test.
- **Tests** (3, in a new `test_iris_profiler_skip.py`; no IRIS): run the real `ProfilerProcessor` on a fake profiler source whose
  `get_profiler_runner` raises: (1) `IrisSamplingSkippedError` for a percentage → no result, one warning, no failure (fails before:
  one `Unhandled` failure); (2) the IRIS-ACCESS skip → same; (3) a `ValueError` → still one failure (passes before and after).
  The fake source delegates `is_skippable_sampling_error` to `IrisSampler`.
- **Records and docs**: the warning record gets revision v4 ("the profiler step records a skipped table as a warning, not as a
  failure, through the base hook; two small patches") and its Guard adds the new test file; `docs/connector/iris/index.md` row
  about percentage ("skips the table") and GAP-014's connector-behavior line say "with a warning and no failure"; the integration
  test's docstring and its count (`failures += 1` for a skip) change to not counting the skip.

## R2. Gitar bug: NULL median for one row (claim: TRUE, narrower than stated)

- **(a) Old behavior**: the expression was moved verbatim from the old hook in `median.py` in spec 012; it was the same before:
  `row_num = ROUND(percentile * total_count, 0)`, so the defect predates the move (our earlier tests never ran n = 1).
- **Where it fails**: `ROW_NUMBER()` starts at 1, so the target is 0 whenever `percentile * n < 0.5`. For the three percentiles the
  profiler asks for (0.25, 0.5, 0.75): n = 1 → targets 0, 1, 1 → **only the first quartile with one row is NULL**. n = 2 → 1 (0.5
  rounds half up), 1, 2; n = 3 → 1, 2, 2; n = 4 → 1, 2, 3. So the bot's example is right and the problem is limited to n = 1
  (and to a percentile below 0.5 on fewer rows than 2, which the profiler does not ask for).
- **(b) What other dialects return**: those with `percentile_cont` (Postgres and the like) interpolate and return the single value
  for n = 1; the MySQL form here (`OFFSET ROUND(count * p - 1)`) would give an offset of -1 for n = 1, p = 0.25, so it is wrong there
  too. The semantics to match is "a column with at least one value has a median and quartiles"; for n ≥ 2 the IRIS form's discrete
  choice (a real row) is the documented behavior (GAP-015) and stays.
- **(c) Fix**: `row_num = CASE WHEN ROUND(p * total_count, 0) < 1 THEN 1 ELSE ROUND(p * total_count, 0) END`. An upper clamp is
  unnecessary for p ≤ 1 (`ROUND(n * p)` ≤ n); a comment says so. The expression is evaluated twice per row; `total_count` is the
  same on every row, so the cost is negligible. Alternatives (`GREATEST`) are not documented for IRIS SQL; the CASE is portable.
- **Tests** (13 cases, in `test_iris_median.py`): one shape test (the compiled text contains the clamp); and one parametrized test
  that compiles the expression for the IRIS dialect on an unqualified table, executes it on in-memory SQLite (window functions and
  two-argument `ROUND` exist there and round half away from zero, as IRIS documents), for n = 1..4 × p = 0.25, 0.5, 0.75, with the
  expected values above (n = 1 first quartile fails before). The existing five tests stay as they are; the docs/fixtures that quote
  the expression are found by grep (`ROUND(`, `row_num`) and updated; T012 lists them. Optional: the same cases on a real IRIS (T018).

## R3. Gitar quality: no record for REPORT_CAP

- **Verified**: `REPORT_CAP = 1000` and `first_report` in `iris/metadata.py` (about lines 58–71); spec 012 mentioned the cap in the VECTOR
  record only as a side remark, so no record states the cap's rule. The reviewer is right.
- **Record**: `2026-12-19-iris-warning-dedup-sets-are-capped-at-1000-keys` (date: the day it is written), in OpenMetadata's format:
  Decision in one sentence: past 1000 keys a new key is still reported but not remembered, so repeats may be reported again, never
  dropped. Why 1000: the top of the 100–1000 range the project's AGENTS.md gives for a cache cap, because each key is one problem
  object of one run and a run with more than 1000 distinct problem objects is already dominated by its warnings; remembered keys are
  small tuples (about 100 bytes each, so the bound is on the order of 100 KB per set). Guard: the cap tests of spec 012
  (`test_iris_access.py`, `test_iris_vector.py`). The constant's comment cites it as `ADR:<date>-<slug>`.

## R4. Flow and decisions for the user

- **Order**: R1 (ships alone), R2, R3; then export, checks, run 7. Push with
  `--force-with-lease=feature/iris-connector:454a77fc92054dfc8f94e83808e741915b597163`.
- **Decisions** (recommendation first): (1) patch the profiler step with the base hook (two small shared files) rather than keep the
  failure and document it: the patch is generic and tiny, and the failure breaks the success threshold; (2) fix the data-quality
  path only if it is the same two lines (T006); (3) the median clamp only at the lower end; (4) one force-push for the round.
- **Reply texts**: in chat only; none is stored in the repository.

## Implementation evidence (2026-12-19, uncommitted)

- T001: no review activity on the pull request after 2026-12-19T17:23; head `454a77fc`, open. Constitution not re-read as a file (the implementer's notes of v1.2.2 apply; no newer one noted).
- T002: baseline 254 passed; test ids kept for the comparison.
- R1, T004: on the unchanged code the first two skip tests FAILED with one `Unhandled` failure each; the `ValueError` test passed. The service spec offers no hook for the profiler step (`profiler_class` and `sampler_class` resolve the interface and the sampler only), so the patch is needed. After the patch all three pass.
- R1, patch shape: three small shared files, not two: `ProfilerSource.is_skippable_sampling_error` (resolves the sampler class as `create_profiler_interface` does), a default `False` of the same name on `ProfilerSourceInterface` (the processor is typed against the interface, and without the default the static check on the processor would report an unknown attribute), and the `try` in `ProfilerProcessor._run`. The real `ProfilerSource` method was also exercised by hand with the IRIS sampler: skip error true, `ValueError` false.
- T006, data-quality runner: `TestCaseRunner._run` calls `get_test_suite_runner` before any `try`, and `BaseTestSuiteRunner.create_data_quality_interface` creates the sampler, so a skip there is also recorded as an `Unhandled` failure. The fix is not the same few lines (a resolver hook on the test-suite runner plus a wrap in the test-case processor, with a different return shape), so it is left out and noted as a candidate for a later spec.
- R2, T010: the shape test and the n = 1 first-quartile case FAILED before (NULL); the other 11 executed cases passed. After the clamp all 13 pass. `test_iris_expected.py` and `tests/integration/iris/data/expected.py` encoded the old rule (a single value had no first quartile): both updated to "at least row 1". GAP-015's connector-behavior line named the median patch deleted in spec 012; it now points to `iris/compiles.py`.
- R3: record `2026-12-19-iris-warning-dedup-sets-are-capped-at-1000-keys` written and cited next to `REPORT_CAP`.
- Counts: 254 + 16 = 270 passed (3 skip tests, 1 shape test, 12 executed cases); no existing test id removed. The warning record is v4.
- Delivery: `make om-export` adds three patches, all in the "Profiler" group of `scripts/om_branch.py` and of the contract table.
