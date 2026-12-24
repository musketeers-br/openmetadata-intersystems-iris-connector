# InterSystems IRIS connector for OpenMetadata

Adds InterSystems IRIS as a database service type in [OpenMetadata](https://open-metadata.org): metadata
ingestion, profiler and data quality, and dbt lineage, with a connection form and a help panel in the UI.
It targets **OpenMetadata 2.1.1** and IRIS **2026.1** (extended maintenance), **2026.3** (continuous delivery)
and the 2026.x preview.

The repository is an overlay on a pinned OpenMetadata release (`openmetadata.version`). It holds only the
connector's own files and edits; nothing from OpenMetadata is copied except its licence text. The aim is to
contribute the connector to OpenMetadata itself (see [Upstream](#upstream)).

## What it does

- **Metadata** (spec 002): schemas, tables, views, columns, keys and descriptions; view definitions and view lineage.
- **Types** (spec 003): one type map for every IRIS type, including `VECTOR`, `LONGVARCHAR`, and stream columns.
- **VECTOR enrichment** (spec 004): element type and dimension, with an optional grant.
- **Least privilege** (spec 005): a login with `SELECT` only works; what a missing grant takes away is reported as a warning.
- **Profiler and data quality** (spec 006): row and column metrics, quantiles, sampling, and the tests that IRIS SQL can run.
- **dbt lineage** (specs 007 and 014): through OpenMetadata's own dbt ingestion and the `dbt-iris` adapter (tested with 2.1.0).
- **UI, docs, TLS and demo** (spec 008): the help panel, the connection form's TLS fields, the docs and a local demo.

## Install

The connector uses InterSystems' official driver and dialect, which come with an optional extra of the
ingestion package:

```bash
pip install "openmetadata-ingestion[iris]"
```

These two packages are under InterSystems' own terms (the InterSystems External Repository Terms of Use), which
are not an open-source licence. That is why they are an extra and are never vendored or part of the base package
([ADR-0003](docs/adr/0003-driver-optional-extra.md)). Read the terms before you install it.

Then add an **IRIS** service in OpenMetadata, or use a YAML workflow. Step by step:
[docs/connector/iris/](docs/connector/iris/index.md) (UI) and [yaml.md](docs/connector/iris/yaml.md) (YAML).

## Try it

`make demo-up` starts a local OpenMetadata and a sample IRIS, and the guide walks through the help panel, Test
connection, ingestion, profiling and dbt lineage in about 30 minutes: [demo/README.md](demo/README.md). It needs
Docker with 8 GB of memory and about 13 GB of disk. Every credential in the demo is throwaway.

## Logins and grants

One login with `SELECT` on the schemas to catalog is enough for metadata, the profiler, the tests and view
lineage. It needs no role and no write privilege. Two optional grants on the class dictionary add the `VECTOR`
element type and the dialect's full reflection. The table of grants, and what each one lacks without it, is in
[Requirements](docs/connector/iris/index.md#grants).

## Limitations

Every gap has an entry in [GAP-REPORT.md](GAP-REPORT.md) with a reproduction, the connector's
behaviour and the way around it. The ones you may meet:

- Profiler: random sampling is not random ([GAP-014](GAP-REPORT.md#gap-014--no-random-function-in-iris-sql)), quartiles are
  discrete percentiles ([GAP-015](GAP-REPORT.md#gap-015--no-percentile-function-in-iris-sql)), there is no histogram
  ([GAP-016](GAP-REPORT.md#gap-016--a-delimited-identifier-cannot-contain-)), and stream columns are not profiled
  ([GAP-017](GAP-REPORT.md#gap-017--aggregate-and-scalar-functions-are-not-supported-on-stream-columns)).
- Data quality: the regular-expression tests abort ([GAP-019](GAP-REPORT.md#gap-019--no-regular-expression-predicate-in-iris-sql)),
  and so do the "in set", "not in set" and "unique" tests on stream columns
  ([GAP-018](GAP-REPORT.md#gap-018--in-like-and-group-by-ignore-the-content-of-stream-values)).
- A table the login holds no privilege on is not listed, and the connector cannot tell
  ([GAP-003](GAP-REPORT.md#gap-003--objects-invisible-to-a-login-cannot-be-detected-by-that-login)).
- `VECTOR` columns show as `VARCHAR` without the optional class-dictionary grant
  ([GAP-002](GAP-REPORT.md#gap-002--vector-element-type-and-dimension-need-select-on-dictionarycompiledproperty)).
- The Connection Options field has no effect ([GAP-023](GAP-REPORT.md#gap-023--the-official-dialect-ignores-the-url-query-so-connectionoptions-has-no-effect)).
- TLS settings are per process ([GAP-024](GAP-REPORT.md#gap-024--the-driver-takes-tls-only-from-a-settings-file-named-by-a-process-wide-variable-and-does-not-check-the-host-name-by-default)).
- dbt: tested with dbt-iris 2.1.0 (dbt-core 1.10 or later, Python 3.10 or later). With dbt-iris 1.9.x a `view` model is a
  table in OpenMetadata ([GAP-021](GAP-REPORT.md#gap-021--dbt-iris-materializes-view-models-as-tables)) and the adapter
  vendors its own driver copy ([GAP-022](GAP-REPORT.md#gap-022--dbt-iris-vendors-an-unversioned-copy-of-the-driver-instead-of-depending-on-it)); both are
  resolved in 2.x on the tracks tested.

The full table is in the [connector docs](docs/connector/iris/index.md).

## Reporting a problem

Open an issue in this repository's issue tracker. Say the OpenMetadata and IRIS versions, the login's grants,
and the log line (the warnings of the connector start with `IRIS-`).

## Upstream

The connector's pull request to OpenMetadata is open for review:
[open-metadata/OpenMetadata#40929](https://github.com/open-metadata/OpenMetadata/pull/40929) (it fixes issue 21743). The plan and the checklist are in
[docs/release/](docs/release/).

## Layout

| Path | What it holds |
|---|---|
| `overlay/` | New OpenMetadata files, at their OpenMetadata paths |
| `patches/` | Edits to existing OpenMetadata files, one git patch per file, named by path with `/` as `__` |
| `openmetadata.version` | The pinned OpenMetadata release |
| `scripts/`, `Makefile` | The commands below |
| `specs/`, `.specify/`, `docs/adr/` | Spec Kit specs, constitution and architecture decisions |
| `docs/` | The connector docs (`docs/connector/iris/`), the release documents and the upstream inventory |
| `demo/` | A local OpenMetadata with a sample IRIS |
| `GAP-REPORT.md` | Gaps in IRIS, its driver and dialect, each with a reproduction |
| `fixtures/iris/` | Shared IRIS test fixtures: container start, loader entry point, fixture tests |
| `.github/workflows/` | The CI matrix (`iris-matrix.yml`) |
| `.om/` | Git-ignored working tree, rebuilt by `make om-import` |

## Working on the connector

`om-import` installs OpenMetadata's `dev` profile (`make install_dev`: pytest, ruff and the project, without the heavier test extras and without the iris driver); see `specs/000-connector-foundation/research.md`.

Requirements: git, GNU make, `uv`, Docker (a containerized ANTLR generates the models, so no local JDK),
Python 3.11 (provisioned by `uv`).

```bash
make om-import    # clone OpenMetadata at the pinned tag into .om/, add overlay/, apply patches/, install and generate
make om-export    # write your edits in .om/ back to overlay/ and patches/ (run before every commit)
make om-check     # om-import then om-export must change nothing
make om-ui-codegen  # regenerate the committed UI schema and TypeScript files in a Node container (after a schema change)
make om-image     # build the OpenMetadata server and ingestion images that know Iris (Docker needs 10-12 GB of memory; stop other containers first)
```

Edit inside `.om/`. A commit without `make om-export` loses the work on the next `om-import`, and
`om-import` refuses to run over changes that were not exported (`FORCE=1` discards them).

To build the branch for the upstream pull request from `overlay/` and `patches/`:

```bash
make om-branch                                  # on the current OpenMetadata main; writes om-branch-report.md
make om-branch OM_BASE=<tag or commit>          # on another base
```

It needs `overlay/`, `patches/` and `patches-upstream/` committed, never touches `.om/`, and does not push. A patch
that no longer applies to `main` gets a reviewed copy rebased on `main` in [`patches-upstream/`](patches-upstream/README.md),
under the same name. The inputs, the outputs and the exit codes are in
[the contract](specs/009-release-upstream/contracts/om-branch.md); the routine for keeping the pull request alive is in
[docs/release/maintenance.md](docs/release/maintenance.md).

Before exporting, format the touched modules inside `.om/` (`make py_format` in `.om/ingestion`,
`mvn spotless:apply` and the UI formatters for Java and UI files).

## Running tests

Tests run against IRIS Community containers (`containers.intersystems.com/intersystems/iris-community`)
loaded with one shared fixture set. CI runs every release track (`latest-em`, `latest-cd`,
`latest-preview`) with every login (`admin`, `reader`, `reader_dict`); locally you run one cell at a
time. The examples use host port 11972, because 1972 is often taken by another IRIS.

**One cell, one command** (needs `make om-import` once; it also installs the test dependencies, the
`iris` extra and `testcontainers`, into `.om/env`, the connector's interpreter):

```bash
make test-cell TAG=latest-em LOGIN=reader                  # start omd-test-iris-latest-em, load the fixtures, run the tests
make test-cell TAG=latest-cd LOGIN=reader_dict PORT=11974  # another track at the same time needs another port
make iris-down TAG=latest-em                               # remove the container
```

`test-cell` runs, from `.om/ingestion`, `../env/bin/python -m pytest tests/integration/iris -m iris -rs`
with `IRIS_HOST`, `IRIS_PORT`, `IRIS_TAG` and `IRIS_LOGIN` set. The connector's tests always run from
`.om/ingestion`, as OpenMetadata's own do. Unit tests need no IRIS:
`cd .om/ingestion && ../env/bin/python -m pytest tests/unit/topology/database/test_iris*.py`.

**Automatic single instance.** Without `IRIS_HOST`, the integration tests start one `latest-em`
container themselves (or `IRIS_TAG`), load the fixtures, run, and remove it:

```bash
cd .om/ingestion && IRIS_LOGIN=reader ../env/bin/python -m pytest tests/integration/iris -m iris -rs
```

**The fixture loader and its tests** need only a plain Python 3.11 venv:

```bash
python -m venv .venv && .venv/bin/pip install -r fixtures/iris/requirements.txt
fixtures/iris/start-iris.sh latest-em 11972 omd-test-iris-latest-em   # start, wait, unexpire; prints digest and $ZVERSION
IRIS_PORT=11972 .venv/bin/python fixtures/iris/seed.py                # load, then self-check
IRIS_HOST=127.0.0.1 IRIS_PORT=11972 .venv/bin/python -m pytest fixtures -q
.venv/bin/python fixtures/iris/check_dialect.py                       # fails if the community sqlalchemy-iris is installed
```

`seed.py` exits 0 with `FIXTURES OK v<N>`, 1 when the self-check fails (it names the object, the
expected and the actual value), 2 when IRIS is unreachable or not prepared (run `start-iris.sh`), and
3 when a statement fails. It is idempotent. Its source is
`overlay/ingestion/tests/integration/iris/data/seed.py`, which also holds the catalog tests assert
on (`LOGINS`, `EXPECTED`); `fixtures/iris/seed.py` runs it.

**dbt artifacts** (spec 007). The dbt lineage tests read three committed artifacts built from the sample project in
`fixtures/dbt/`. After `make iris-up iris-seed`, `make dbt-artifacts` rebuilds them and `make om-export` copies them
into `overlay/`. dbt runs in its own environment, `fixtures/dbt/.venv`, never in `.om/env`; CI uses the committed
artifacts and never runs dbt. Part B of `test_dbt.py` needs an OpenMetadata server built from the overlay and skips
without `OM_HOST_PORT` and `OM_JWT`. See `fixtures/dbt/README.md`.

Rules for tests: branch on `iris_cell.is_admin` and `iris_cell.has_dict_grant`, never on login names;
create objects only in the `Scratch` schema and never touch `Scratch.Keep`; never create users or
grants; change the instance's TLS settings only through the `iris_tls` fixture, which turns optional
TLS on for the `latest-em` cells and restores the settings at the end. A new case goes into the shared
fixtures, reviewed by the fixture owner.

## Licensing

- The repository root is Apache-2.0 (`LICENSE`).
- Everything under `overlay/ingestion/` and the patches to `ingestion/` files follow the Collate
  Community License 1.0 (text in `overlay/ingestion/LICENSE`); Python files there keep OpenMetadata's
  license header.
- The InterSystems driver and dialect are never vendored. The connector only references them through
  the optional `iris` extra of the ingestion package (`pip install "openmetadata-ingestion[iris]"`),
  which is under InterSystems' own terms.
- The service icon (`service-icon-iris.svg`) is the InterSystems mark, a trademark of InterSystems that is not
  under this repository's Apache-2.0 licence; it only identifies the IRIS service type. Its origin and terms are
  recorded in `service-icon-iris.LICENSE.md` next to it.
