# Pull request description

The text of the pull request against `open-metadata/OpenMetadata`. Copy everything below the line. It follows the
order of OpenMetadata's `.github/pull_request_template.md`. The links to the gap report are absolute because the
report is not part of OpenMetadata's tree. The repository's own [checklist](pre-open-checklist.md) must be complete
before this is posted.

Before you open it:

- **Open the pull request as a Draft and keep it a Draft until the screen recording is uploaded.** OpenMetadata
  requires a GitHub-hosted video for a UI change; a link to another site does not replace it. Drag the `.mp4` into the
  description where the marker `<!-- UPLOAD THE MP4 HERE -->` is, then remove the marker and mark the pull request
  ready.
- The issue, [#21743](https://github.com/open-metadata/OpenMetadata/issues/21743), must be in the **Shipping**
  project with Status, Source, Priority, Domain and Release set. If you cannot set them, say so in the pull request.
- Push only the branch `feature/iris-connector` (commit `38451bf`, built by `make om-branch` on OpenMetadata `main` at
  `5769fe5`) to your fork. If `main` has moved, run `make om-branch` again and push the new commit; the text below
  does not change.
- GitHub holds the checks of a first pull request until a maintainer approves the workflow run. Ask in Slack
  `#contributor` if it waits.

---

**Title** (the title field, not the body): `Fixes 21743: Add an InterSystems IRIS database connector`

### Describe your changes:

Fixes #21743

I added the InterSystems IRIS database connector, because the issue asks for IRIS support and there was no way to
catalog, profile or trace the lineage of IRIS data in OpenMetadata. The issue also mentions HealthConnect. This pull
request does not cover it. Whether the issue stays open for it is the maintainers' decision.

What it adds:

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

Supported versions: IRIS 2026.1 (extended maintenance), 2026.3 (continuous delivery) and the 2026.x preview. The
connector was built and tested against OpenMetadata 2.1.1, and this branch is built on `main` at `5769fe5`.

#
### Type of change:

- [x] New feature

#
### High-level design:

The connector is an in-tree source on `CommonDbSourceService`, like the other SQLAlchemy database connectors. The
change is the connection schema, the test-connection definition, the server's connection converter, the Python source
under `ingestion/.../database/iris/`, the profiler registry and median hooks, the UI registration, and the `iris`
extra. The rest of the diff is generated from the schema (UI files and Python models).

**The driver is an optional extra.** The connector uses InterSystems' official driver (`intersystems-irispython`) and
SQLAlchemy dialect (`sqlalchemy-intersystems-iris`). Both are under InterSystems' own terms, which are not an
open-source licence, so they enter only through the optional `iris` plugin entry of `ingestion/setup.py`
(`pip install "openmetadata-ingestion[iris]"`). They are never vendored and are not a core dependency. Python files
carry OpenMetadata's header. The rule is recorded in
`docs/decisions/2026-12-17-the-iris-driver-is-an-optional-extra-also-in-the-aggregate-extras.md` and cited next to the
`iris` entry in `ingestion/setup.py`.

Like `hdbcli` and `teradatasql`, which are also under their vendors' own terms, the driver also lands in the `all`,
`all-dev-env` and `slim` extras, because `setup.py` builds those from every plugin that is not on its exclusion
lists. OpenMetadata's own test environments install `all`, so this keeps the connector's tests running in your CI.
If you prefer `iris` on those lists, as `db2` is, say so and we will change it; the connector then stops with a
message that names the missing extra.

**Alternative considered:** a custom connector kept outside OpenMetadata. It has no dedicated UI form, no IRIS icon
and no typed Test Connection, so it was not chosen.

**Compatibility:** the change only adds. It adds one service type (`Iris`) to the database service schema, one
connection schema, and one nested entry for `IrisConnection` in the server's `ClassConverterFactory` (`authType` and
`sslConfig`, as for other connections; no converter class of its own). No existing type changes. Five more records in
`docs/decisions/` state the connector's rules: the default schema filter, one Namespace per service, warnings instead
of failures, the dialect state preset, and the column type table.

**The service icon.** The service icon (`service-icon-iris.svg`) is the InterSystems mark, a trademark of InterSystems
that Apache-2.0 does not cover; `service-icon-iris.LICENSE.md` next to it says so. If you would rather ship a neutral
icon, say so and we will replace it.

#
### Tests:

#### Which test layer and why

Unit tests for the connector's own logic, which need no IRIS. Integration tests against real IRIS for what only IRIS
can answer: the type map, the sampler, the profiler, the data-quality tests, the dbt lineage and TLS. For the server's
secret masking, OpenMetadata's own `NestedSecretConverterCoverageTest`.

#### Use cases covered

- A user adds an IRIS service from the UI, runs Test connection, ingests metadata, profiles tables and runs data
  quality tests.
- A login with only `SELECT` on a schema catalogs it; a missing optional grant gives a warning, not a failure.
- A wrong password, host, port or Namespace fails Test connection on the access step.
- The service's password comes back masked from the API.
- dbt lineage is read through OpenMetadata's dbt ingestion.

#### Unit tests

- [x] I added unit tests for the new logic.
- Files: `ingestion/tests/unit/topology/database/test_iris*.py` (11 files). On this branch: 236 passed.
- Coverage on the changed classes was not measured.

#### Backend integration tests

- [ ] I added integration tests in `openmetadata-integration-tests/`. No: the only server change is the secrets
  converter, covered by `NestedSecretConverterCoverageTest`, which I ran on this branch
  (`mvn package -pl openmetadata-service -am -Dtest=NestedSecretConverterCoverageTest`): 2 tests, 0 failures.

#### Ingestion integration tests

- [x] I added ingestion integration tests for the connector: `ingestion/tests/integration/iris/`. They run against
  IRIS Community containers loaded with one shared fixture set, on every release track (`latest-em`, `latest-cd`,
  `latest-preview`) with three logins: an administrator, a `SELECT`-only reader, and a reader with the class-dictionary
  grant. That is nine cells per run, and they are green in the connector's own repository.
- [ ] I ran them against this branch's tree. No: they run in the connector's repository, on the overlay that builds
  this branch. The merge queue runs `tests/integration/`.

#### Playwright (UI) tests

- [ ] I added Playwright tests. No. The UI change is a service registration, a form and a help panel; I checked it by
  hand (below). I did not run the specs the impact map selects.

#### Manual testing performed

1. Started the demo of the connector's repository: `make demo-up`, then `make demo-seed` (a sample IRIS with fixture
   data).
2. Logged in, **Settings > Services > Databases > Add New Service**, chose **InterSystems Iris**, read the help panel,
   and ran **Test Connection**. With the demo's least-privilege login, three of the four capability checks pass and the
   optional `GetClassDictionary` shows a warning, because that login has no grant on the class dictionary; ingestion
   works without it.
3. Ran the metadata ingestion, the profiler and the dbt workflow of the demo. The metadata and dbt runs finish with no
   errors. The profiler finishes with the two known stream-column errors ([GAP-017](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-017--aggregate-and-scalar-functions-are-not-supported-on-stream-columns)).
4. Opened the service and the ingested tables: columns, `VECTOR` types, view lineage and dbt lineage.

The step-by-step is in the
[demo](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/demo/README.md). The demo
runs the connector in OpenMetadata 2.1.1 images built from the connector's repository, not this branch on `main`. The
branch's own checks (`make om-branch`: generated files current, formats, licence headers, the connector's unit tests
and `basedpyright`) all pass.

#
### UI screen recording:

<!-- UPLOAD THE MP4 HERE -->

- Recorded commit: `4beacb0` of the connector's repository (the demo's overlay and patches are the same as at the
  last UI change).
- Start: `make demo-up` (OpenMetadata, ingestion, Postgres, Elasticsearch and IRIS; all healthy before the
  recording).
- Sample data: `make demo-seed` (the demo's IRIS fixture schemas), then the metadata, profiler and dbt ingestions of
  the demo.
- Shown: Add New Service and the InterSystems Iris card, the connection form and help panel, Test Connection, the
  ingestion, the ingested tables, and the dbt lineage.
- The same recording is also on YouTube: https://youtu.be/rUEN6D7BZRc.

#
### Checklist:

- [x] I have read **CONTRIBUTING.md** (the pre-review gate) and the contributor docs.
- [x] My PR title is `Fixes <issue-number>: <short explanation>`.
- [x] My PR is linked to a GitHub issue via `Fixes #<issue-number>` above.
- [ ] I have commented on my code, particularly in hard-to-understand areas. Not claimed.
- [x] For JSON Schema changes: no migration scripts. The change only adds a service type (an enum value and a `oneOf`
  reference in `databaseService.json`) and one new connection schema; I checked the branch's diff, which has no
  migration or bootstrap file.
- [ ] For a UI feature: a GitHub-hosted recording with build and health evidence. The recording is above once the
  `.mp4` is uploaded; until then this stays unticked and the pull request stays a Draft.
- [x] I have added tests (unit and ingestion integration) and listed them above. No Playwright test.
- [ ] Self-review against `REVIEW.md`. Not done.
- [ ] Decision check. Not done; the open points are the extras lists and the icon, both named above for you to decide.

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
- The Python check `check_ruff_suppressions.py` (the G004 logging-debt guard) is red on `main` itself, with the same
  331 findings before and after this change and none in the connector's files. If `py-checkstyle` reports it, that is
  why.
- The connector's user page is not in this pull request. The help panel is. We would like to know where the page
  should go.
