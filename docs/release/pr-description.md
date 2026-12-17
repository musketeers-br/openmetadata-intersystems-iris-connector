# Pull request description

The text of the pull request against `open-metadata/OpenMetadata`. Copy everything below the line. The links to
the gap report are absolute because the report is not part of OpenMetadata's tree. The repository's own
[checklist](pre-open-checklist.md) must be complete before this is posted.

---

## Add an InterSystems IRIS database connector

References #21743. This adds the InterSystems IRIS connector; HealthConnect, which the issue also mentions, is out of scope.

### What it adds

- **Metadata ingestion**: schemas, tables, views (with definitions and view lineage), columns, keys and descriptions.
  IRIS Namespaces map to databases and SQL schemas to schemas.
- **Type mapping**: one type map for IRIS types, including `VECTOR` (element type and dimension when the login can
  read the class dictionary) and stream columns.
- **Least privilege**: a login with `SELECT` on the schemas is enough. A missing optional grant is a warning with a
  code that starts with `IRIS-`, never a failed run.
- **Profiler and data quality**: an IRIS sampler, discrete percentiles for the median and quartiles, and a test-suite
  interface that aborts, with the reason, the tests IRIS SQL cannot evaluate.
- **dbt lineage**: through the existing native dbt ingestion and the `dbt-iris` adapter.
- **UI and TLS**: the connection form and its help panel, the service icon, and the TLS fields (CA, certificate, key)
  mapped to the driver.

The change is the connection schema, the test-connection definition, the server's connection converter, the Python
source under `ingestion/.../database/iris/`, the profiler registry and median hooks, the UI registration, and the
`iris` extra.

### The driver is an optional extra

The connector uses InterSystems' official driver (`intersystems-irispython`) and SQLAlchemy dialect
(`sqlalchemy-intersystems-iris`). Both are under InterSystems' own terms, which are not an open-source licence, so
they enter only through the optional `iris` plugin entry of `ingestion/setup.py` (`pip install "openmetadata-ingestion[iris]"`).
They are never vendored and are not a core dependency. Python files carry OpenMetadata's header.

Like `hdbcli` and `teradatasql`, which are also under their vendors' own terms, the driver also lands in the `all`,
`all-dev-env` and `slim` extras, because `setup.py` builds those from every plugin that is not on its exclusion
lists. OpenMetadata's own test environments install `all`, so this keeps the connector's tests running in your CI.
If you prefer `iris` on those lists, as `db2` is, say so and we will change it; the connector then stops with a
message that names the missing extra.

### The service icon

The service icon (`service-icon-iris.svg`) is the InterSystems mark, a trademark of InterSystems that Apache-2.0 does not
cover; `service-icon-iris.LICENSE.md` next to it says so. If you would rather ship a neutral icon, say so and we will
replace it.

### Supported versions

OpenMetadata 2.1.1. IRIS 2026.1 (extended maintenance), 2026.3 (continuous delivery) and the 2026.x preview.

### How it was tested

- Unit tests under `ingestion/tests/unit/topology/database/test_iris*.py`, with no IRIS.
- Integration tests under `ingestion/tests/integration/iris/`, against IRIS Community containers loaded with one shared
  fixture set, on every release track (`latest-em`, `latest-cd`, `latest-preview`) with three logins: an
  administrator, a `SELECT`-only reader, and a reader with the class-dictionary grant. That is nine cells per run.
- The metadata, profiler, data-quality, dbt-lineage and TLS paths are each exercised end to end.
- A local demo (OpenMetadata with a sample IRIS) walks through the help panel, Test connection, ingestion, profiling
  and dbt lineage: [demo](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/demo/README.md).
  A screen recording of it: https://youtu.be/rUEN6D7BZRc.

### Known gaps

Each gap is in IRIS, its driver, its dialect or the dbt adapter, has a reproduction, and has an entry in the
[gap report](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md). The connector's behaviour is described in each entry. The ones a user may meet:

- Random sampling is not random, because IRIS SQL has no random function ([GAP-014](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-014--no-random-function-in-iris-sql)).
- The median and quartiles are discrete percentiles, because IRIS SQL has no percentile function ([GAP-015](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-015--no-percentile-function-in-iris-sql)).
- There is no histogram, because IRIS rejects `.` in a delimited identifier ([GAP-016](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-016--a-delimited-identifier-cannot-contain-)).
- Stream columns are not profiled ([GAP-017](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-017--aggregate-and-scalar-functions-are-not-supported-on-stream-columns)).
- The "in set", "not in set" and "unique" tests abort on stream columns ([GAP-018](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-018--in-like-and-group-by-ignore-the-content-of-stream-values)).
- The regular-expression tests abort, because IRIS SQL has no regular-expression predicate ([GAP-019](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-019--no-regular-expression-predicate-in-iris-sql)).
- A table the login holds no privilege on is not listed, and the connector cannot tell ([GAP-003](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-003--objects-invisible-to-a-login-cannot-be-detected-by-that-login)).
- The Connection Options field has no effect, because the dialect ignores the URL query ([GAP-023](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-023--the-official-dialect-ignores-the-url-query-so-connectionoptions-has-no-effect)).
- A dbt `view` model is a table in OpenMetadata ([GAP-021](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-021--dbt-iris-materializes-view-models-as-tables)).

### Notes for reviewers

- The repository above is where the connector is developed, as an overlay on a pinned OpenMetadata release. This pull
  request is built from it with one command, so a change you ask for is made there and the branch is rebuilt.
- GitHub may hold the checks of this pull request until a maintainer approves the workflow run, as it does for
  first-time contributors.
- The connector's user page is not in this pull request. The help panel is. We would like to know where the page
  should go.
