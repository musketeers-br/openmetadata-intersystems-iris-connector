# InterSystems IRIS

| Feature | Supported |
|---|---|
| Metadata, view definitions, view lineage | yes |
| Profiler and data quality | yes (see [Related features](#related-features)) |
| dbt | yes, through OpenMetadata's native dbt ingestion |
| Query usage, stored procedures | no |

This page covers the connector in the OpenMetadata UI. [yaml.md](yaml.md) covers the same flow with YAML files.

## Requirements

- OpenMetadata 2.1.1, and an IRIS instance of 2026.1 (extended maintenance), 2026.3 (continuous delivery) or the
  2026.x preview. These are the tracks the connector is tested against.
- The connector uses InterSystems' official driver and dialect, installed with the `iris` extra:

  ```bash
  pip install "openmetadata-ingestion[iris]"
  ```

  These two packages are distributed under the InterSystems External Repository Terms of Use, which is not an
  open-source licence, so they are an optional extra and never part of the base package or vendored
  ([ADR-0003](../../adr/0003-driver-optional-extra.md)). Read the terms before you install the extra.

### Grants

Create one login for OpenMetadata, then grant what the features you use need. The examples use the login
`omd_ingest` and the schema `Sales`; repeat a grant for each schema to catalog.

```sql
CREATE USER omd_ingest IDENTIFIED BY "<password>"
```

| Feature | Grant | Without it |
|---|---|---|
| Metadata: schemas, tables, views, columns, types, keys, descriptions | `GRANT SELECT ON SCHEMA Sales TO omd_ingest` | the schema's objects are not listed |
| View definitions and view lineage | the same `SELECT` | — |
| Profiler | the same `SELECT` | the table gets one `IRIS-ACCESS: cannot read profile of …` warning and is not profiled |
| Data-quality tests | the same `SELECT` | the table's tests are not run, with the same warning |
| dbt lineage | none in IRIS (the dbt artifacts are read outside IRIS) | — |
| VECTOR element type and dimension (optional) | `GRANT SELECT ON %Dictionary.CompiledProperty TO omd_ingest` | VECTOR columns are cataloged as `VARCHAR`, with one `IRIS-VECTOR-GRANT` hint per run |
| The dialect's full reflection: calculated columns, index details (optional, independent of the one above) | `GRANT SELECT ON %Dictionary.PropertyDefinition TO omd_ingest` | ingestion works; the optional Test Connection step `GetClassDictionary` reports the grant |

The `SELECT` can also be granted table by table; then only those tables are cataloged. A table-level `REVOKE` does not override a schema-level `GRANT SELECT ON SCHEMA`: to hide one table, grant table by table instead. Nothing else is needed:
no role and no write privilege.

**VECTOR columns.** IRIS's SQL catalog reports them as `VARCHAR`. With the optional `CompiledProperty` grant the
connector reads the element type and dimension from the class dictionary, so `Embedding VECTOR(DOUBLE, 384)` is
cataloged as `ARRAY` of `DOUBLE`, and a column inherited from a superclass is cataloged the same way. A `VECTOR`
declared without an element type is `DOUBLE`. A view's VECTOR columns stay `VARCHAR`. The grant shows class and
property names of the whole Namespace, not data. The two optional grants are independent: neither gives what the
other gives.

## Metadata ingestion

1. In OpenMetadata, go to **Settings → Services → Databases → Add New Service** and choose **IRIS**.
2. Fill the connection form. The panel on the right explains each field as you click it: see the
   [help text](../../../overlay/openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md) for the
   same content.
   - **Host Port**: `host:1972`, the superserver port, not the web port 52773;
   - **Username** and **Password**: the login above;
   - **Namespace**: one service is one Namespace (see below).
3. Click **Test Connection**. Its steps are `CheckAccess` (reach the Namespace and authenticate), `GetSchemas`, `GetTables` (at least one table or view is visible), `GetViews`, and the optional `GetClassDictionary` (the `PropertyDefinition` grant above).
4. Add a metadata ingestion, keep the defaults (system schemas are excluded), and deploy.

## Scheduling

An ingestion runs once, or on a schedule you set when you add it (hourly, daily, weekly or a cron expression).
Metadata, profiler, data-quality and dbt ingestions are scheduled separately.

## Related features

All three run as workflows; see [yaml.md](yaml.md) for the files.

### Profiler

Set the profiler's `threadCount` to 5 or less. Without it, the profiler opens up to 20 sessions and IRIS Community
runs out of licenses (`Unable to allocate a license`), which loses metrics.

**Sampling.** A percentage below 100 skips the whole table, so a service-level percentage default profiles
nothing on IRIS, unless the table's profile query supplies the rows. A skipped table is a warning, not a failure, so it does not
count against the run's success threshold. Use a row count instead. A randomized row count runs unrandomized (the first `n` rows, one
warning per run) ([GAP-014](../../../GAP-REPORT.md#gap-014--no-random-function-in-iris-sql)).

| Metric or test | IRIS |
|---|---|
| Row count, column count, nulls, distinct and unique counts, min, max, mean, sum, standard deviation, lengths | supported |
| Median and quartiles | supported, as discrete percentiles |
| Histogram | not supported ([GAP-016](../../../GAP-REPORT.md#gap-016--a-delimited-identifier-cannot-contain-)) |
| Stream columns (`TEXT`, `BLOB`) | not supported: exclude them in the table's profiler settings ([GAP-017](../../../GAP-REPORT.md#gap-017--aggregate-and-scalar-functions-are-not-supported-on-stream-columns)) |
| VECTOR columns | skipped when cataloged as `ARRAY`; with `VARCHAR` their metrics fail, so exclude them |
| Table tests (row and column counts, column names, custom SQL) | supported |
| Column tests (not null, between, lengths, in set, missing count, unique) | supported on non-stream columns; "in set", "not in set", "unique", "missing count" and "value lengths" abort on streams |
| Regex tests | aborted: IRIS has no regular-expression predicate |

An aborted test ends with an `Aborted` result and its reason, never with a pass or fail. A table the login can
list but not read gets one `IRIS-ACCESS: cannot read profile of <Schema>.<Table>` warning and is not profiled.

### Data quality

The same `SELECT` is all the login needs. The table above lists what runs on IRIS. A table the sampler skips (a percentage
sample below 100, or no `SELECT`) gets a warning and no failure, and its test cases keep their previous results.

### dbt

dbt runs in its own environment; OpenMetadata reads its three artifacts (`manifest.json`, `catalog.json` and
`run_results.json`) and attaches lineage, descriptions and tests to the tables already ingested.

- In the dbt-iris profile, set `namespace:` to the Namespace the IRIS service connects to. It becomes the dbt
  `database`, and that is what makes the models match the tables.
- **Tested with dbt-iris 2.1.0**, which needs dbt-core 1.10 or later and Python 3.10 or later. Run dbt in its own
  environment and pin `dbt-core` and `dbt-adapters`. dbt-iris 2.x declares the official `intersystems-irispython` as its own
  dependency, so install nothing else for the driver ([GAP-022](../../../GAP-REPORT.md#gap-022--dbt-iris-vendors-an-unversioned-copy-of-the-driver-instead-of-depending-on-it),
  resolved in dbt-iris 2.x).
- A `view` model is created as a real view in IRIS, and OpenMetadata shows it as a view
  ([GAP-021](../../../GAP-REPORT.md#gap-021--dbt-iris-materializes-view-models-as-tables), resolved in dbt-iris 2.x). A
  `materialized_view` model builds a table by default.
- dbt-iris 1.9.x was not tested again. The connector reads only the three artifacts, so an older adapter that writes
  `database = <Namespace>` is expected to work, but on it a `view` model is a table and the adapter vendors its own copy
  of the driver, so do not install the official driver beside it.
- The ingestion login needs `SELECT` on the schemas the models write to. Without it those tables are not
  ingested, and the dbt run warns once or more per model.
- Keep the `run_results.json` of `dbt build`: `dbt docs generate` overwrites it.

## Namespace and Database

OpenMetadata's hierarchy is `Service > Database > Schema > Table`. For IRIS the **Database is the Namespace**,
verbatim, and each SQL schema is a Schema ([ADR-0004](../../adr/0004-namespace-is-database.md)). A table is
`service.USER.Clinic.Patient`. One service connects to one Namespace; create another service for another
Namespace. dbt matches models to tables through this name, so keep it in your dbt profile too.

By default the connection's filter excludes the system schemas: `%*`, `INFORMATION_SCHEMA`, and the interoperability
schemas (`Ens`, `Ens_*`, and `Ens` followed by an uppercase letter, such as `EnsLib_HL7`). Schemas of your own such as
`Ensure` or `ens_data` are kept; one named like `EnsFoo` is still excluded. A pipeline filter replaces this default
completely. OpenMetadata matches a pattern from the start of the name and ignores case; the default pattern
`(?-i:^Ens(?:$|[A-Z_]))` turns that off for itself with `(?-i:…)`.

## Type mapping

<!-- iris-types:start -->
| IRIS `DATA_TYPE` | OpenMetadata type | Kept | IRIS DDL reported as it | Note |
|---|---|---|---|---|
| `bigint` | `BIGINT` | — | BIGINT, SERIAL, ROWVERSION |  |
| `bit` | `BOOLEAN` | — | BIT, %Library.Boolean | IRIS has no BOOLEAN DDL type |
| `date` | `DATE` | — | DATE |  |
| `double` | `DOUBLE` | — | DOUBLE, DOUBLE PRECISION, FLOAT, REAL |  |
| `guid` | `UUID` | — | UNIQUEIDENTIFIER |  |
| `integer` | `INT` | — | INT, INTEGER, MEDIUMINT |  |
| `longvarbinary` | `BLOB` | — | LONGVARBINARY, BLOB, IMAGE, LONG RAW | binary stream |
| `longvarchar` | `TEXT` | — | LONGVARCHAR, TEXT, CLOB, LONG VARCHAR | character stream |
| `numeric` | `NUMERIC` | precision, scale | NUMERIC(p,s), DECIMAL(p,s), NUMBER, MONEY |  |
| `smallint` | `SMALLINT` | — | SMALLINT |  |
| `time` | `TIME` | — | TIME |  |
| `timestamp` | `TIMESTAMP` | — | TIMESTAMP, DATETIME, SMALLDATETIME, POSIXTIME |  |
| `tinyint` | `TINYINT` | — | TINYINT |  |
| `varbinary` | `VARBINARY` | length | VARBINARY(n), BINARY(n), RAW(n) |  |
| `varchar` | `VARCHAR` | length | VARCHAR(n), CHAR(n), NVARCHAR(n), %Library.String | also VECTOR columns (enriched from the class dictionary) and %List projections |
<!-- iris-types:end -->

## Known limitations

| What you see | Why | Gap |
|---|---|---|
| VECTOR columns show as `VARCHAR` in IRIS's own catalog | IRIS reports VECTOR as `varchar`; the connector reads the dictionary when it can (see Requirements) | [GAP-001](../../../GAP-REPORT.md#gap-001--vector-columns-reported-as-varchar-in-information_schemacolumns) |
| VECTOR columns are `VARCHAR` and each run logs one `IRIS-VECTOR-GRANT` hint | the element type needs `SELECT` on `%Dictionary.CompiledProperty` | [GAP-002](../../../GAP-REPORT.md#gap-002--vector-element-type-and-dimension-need-select-on-dictionarycompiledproperty) |
| A table the login has no privilege on is missing, with no warning | IRIS shows a login only the objects it holds a privilege on, so the connector cannot tell | [GAP-003](../../../GAP-REPORT.md#gap-003--objects-invisible-to-a-login-cannot-be-detected-by-that-login) |
| Each reflected column adds one extra line to the ingestion log | the dialect prints one line per column while it reads the catalog; the metadata is not affected | [GAP-006](../../../GAP-REPORT.md#gap-006--stray-print-in-get_multi_columns-writes-one-stdout-line-per-reflected-column) |
| A class-defined table's primary key lists its column twice | the dialect repeats the column; only seen on system tables, which the default filter excludes | [GAP-007](../../../GAP-REPORT.md#gap-007--primary-key-of-a-class-defined-table-reflected-with-its-column-repeated) |
| `VARCHAR(1)` can appear as `CHAR`, and `LONGVARCHAR` as `VARCHAR(1)` | IRIS's catalog reports them so; the connector's type map keeps the raw type | [GAP-008](../../../GAP-REPORT.md#gap-008--varchar1-reflected-as-char-longvarchar-cataloged-as-varchar1) |
| A schema with no table is not listed | IRIS does not list an empty schema in `INFORMATION_SCHEMA.SCHEMATA` | [GAP-009](../../../GAP-REPORT.md#gap-009--a-schema-without-tables-is-not-listed-in-information_schemaschemata) |
| Unique constraints need no dictionary grant | the dialect's own reflection would need `%Dictionary.IndexDefinition`; the connector reads the catalog instead | [GAP-010](../../../GAP-REPORT.md#gap-010--unique-constraint-reflection-needs-dictionaryindexdefinition-when-dictionary-access-is-on) |
| A view's definition appears in IRIS's stored form | IRIS returns it so; lineage still parses it | [GAP-011](../../../GAP-REPORT.md#gap-011--view-definitions-are-returned-in-iriss-stored-form) |
| Your pipeline's schema filter replaces the connection's default exclusions completely | the framework ignores the connection's default filter; the connector applies it only when the pipeline has none | [GAP-012](../../../GAP-REPORT.md#gap-012--the-connections-default-filter-patterns-are-not-applied-by-ingestion-workflows) |
| Sampled profiles work, through a generated intermediate name | IRIS rejects delimited CTE names; the IRIS sampler avoids them | [GAP-013](../../../GAP-REPORT.md#gap-013--delimited-cte-names-are-rejected) |
| Random sampling is not random; a percentage below 100 skips the table | IRIS SQL has no random function; one `IRIS-PROFILER-UNSUPPORTED` warning per run, and no failure for the skipped table, in the profiler and in data quality | [GAP-014](../../../GAP-REPORT.md#gap-014--no-random-function-in-iris-sql) |
| The profiler's median and quartiles are discrete percentiles | IRIS SQL has no percentile function | [GAP-015](../../../GAP-REPORT.md#gap-015--no-percentile-function-in-iris-sql) |
| No histogram | IRIS rejects `.` in the bin labels the profiler builds | [GAP-016](../../../GAP-REPORT.md#gap-016--a-delimited-identifier-cannot-contain-) |
| Stream columns (`TEXT`, `BLOB`) are not profiled | IRIS runs no aggregate or scalar function on streams | [GAP-017](../../../GAP-REPORT.md#gap-017--aggregate-and-scalar-functions-are-not-supported-on-stream-columns) |
| The tests "in set", "not in set" and "unique" abort on stream columns | `IN`, `LIKE` and `GROUP BY` ignore stream content | [GAP-018](../../../GAP-REPORT.md#gap-018--in-like-and-group-by-ignore-the-content-of-stream-values) |
| The regex tests abort | IRIS SQL has no regular-expression predicate | [GAP-019](../../../GAP-REPORT.md#gap-019--no-regular-expression-predicate-in-iris-sql) |
| With dbt-iris 1.9.x a dbt `view` model is a regular table in OpenMetadata (fixed in 2.x, verified on two of the three tracks) | dbt-iris 1.9.x creates a table for it | [GAP-021](../../../GAP-REPORT.md#gap-021--dbt-iris-materializes-view-models-as-tables) |
| With dbt-iris 1.9.x no driver package or version is listed (fixed in 2.x, verified with 2.1.0) | 1.9.x ships its own copy; do not install the official driver beside it | [GAP-022](../../../GAP-REPORT.md#gap-022--dbt-iris-vendors-an-unversioned-copy-of-the-driver-instead-of-depending-on-it) |
| The Connection Options field has no effect | the official dialect ignores the URL query; use Connection Arguments | [GAP-023](../../../GAP-REPORT.md#gap-023--the-official-dialect-ignores-the-url-query-so-connectionoptions-has-no-effect) |
| TLS settings are per process, and `ISC_SSLconfigurations` is shared | the driver takes TLS from a settings file named by that variable; see Troubleshooting | [GAP-024](../../../GAP-REPORT.md#gap-024--the-driver-takes-tls-only-from-a-settings-file-named-by-a-process-wide-variable-and-does-not-check-the-host-name-by-default) |
| In the service form's help panel, the Connection group's header talks of a warehouse | OpenMetadata shows the same header for every connector; the connector's help for the field follows below it | [GAP-025](../../../GAP-REPORT.md#gap-025--the-service-forms-help-panel-shows-warehouse-text-in-the-header-of-the-connection-group-for-every-connector) |
| Query-log lineage is not supported | the connector reads no query log for IRIS; the run records one `IRIS-LINEAGE-UNSUPPORTED` warning, or set `queryLogFilePath` | [GAP-026](../../../GAP-REPORT.md#gap-026--the-connector-reads-no-query-log-for-iris-so-query-log-lineage-is-not-supported) |

## Troubleshooting

### Test Connection

| Symptom | Likely cause | Where it shows |
|---|---|---|
| connection refused or timeout | wrong host or port; port 52773 is the web server, use the superserver port (1972) | `CheckAccess` |
| "password change required" or an authentication error | the login's password expired: change it, or create the login with `CREATE USER` | `CheckAccess` |
| Namespace not found or access denied | the Namespace name is wrong, or the login has no access to it | `CheckAccess` |
| "No table or view is visible in any schema that passes the schema filter pattern" | the Namespace is wrong, or the login has no `SELECT` on any table or view in it | `GetTables` |
| the steps pass but no schema or table is listed | the login has no `SELECT` on them (an invisible table is not reported) | `GetSchemas`, `GetTables` |
| `GetClassDictionary` fails | the optional `PropertyDefinition` grant is missing; metadata still works | `GetClassDictionary` |

### TLS

The connection form has three TLS fields: **SSL CA**, **SSL Certificate** and **SSL Key**. Leave all three empty to
connect without TLS.

| Fields filled in | What the connector does |
|---|---|
| SSL CA | verifies the server's certificate chain **and** that the certificate is valid for the host in Host Port |
| SSL CA, SSL Certificate and SSL Key | the same, and presents the client certificate (mutual TLS) |
| SSL Certificate and SSL Key, no CA | encrypts, but does **not** authenticate the server |
| a certificate without a key, or a key without a certificate | fails before connecting, naming the missing part |

How it works. The connector writes the CA, certificate and key to user-only temporary files and appends one
section naming them to one settings file per process. It points the driver's `ISC_SSLconfigurations` setting at
that file and passes the section name as `sslconfig`. If you had set `ISC_SSLconfigurations` yourself, the
connector's file starts with a copy of yours and your file is left untouched. The variable is process-wide, so
one process should connect to one set of TLS settings at a time; an ingestion workflow does exactly that. The
files are removed when the connection closes, and the settings file when the process ends
([GAP-024](../../../GAP-REPORT.md#gap-024--the-driver-takes-tls-only-from-a-settings-file-named-by-a-process-wide-variable-and-does-not-check-the-host-name-by-default)). The **Connection Options** field has no effect for IRIS; use
**Connection Arguments** ([GAP-023](../../../GAP-REPORT.md#gap-023--the-official-dialect-ignores-the-url-query-so-connectionoptions-has-no-effect)).

**When the server requires TLS and the fields are empty,** Test Connection fails at `CheckAccess` with
"Communication timed out", followed by a hint to fill in the SSL settings. The same timeout with TLS fields filled
in has no hint: check the host, the port and the certificates.

**What was verified.** On IRIS 2026.1 with optional TLS, in the repository's integration tests: the right CA
connects and lists schemas, another CA fails at `CheckAccess`, a certificate for another host name fails, a required
client certificate is accepted with the CA, certificate and key and refused with the CA alone, and no TLS still
works. The mapping, the temporary files, the clean-up and the absence of secrets in the logs are covered by unit
tests. **Not covered by tests:** the other IRIS tracks, and a server that *requires* TLS (the manual check below).

**Manual check.**

1. Create a service with the CA that signed the server certificate. **Test Connection** should pass.
2. Run a metadata ingestion. It should complete and list the schemas.
3. Change the CA to a different one. **Test Connection** should fail at `CheckAccess`.
4. Search the ingestion logs for `BEGIN CERTIFICATE` and `BEGIN PRIVATE KEY`; neither should appear.
