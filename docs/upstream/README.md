# Upstream report drafts

Drafts of the reports for the [Gap Report](../../GAP-REPORT.md) entries that belong to someone else: IRIS,
the official dialect, OpenMetadata and dbt-iris. This is part of spec 009's upstream inventory.

**Nothing here has been sent.** A report goes out only after both developers agree. Nothing goes to
InterSystems until the channel is chosen (see [Status](#status)). After a report is sent, its link replaces
"not raised yet" in `GAP-REPORT.md`.

The reproductions do not use the connector's fixtures. Each one creates what it needs and drops it.
[`gap_repros.py`](gap_repros.py) runs them all. They were run on IRIS Community 2026.1 (Build 234U) and
2026.3 (Build 212U), with `intersystems-irispython` 5.4.1 and `sqlalchemy-intersystems-iris` 1.0.2.
GAP-020 was run again on 2026-11-30.

## Status

| Report | Entries | Channel | When |
|---|---|---|---|
| [A. Official dialect](#a-official-dialect) | 004, 005, 007 first; then 010, 006, 008 | InterSystems: to be decided | once the channel is chosen |
| [B. IRIS SQL engine and catalog](#b-iris-sql-engine-and-catalog) | 018, 020 first; then 013, 016, 001, 009 | InterSystems: to be decided | once the channel is chosen |
| [C. Feature request](#c-feature-request-random-percentile-and-regular-expression-functions) | 014, 015, 019 | InterSystems: to be decided | once the channel is chosen |
| [D. OpenMetadata](#d-openmetadata) | 019 (OpenMetadata side) | GitHub issue, `bug_report.yml` | after the connector's OpenMetadata pull request is open, so the issue can cite it |
| [E. dbt-iris](#e-dbt-iris) | 021, 022 | GitHub issues on `caretdev/dbt-iris` | separate batch, after spec 007 merges |

Each report carries all its entries, and each entry has its own reproduction. The entries marked first go
at the top of their report because they give wrong data or block a least-privilege login.

### Channels

- **IRIS and the official dialect.** The dialect and the driver have no public repository. Their licence is
  "InterSystems External Repository", and the package metadata gives `support@intersystems.com` as the
  contact. Reports A–C go through InterSystems support (WRC, which needs a support contract) or as a
  Developer Community post. The maintainers choose which, and from which account.
- **OpenMetadata.** A public GitHub tracker.
- **dbt-iris.** The PyPI package 1.9.2 points to `github.com/caretdev/dbt-iris`. Issues are enabled
  (checked 2026-11-30). A maintainer answered issue #6 the same day (February 2025), but #7 (November 2025)
  has had no reply, and the last push was in June 2025.

### Not raised

| GAP | Why |
|---|---|
| 017 | Documented IRIS behaviour: SQL functions do not take stream fields. |
| 002, 003 | IRIS security works as designed: the dictionary grant, and objects a login cannot see. |
| 008 (OpenMetadata side) | `LONGVARCHAR` → `VARCHAR` sits in DB2's block of the type map, and the IRIS connector maps its own types. |
| 011, 012 | Not applicable: the connector handles them. |

---

## A. Official dialect

Intro for the message:

> We are building an InterSystems IRIS connector for OpenMetadata on top of `sqlalchemy-intersystems-iris`
> 1.0.2 and `intersystems-irispython` 5.4.1. We found the issues below on IRIS 2026.1 and 2026.3. Each has a
> self-contained reproduction. The connector works around 004 and 005 for now, and we would like to drop
> those workarounds.

Setup shared by the reproductions, run as an administrator:

```sql
CREATE TABLE GapRepro.Note (Id INT, Body LONGVARCHAR)
CREATE TABLE GapRepro.Flag (Flag VARCHAR(1))
CREATE TABLE GapRepro.Uq (Id INT PRIMARY KEY, Code VARCHAR(10), CONSTRAINT UqCode UNIQUE (Code))
CREATE USER gap_reader IDENTIFIED BY <password>
GRANT SELECT ON SCHEMA GapRepro TO gap_reader
CREATE USER gap_reader_dict IDENTIFIED BY <password>
GRANT SELECT ON SCHEMA GapRepro TO gap_reader_dict
GRANT SELECT ON %Dictionary.PropertyDefinition TO gap_reader_dict
```

### A1 (GAP-004, first): a login with `SELECT` only cannot connect

```python
from sqlalchemy import create_engine
create_engine("iris://gap_reader:<password>@<host>:1972/USER").connect()
```

- **Expected:** the connection opens.
- **Actual:** `RuntimeError: <PROTECT> *Resource %Native_ClassExecution required`.
  - `on_connect` reads the version with `iris.createIRIS(conn).classMethodString("%SYSTEM.Version", "GetNumber")` (`base.py`, around line 1008).
  - That call needs the Native API.
- **Suggestion:** read the version over SQL, for example `SELECT $ZVERSION`, which every login can run.

### A2 (GAP-005, first): the dictionary-access check is true for every login

```python
from sqlalchemy import create_engine, inspect
engine = create_engine("iris://gap_reader:<password>@<host>:1972/USER")
engine.dialect.server_version_info = (2026, 1, 0)  # skip A1
inspect(engine).get_columns("Note", "GapRepro")
print(engine.dialect._dictionary_access)
```

- **Expected:**
  - columns are reflected without the dictionary grant, as the dialect's own warning says ("Schema reflection will not include calculated fields…");
  - `_dictionary_access` is `False`.
- **Actual:**
  - `OperationalError … [SQLCODE: <-99>:<Privilege violation>]`, and `_dictionary_access` is `True`;
  - `_check_dictionary_access` treats `cursor.execute("%CHECKPRIV SELECT ON %Dictionary.PropertyDefinition") == 0` as access, but the driver returns 0 for every login.
- **Suggestion:** probe with a real read, for example `SELECT TOP 1 Name FROM %Dictionary.PropertyDefinition`,
  and treat SQLCODE -99 as no access.

### A3 (GAP-007, first): the primary key of a class-defined table repeats its column

Run in an interoperability-enabled Namespace, such as the Community image's `USER`:

```python
inspect(engine).get_pk_constraint("LookupTable", "Ens_Util")["constrained_columns"]
```

- **Expected:** `['ID']`. `INFORMATION_SCHEMA.KEY_COLUMN_USAGE` has `RowIDField_As_PKey` on `ID` only.
- **Actual:** `['ID', 'ID', 'ID', 'ID', 'ID', 'ID', 'ID', 'ID']`. Primary keys declared in DDL are correct.

### A4 (GAP-010): with dictionary access, unique constraints also need `%Dictionary.IndexDefinition`

```python
engine = create_engine("iris://gap_reader_dict:<password>@<host>:1972/USER")
engine.dialect.server_version_info = (2026, 1, 0)
inspect(engine).get_unique_constraints("Uq", "GapRepro")
```

- **Expected:** `[{'name': 'UqCode', 'column_names': ['Code'], …}]`, as for an administrator.
- **Actual:** `SQLCODE -99`. With dictionary access, the query joins `%Dictionary.IndexDefinition`, a grant
  the dialect does not mention.
- **Suggestion:** either:
  - probe each dictionary table the dialect joins; or
  - read unique constraints from `INFORMATION_SCHEMA.TABLE_CONSTRAINTS` and `KEY_COLUMN_USAGE`, which work for every login.

### A5 (GAP-006): `get_multi_columns` prints one line per column

```python
engine = create_engine("iris://<admin>:<password>@<host>:1972/USER")
inspect(engine).get_columns("Uq", "GapRepro")
```

- **Expected:** nothing on stdout.
- **Actual:** `Id: INTEGER (None)` and `Code: VARCHAR (10)`, from `print(f"{name}: {type_} ({charlen})")`
  (`base.py`, line 1750).

### A6 (GAP-008): `VARCHAR(1)` is reflected as `CHAR`

```python
inspect(engine).get_columns("Flag", "GapRepro")[0]["type"]
```

- **Expected:** `VARCHAR(1)`.
- **Actual:** `CHAR`. `INFORMATION_SCHEMA.COLUMNS` says `varchar`, length 1.

---

## B. IRIS SQL engine and catalog

Setup, run as an administrator:

```sql
CREATE TABLE GapRepro.Note (Id INT, Body LONGVARCHAR)
INSERT INTO GapRepro.Note (Id, Body) VALUES (1, 'checkup')
INSERT INTO GapRepro.Note (Id, Body) VALUES (2, 'checkup')
INSERT INTO GapRepro.Note (Id, Body) VALUES (3, 'checkup')
INSERT INTO GapRepro.Note (Id, Body) VALUES (4, 'follow-up')
CREATE TABLE GapRepro.Emb (Id INT, Vec VECTOR(DOUBLE, 3))
CREATE TABLE GapRepro.P (Id INT, Weight NUMERIC(5,1))
INSERT INTO GapRepro.P (Id, Weight) VALUES (1, 60.5)
```

### B1 (GAP-018, first): `IN`, `LIKE` and `GROUP BY` on a stream column return wrong results, with no error

```sql
SELECT COUNT(*) FROM GapRepro.Note WHERE Body IN ('checkup')                  -- 0, expected 3
SELECT COUNT(*) FROM GapRepro.Note WHERE Body LIKE '%check%'                  -- 0, expected 3
SELECT COUNT(*) FROM (SELECT Body FROM GapRepro.Note GROUP BY Body)           -- 4, expected 2
SELECT COUNT(*) FROM GapRepro.Note WHERE SUBSTRING(Body, 1, 50) = 'checkup'   -- 3
SELECT COUNT(*) FROM GapRepro.Note WHERE Body = 'checkup'                     -- SQLCODE -313
```

- **Expected:** the right counts, or an error like the one `=` raises (`SQLCODE -313`, "Condition
  expression not supported for stream fields").
- **Actual:** wrong counts and no error.
  - Data-quality tools that use `IN`, `NOT IN` or `GROUP BY` give wrong verdicts on text columns stored as streams.
  - Same on 2026.1 and 2026.3.

### B2 (GAP-020, first): 2026.3 refuses `COALESCE` with a bound parameter (regression)

Run on a **new connection**, with the bound form first:

```python
import iris
cur = iris.connect("<host>", 1972, "USER", "<user>", "<password>").cursor()
cur.execute("SELECT COALESCE(SUM(Id), ?) FROM GapRepro.P", (0,))   # SQLCODE -378 on 2026.3
cur.execute("SELECT COALESCE(SUM(Id), 0) FROM GapRepro.P")         # works
cur.execute("SELECT COALESCE(SUM(Id), ?) FROM GapRepro.P", (0,))   # now works on this connection
```

- **Expected:** the result, as on 2026.1 (Build 234U).
- **Actual on 2026.3 (Build 212U):** `SQLCODE -378` "Datatype mismatch, explicit CAST is required".
  - This happens for `INT`, `BIGINT`, `NUMERIC` and `DOUBLE` columns, and for `COALESCE(column, ?)`; a `VARCHAR` column works.
  - Once the connection has run the literal form, the bound form succeeds there. It seems to reuse the cached query, whose parameter is already typed. A new connection fails again.
- **Impact:**
  - SQLAlchemy binds literal values as parameters.
  - OpenMetadata computes its null count as `coalesce(sum(…), 0)`, in the same statement as a column's other metrics.
  - So on 2026.3 every column metric failed.

### B3 (GAP-013): a delimited name is rejected as a CTE name

```sql
WITH abc AS (SELECT 1 AS x) SELECT x FROM abc        -- works
WITH "abc" AS (SELECT 1 AS x) SELECT x FROM "abc"    -- SQLCODE -400 "Fatal error occurred"
```

- **Expected:** a delimited identifier works as a CTE name, as everywhere else.
- **Actual:** `SQLCODE -400`, even for `"ABC"`. Code generators quote names that start with a digit, so
  their CTEs fail.

### B4 (GAP-016): a delimited identifier cannot contain `.`

```sql
SELECT 1 AS "1 to 2"          -- works
SELECT 1 AS "1.5 to 2.5"      -- SQLCODE -1 "Invalid SQL statement"
```

- **Expected:** any character is valid inside a delimited identifier.
- **Actual:** `SQLCODE -1`. Histogram queries that label bins with their decimal bounds fail.

### B5 (GAP-001): `INFORMATION_SCHEMA.COLUMNS` shows VECTOR as `varchar`

```sql
SELECT DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'GapRepro' AND TABLE_NAME = 'Emb' AND COLUMN_NAME = 'Vec'
```

- **Expected:** a type that says VECTOR, with the element type and dimension.
- **Actual:** `varchar`, length 1037. The element type and dimension are only in the class
  dictionary, which needs a separate grant: `%Dictionary.CompiledProperty`, the only table that also
  lists a VECTOR property a class inherits (`%Dictionary.PropertyDefinition` lists only declared ones).

### B6 (GAP-009): a schema without tables is not in `INFORMATION_SCHEMA.SCHEMATA`

```sql
CREATE SCHEMA GapRepro9
SELECT COUNT(*) FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = 'GapRepro9'   -- 0
CREATE TABLE GapRepro9.T (Id INT)                                                  -- now 1
DROP TABLE GapRepro9.T                                                             -- 0 again
```

- **Expected:** a schema stays listed from `CREATE SCHEMA` until it is dropped.
- **Actual:** it is listed only while it holds a table.

---

## C. Feature request: random, percentile and regular-expression functions

Uses the setup of report B (table `GapRepro.P`).

```sql
SELECT RAND()          -- SQLCODE -359; also RANDOM(), NEWID(); {fn RAND()} gives SQLCODE -40
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY Weight) FROM GapRepro.P   -- SQLCODE -359; also MEDIAN()
SELECT COUNT(*) FROM GapRepro.P WHERE Weight REGEXP '^6'                     -- SQLCODE -14; REGEXP_LIKE: -359
```

- **GAP-014 (random):** profiling tools sample rows at random.
- **GAP-015 (percentile):** they compute the median and quartiles.
- **GAP-019 (regular expressions):** data-quality tools check values against a regular expression.
  `%MATCHES` and `%PATTERN` are not regular expressions.

---

## D. OpenMetadata

Opened after the connector's OpenMetadata pull request is open, so the issue can link it.

### D1 (GAP-019, OpenMetadata side): regex tests fall back to `LIKE` and give wrong verdicts with no error

- **Affected module:** Data Quality.
- **Describe the bug:**
  - `columnValuesToMatchRegex` and `columnValuesToNotMatchRegex` (`ingestion/src/metadata/data_quality/validations/column/sqlalchemy/`) catch `CompileError` or `SQLAlchemyError` from the `REGEXP` query.
  - They then retry with `LIKE`, passing the regular expression as the `LIKE` pattern.
  - `^A.*` as a `LIKE` pattern matches only values that literally start with `^A`. So on a database without a regex predicate, the test passes or fails on the wrong rows.
  - The only trace is a warning in the ingestion log.
- **To reproduce:**
  - on any database whose dialect has no `regexp_match` (InterSystems IRIS here), add `columnValuesToMatchRegex` with `regex: "^A"` to a column where some values start with `A`;
  - every row counts as not matching, and the result is a failure with an unrelated count.
- **Expected behavior:** when the database cannot evaluate the regular expression, the test ends as
  `Aborted` with the reason. Alternatively, fall back to `LIKE` only when the expression has no regex
  metacharacters.
- **OpenMetadata version:** 2.1.1; the same code is on `main` (2026-11-28).
- **Additional context:** the IRIS connector aborts these tests in its own test-suite interface. A generic
  fix would help every connector whose database lacks `REGEXP`. Link the connector's pull request here.

---

## E. dbt-iris

GAP-021 and GAP-022 belong to spec 007. Their drafts are written there, and this section links them
once 007 merges.
