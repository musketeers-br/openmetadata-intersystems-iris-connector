# Data Model: Upstream review fixes

No stored data. These are the files and rules the spec defines.

## The six records

Filenames `docs/decisions/2026-12-17-<slug>.md` (one shared date: the day they are written; change all six together
if that day is not 2026-12-17). Each follows OpenMetadata's format (`Status`, `Revisions`, `Deciders`, `Guard`,
`Related`; `Context`, `Decision`, `Consequences`) and stays under about 40 lines.

| # | Slug | Rule it states (the facts to carry) | Cited from | Guard |
|---|---|---|---|---|
| 1 | `the-iris-driver-is-an-optional-extra-also-in-the-aggregate-extras` | The driver `intersystems-irispython` and the dialect `sqlalchemy-intersystems-iris` install only through the `iris` extra and the `all`, `all-dev-env` and `slim` aggregates; never a core dependency, never vendored; their licence is InterSystems' own. `slim` ships in images, so changing it needs a new record | `ingestion/setup.py` (the `iris` entry) | `reviewer`, plus the `make om-branch` driver check |
| 2 | `the-iris-default-schema-filter-yields-to-the-pipelines-schema-filter` | The connection's default `schemaFilterPattern` (excludes `^%`, `^INFORMATION_SCHEMA$`, `^Ens`) applies only when the pipeline's filter is empty; a pipeline pattern replaces it entirely, never merged; `apply_default_schema_filter` serves both the metadata and the lineage source | `metadata.py`, `lineage.py`, the connection schema description | the connector's unit tests of the filter |
| 3 | `one-iris-service-is-one-namespace-and-the-namespace-is-the-database` | One service connects to exactly one IRIS Namespace; that Namespace is the Database name, verbatim and case-preserved, and so part of every FQN (`service.<Namespace>.<schema>.<table>`); `get_database_names` yields it; the URL carries it as the database part | `metadata.py`, `connection.py` | the unit test of the database name and the URL |
| 4 | `iris-access-gaps-and-unsupported-features-are-warnings-never-failures` | What the login cannot read, and what IRIS does not support, is reported as a status warning with one fixed prefix (`IRIS-ACCESS`, `IRIS-UNKNOWN-TYPE`, `IRIS-VECTOR-GRANT`, `IRIS-VECTOR-PARAMS`, `IRIS-PROFILER-UNSUPPORTED`), once per kind per run, and the run goes on; it is never a failure. Percentage sampling below 100% (no random function in IRIS SQL) and randomized sampling skip or degrade as stated; the table is skipped, nothing is computed on a substitute | `metadata.py`, `types.py`, `sampler.py`, `test_suite_interface.py` | the sampler, access and type unit tests |
| 5 | `the-iris-dialect-state-is-preset-from-plain-sql-reads` | Two attributes the official dialect already defines are set before the first connection: `server_version_info` from a plain `$ZVERSION` read, and the dictionary-access flag from a real read of the dictionary, because the dialect's own version read needs an execute privilege and its privilege probe is true for every login; one function, no SQL rewriting, no patching of the dialect; removed when the dialect is fixed; the two limitations may be linked by the URL of the public gap report | `connection.py` | `test_iris.py` and `test_iris_access_guard.py` |
| 6 | `iris-column-types-come-from-one-table-and-vector-is-optional-enrichment` | Column types are chosen from the catalog's raw `DATA_TYPE` through one type table, not from the dialect's reflected type; VECTOR is reported as `varchar` by the catalog and is enriched from the class dictionary only when the login can read it, shown as an array of the element type; without the grant the column is a VARCHAR with one warning | `types.py`, `queries.py`, `metadata.py` | `test_iris_types.py`, `test_iris_vector.py` |

Sources for the facts: this repository's `docs/adr/` (0004, 0006, 0007, 0008, 0009, 0015, 0016), the code, and the
public gap report. The records restate them; they do not link to private places.

## Forbidden tokens in files the branch adds

Case-sensitive patterns, scanned over everything in `overlay/` except `ingestion/LICENSE`:

| Token | Pattern |
|---|---|
| decision numbers of this repository | `ADR-\d{4}` |
| spec numbers | `\bspec \d{3}\b`, `\bSpec \d{3}\b`, `specs/\d{3}` |
| gap ids | `GAP-\d{3}` |
| research and requirement ids | `research R\d+`, `\b(FR\|SC)-\d+`, `SPIKE-\d+` |
| other repositories and process | the name of the planning repository, `constitution`, `Spec Kit` |

Allowed: `ADR:<date>-<slug>` that resolves to `overlay/docs/decisions/<date>-<slug>.md`; a URL of the public gap
report inside `overlay/docs/decisions/*.md` only.

## The ten cited strings (not comments or docstrings)

| File | Line | What it is |
|---|---|---|
| `tests/unit/topology/database/test_iris.py` | 289 | an assertion message that names two gap ids |
| `tests/unit/topology/database/test_iris_access_guard.py` | 29 | a test description string citing a record |
| `tests/integration/iris/data/seed.py` | 38, 39, 40, 42, 43, 45, 47 | seed-version notes that cite spec numbers |
| `src/.../iris/types.py` | 61 | a note in the type table that renders into the docs page (`make docs-types`) |

The syntax-tree proof sets these strings aside; `make docs-check` covers the `types.py` one.

## The nested converter entry

`ClassConverterFactory.NESTED_CONFIG_CONVERTERS` gets, for `IrisConnection`: `authType` → `basicAuth`,
`sslConfig` → `ValidateSSLClientConfig`. The two imports already exist in the file; the `IrisConnection` import stays.
The line in the converter map and the file `IrisConnectionClassConverter.java` go.

## State transitions

Branch: `run 3 (38451bf) → edits in .om → om-export → commit (user's call) → make om-branch (run 4) → force-push
(user) → reply (user)`. Each record: `written → exported → carried by the branch → cited`.
