# IRIS access gaps and unsupported features are warnings, never failures

- **Status:** Accepted
- **Revisions:** v1 2026-12-17 (initial); v2 2026-12-18 (a custom profile query is exempt from the percentage skip)
- **Deciders:** The connector's authors
- **Guard:** `test_iris_access_guard.py` (no silent handler in the package), `test_iris.py`, `test_iris_sampler.py`,
  `test_iris_types.py`, `test_iris_vector.py` (the sampler tests for the profile query are the guard of the v2 amendment)
- **Related:** [OpenMetadata #21743](https://github.com/open-metadata/OpenMetadata/issues/21743)

## Context

A login with `SELECT` on a schema can list more objects than it can read, and IRIS does not support some things the
profiler asks for (a random function, percentile functions). The framework's default for such an error ranges from
failing the run to a debug log line that nobody sees.

## Decision

What the login cannot read, and what IRIS does not support, is recorded as a warning in the ingestion status with a
fixed prefix, once per kind per run (per object and feature for access), and the run goes on. The prefixes are
`IRIS-ACCESS`, `IRIS-UNKNOWN-TYPE`, `IRIS-VECTOR-GRANT`, `IRIS-VECTOR-PARAMS` and `IRIS-PROFILER-UNSUPPORTED`. A failure
is caught at the smallest scope first: one object, then one feature of it. A test fails the build on any error handler in
the package that neither re-raises nor records a warning.

Sampling follows the same rule. IRIS SQL has no random function, so a randomized row-count sample runs as plain
`TOP n` and says so, and a percentage sample below 100 skips the table's sampled metrics. Nothing is computed on a
substitute, and the connector does not emulate a random function.

## Consequences

- A least-privilege login ingests what it can read, and the status lists what it could not.
- Objects the login holds no privilege on are not listed by IRIS, so the connector cannot report them.
- A new kind of unsupported feature gets a prefix, a warning and a test, not a catch-all `except`.

## Amendment (v2, 2026-12-18)

A table whose profile query supplies the rows is not skipped for a percentage below 100, and no warning is recorded for
it. The base sampler reads the rows from the query and never applies the percentage, so the rule above applies only
when no profile query is set.
