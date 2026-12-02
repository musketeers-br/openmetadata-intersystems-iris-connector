# Research: VECTOR enrichment

Evidence for [plan.md](plan.md). Sources:

- **SPIKE-03** (VECTOR and least privilege, 2026-11-26, the three tracks), run in the planning
  repository before this spec; results and decisions copied in R1, the experiment not redone.
- **Probes of 2026-11-26** for this plan, on `latest-em` 2026.1 (Build 234U), `latest-cd` and
  `latest-preview` 2026.3 (Build 212U), as `_SYSTEM`, `omd_reader_dict` and `omd_reader`, with
  temporary tables (R2, R3).
- **Code reading** of the connector as of spec 005 (`connection.py` preset, `metadata.py` column
  hook) and of OpenMetadata 2.1.1's column handler (R4).

No `NEEDS CLARIFICATION` remained in the Technical Context.

## R1 — What SPIKE-03 settled

- `INFORMATION_SCHEMA.COLUMNS` reports every VECTOR as `varchar`, with a length that depends on the
  element type and dimension (`VECTOR(DOUBLE, 3)` → 1037, `VECTOR(INT, 4)` → 83, `VECTOR(FLOAT, 2)` →
  691). No column tells it from a string, on any track (GAP-001).
- `%Dictionary.PropertyDefinition` gives `Type = %Library.Vector` and
  `Parameters = DATATYPE,<type>,LEN,<dim>`; `GRANT SELECT ON %Dictionary.PropertyDefinition` is
  enough. Without it: `SQLCODE -99`, catchable.
- `PropertyDefinition` is also what the dialect joins for reflection and what Test Connection probes
  (ADR-0015, spec 000).
- `PropertyDefinition` holds only properties a class defines. An inherited VECTOR property would
  need `CompiledProperty`. DDL tables define every column themselves.
- Representation, checked through the OpenMetadata 2.1.1 framework: a column dict with
  `type = sqlalchemy.ARRAY(<element type>)` and `system_data_type = "VECTOR(DOUBLE, 3)"` is cataloged
  as `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE, 3)`, and likewise for `INT`, `DECIMAL`, `FLOAT`, `STRING`.
  pgvector gives `dataType = NULL`; MariaDB 11.8's VECTOR breaks the column read.

**Decisions (both developers, 2026-11-26)**: one optional grant, `%Dictionary.PropertyDefinition`;
representation `ARRAY` + `arrayDataType` + `VECTOR(<TYPE>, <dim>)`; spec 004 implements both and
checks the UI.

## R2 — From a dictionary property to a SQL column, in one query

| Question | Finding (identical on the tracks probed) |
|---|---|
| Class of a table | `INFORMATION_SCHEMA.TABLES.CLASSNAME`, readable by any login that sees the table: `AI.Embedding` → `AI.Embedding`, `Sql_Name.Odd_Vec` → `Sql.Name.OddVec` (the class name is not the SQL name) |
| Column of a property | `SqlFieldName` when the DDL name is not a valid property name (`"vec_low"` → property `veclow`, `SqlFieldName = vec_low`), else `NULL` and the column is `Name` |
| All VECTORs at once | `WHERE Type = '%Library.Vector'` on `PropertyDefinition` |
| One query | `SELECT t.TABLE_SCHEMA, t.TABLE_NAME, p.SqlFieldName, p.Name, p.Parameters FROM %Dictionary.PropertyDefinition p JOIN INFORMATION_SCHEMA.TABLES t ON t.CLASSNAME = p.parent WHERE p.Type = '%Library.Vector'` works as `omd_reader_dict` and `_SYSTEM`; 120–620 ms on the fixtures, run once |
| Without the grant | the same query: `SQLCODE -99` |
| Tables the login cannot see | left out by the join (`INFORMATION_SCHEMA.TABLES` shows only visible tables) |

**Decision**: one query per run (`IRIS_VECTOR_COLUMNS` in `queries.py`), read lazily on the first
table whose columns are read, cached on the source as `{(schema, table, column): parameters}`.
- **Rationale**: one round trip whatever the number of tables; exact identity from the join
  (Principle III).
- **Alternatives considered**:
  - one query per table: N round trips, and every table must be asked, because a VECTOR cannot be
    told from a `varchar`;
  - matching `parent` to `schema.table` by text: wrong for names with `_` and other characters.

## R3 — Element types

DDL accepts exactly `DOUBLE`, `FLOAT`, `DECIMAL`, `INT` (also spelled `INTEGER`) and `STRING`.
`TIME`, `TIMESTAMP`, `BIGINT`, `SMALLINT` and `TINYINT` are refused with `SQLCODE -262` ("Invalid
VECTOR field definition") on 2026.1 and 2026.3.

**Decision**: element table `DOUBLE`→`DOUBLE`, `FLOAT`→`FLOAT`, `DECIMAL`→`DECIMAL`, `INT` and
`INTEGER`→`INT`, `STRING`→`STRING`. Any other value (only a hand-written class or a later release can
produce one) → `UNKNOWN` plus one `IRIS-VECTOR-PARAMS` warning.

## R4 — Where the enrichment runs

- Access is known before any table is read: the ADR-0015 preset sets `engine.dialect._dictionary_access`
  from a real read of `%Dictionary.PropertyDefinition`, once per engine.
- **Decision**:
  - When `_dictionary_access is False`, the connector records the hint on the first column read and
    runs no query.
  - When it is `True`, it runs the query once. A database error from it (any `SQLAlchemyError`) gives
    the hint with the first line of the error, and enrichment is off for the run.
  - The hint is a `status.warning` keyed on the Database FQN, so spec 005's guard test accepts the
    handler.
  - The enrichment is a separate method in `metadata.py` section `--- 004 ---`, called in
    `_get_columns_internal` after spec 003's `map_column_types`. It changes only the columns the
    cache names: it sets `type` to `sqlalchemy.ARRAY(<element SQLAlchemy type>)` and
    `system_data_type` to the display.
  - `arrayDataType` comes from the framework's column handler. It reads the element type of an
    `ARRAY` (`ColumnTypeParser` on `item_type`), which is how SPIKE-03's check produced
    `arrayDataType`.
- **Native metadata (FR-009)**: spec 003's map reads the raw `DATA_TYPE`. If a release reports a
  `DATA_TYPE` that names VECTOR, section 004 of `types.py` resolves it before spec 003's table
  lookup:
  - `ARRAY`, with element type and dimension parsed from the catalog text when present, else
    `UNKNOWN`;
  - the display is the catalog's text;
  - no `IRIS-UNKNOWN-TYPE` warning.

  The enrichment skips columns that are already `ARRAY`, and the hint is recorded only when a column
  needed the dictionary. No IRIS release does this yet, so unit tests with a mocked catalog row cover
  it. Spec 003's table keeps its 15 rows.

## R5 — UI check

The UI shows a column's `dataTypeDisplay` in the schema tab; whether an `ARRAY` column with
`arrayDataType` renders well needs an OpenMetadata server built from the overlay (`make om-image`).
This workstation's WSL has 7 GB, which is not enough to run the server stack beside three IRIS
containers (SPIKE-04 was deferred for the same reason). **Decision**: the ingestion-level evidence
(R1) is the acceptance on the matrix. The UI check is a task that runs once a server is available,
either here with the IRIS containers stopped, or with spec 008's demo. Its result goes into ADR-0007.

## Implementation measurements (2026-11-26)

Local cells: `latest-em` 2026.1 (Build 234U), `latest-cd` and `latest-preview` 2026.3 (Build 212U),
fixtures at catalog v4.

- **Fixtures**: the loader ran twice on each track, `FIXTURES OK v4` each time. `pytest fixtures`:
  58 passed on each track.
- **Dictionary query**, as `omd_reader_dict`: about 450 ms on `latest-em` and 390 ms on `latest-cd`.
  It returns the three fixture columns: `Vec` and `Vec4` with `SqlFieldName` `NULL`, and `vec_low`
  with `SqlFieldName = vec_low` and `Name = veclow`. As `omd_reader` it fails at once with
  `SQLCODE -99`, but the connector never sends it, because the ADR-0015 preset already knows.
- **Element types through the framework**: `ARRAY(DOUBLE)`, `ARRAY(FLOAT)`, `ARRAY(DECIMAL)`,
  `ARRAY(INTEGER)` and `ARRAY(String)` give `arrayDataType` `DOUBLE`, `FLOAT`, `DECIMAL`, `INT` and
  `STRING` in `SqlColumnHandlerMixin`; `ARRAY` of spec 003's unmapped type gives `UNKNOWN`.
- **Unit tests** (no IRIS): 160 passed. That is specs 002, 003 and 005 (122, unchanged) plus
  `test_iris_vector.py` (38). Spec 005's guard accepts the new handler, which records the hint.
- **Integration**, `pytest tests/integration/iris -m iris` per cell:

  | Track | `admin` | `reader` | `reader_dict` |
  |---|---|---|---|
  | `latest-em` | 32 passed, 11 skipped | 33 passed, 10 skipped | 32 passed, 11 skipped |
  | `latest-cd` | 32 passed, 11 skipped | 33 passed, 10 skipped | 32 passed, 11 skipped |
  | `latest-preview` | 32 passed, 11 skipped | 33 passed, 10 skipped | 32 passed, 11 skipped |

- **`test_vector.py`**:
  - As `admin` and `reader_dict`, the three columns are `ARRAY` / `DOUBLE`, `INT`, `FLOAT` /
    `VECTOR(DOUBLE, 3)`, `VECTOR(INT, 4)`, `VECTOR(FLOAT, 2)`, with no hint.
  - As `reader`, they are `VARCHAR(1037)`, `VARCHAR(83)` and `VARCHAR(691)`, and a run over every
    readable fixture has exactly one hint, keyed on the Database FQN and naming `omd_reader`.
  - For every login, `Id` and `Content` are as spec 003 gives.
- **Spec 002's test changed**: `test_no_access_problem_for_the_readable_fixtures` required an empty
  status. The `reader` hint is not an access problem, so the test now checks there are no
  `IRIS-ACCESS` warnings.
- **UI check** (T022): not run. No OpenMetadata server fits beside the three IRIS containers (R5).

## R6 — Revision 2: inherited properties and VECTOR without a length (2026-12-02)

From an upstream check after the merge, reproduced here on a throwaway 2026.1 instance and then on
the fixtures (catalog v7) on the three tracks.

- **Inherited properties:** `%Dictionary.PropertyDefinition` holds only the properties a class
  declares. A table class that inherits a VECTOR property from a superclass has no row for it, so
  revision 1 cataloged that column as `VARCHAR` with no warning (the "inherited" edge case was
  wrongly judged rare: any class hierarchy hits it). `%Dictionary.CompiledProperty` has a row per
  property of the compiled class, inherited ones included, under the table's own class. The abstract
  superclass also has its row, but it projects no table, so the join on `TABLES.CLASSNAME` drops it.
- **Parameters:** `CompiledProperty.Parameters` lists every parameter of the type, empty ones
  included: `CALCSELECTIVITY,1,CAPTION,,DATATYPE,DOUBLE,EXTERNALSQLNAME,,EXTERNALSQLTYPE,,INDEXNULLMARKER,,JAVATYPE,,LEN,3,STORAGEDEFAULT,GLOBALNODE,STORAGEDEFAULTTARGET,`.
  The parser already paired keys and values; it now accepts empty values.
- **No length:** `VECTOR(FLOAT)` gives `DATATYPE,FLOAT` (no `LEN`) in `PropertyDefinition` and `LEN,`
  (empty) in `CompiledProperty`. `VECTOR` alone is `DOUBLE`. The SQL catalog reports both as
  `varchar`, length 3641144. Revision 2 catalogs them as `ARRAY`, displayed `VECTOR(<TYPE>)`.
- **Grants:** the two tables are granted separately; neither grant gives the other. A view over
  `CompiledProperty` read by a login granted only the view works, but lists every class's VECTOR
  properties, including system classes and tables that login cannot read (not shipped in v1).
- **The preset:** ADR-0015 probes `PropertyDefinition`, so it cannot say whether `CompiledProperty`
  is readable. The VECTOR query now runs once per run on its own, and its failure gives the hint.
- **Class-defined fixture:** DDL cannot declare inheritance, so `AI.InheritedVector` is a class
  compiled through the Native API (`%Compiler.UDL.TextServices.SetTextFromString`, CRLF line ends,
  then `%SYSTEM.OBJ.Compile`). Its catalog: `ID` `bigint` as primary key `RowIDField_As_PKey`,
  `Label` `varchar(40)`, `Vec` `varchar(1037)`. With `DdlAllowed`, `DROP TABLE` removes the class
  and its rows, so a reload starts the row id at 1 again. `SELECT` on the schema covers tables
  created later, so the readers need no new grant.

### Measurements (catalog v7)

Local cells: `latest-em` 2026.1 (Build 234U), `latest-cd` and `latest-preview` 2026.3 (Build 212U).

- **Unit tests:** 224 passed (`tests/unit/topology/database/test_iris*.py`).
- **Integration**, `make test-cell` per cell (the loader runs first; `FIXTURES OK v7` each time):

  | Track | `admin` | `reader` | `reader_dict` | `pytest fixtures` |
  |---|---|---|---|---|
  | `latest-em` | 88 passed, 13 skipped | 88 passed, 13 skipped | 87 passed, 14 skipped | 63 passed |
  | `latest-cd` | 83 passed, 18 skipped | 83 passed, 18 skipped | 82 passed, 19 skipped | 63 passed |
  | `latest-preview` | 83 passed, 18 skipped | 83 passed, 18 skipped | 82 passed, 19 skipped | 63 passed |

  The counts equal those before revision 2 (spec 007's merge): the new checks replaced old ones
  inside the same tests. The loader runs twice in `pytest fixtures` (`test_load_is_idempotent`).

- **`test_vector.py`:** as `admin` and `reader_dict`, every `EXPECTED["vectors"]` column is `ARRAY`
  with its element type, including `AI.InheritedVector.Vec` (`VECTOR(DOUBLE, 3)`) and
  `AI.UnsizedVector`'s `VECTOR(FLOAT)` and `VECTOR(DOUBLE)`, with no hint. As `reader`, they are
  `VARCHAR` with the catalog lengths, and a run over every readable fixture has one hint, naming
  `omd_reader` and ending with `[SQLCODE: <-99>:<Privilege violation>]`.
