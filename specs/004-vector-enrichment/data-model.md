# Data model: VECTOR enrichment

## VECTOR property (one dictionary read per run)

| Field | Source |
|---|---|
| `schema`, `table` | `INFORMATION_SCHEMA.TABLES.TABLE_SCHEMA`, `TABLE_NAME`, joined on `CLASSNAME = CompiledProperty.parent` |
| `column` | `CompiledProperty.SqlFieldName` if not `NULL`, else `CompiledProperty.Name` |
| `parameters` | `CompiledProperty.Parameters`, raw text, every parameter of the type, empty ones included (`CALCSELECTIVITY,1,CAPTION,,DATATYPE,DOUBLE,…,LEN,3,…`) |

Revision 2 (2026-12-02) reads `%Dictionary.CompiledProperty`; revision 1 read `PropertyDefinition`
(`DATATYPE,DOUBLE,LEN,3`), which has no row for an inherited property (GAP-002).

Cache on the source, per run: `{(schema, table, column): parameters}`; empty, with one hint, when
the query fails.

## VECTOR facts

Parsed from `parameters`, a comma-separated list of key/value pairs, keys matched case-insensitively,
values possibly empty.

| Field | Rule |
|---|---|
| `element` | value of `DATATYPE`, upper-cased; required |
| `dimension` | value of `LEN`, a positive integer; `None` when `LEN` is missing or empty (a VECTOR declared without a length) |

No `DATATYPE`, or a `LEN` that is present and not a positive integer → no facts; the column stays as
spec 003 cataloged it, plus one `IRIS-VECTOR-PARAMS`.

## Element types

| `DATATYPE` | OpenMetadata `arrayDataType` | SQLAlchemy element type |
|---|---|---|
| `DOUBLE` | `DOUBLE` | `DOUBLE` |
| `FLOAT` | `FLOAT` | `FLOAT` |
| `DECIMAL` | `DECIMAL` | `DECIMAL` |
| `INT`, `INTEGER` | `INT` | `INTEGER` |
| `STRING` | `STRING` | `String` |
| anything else | `UNKNOWN` (+ one `IRIS-VECTOR-PARAMS`) | the unmapped type of spec 003 |

The cataloged column: `dataType = ARRAY`, `arrayDataType` from the table, and
`dataTypeDisplay = VECTOR(<element>, <dimension>)`, for example `VECTOR(DOUBLE, 3)`, or
`VECTOR(<element>)` when `dimension` is `None`, for example `VECTOR(FLOAT)`.

## Grant hint

One per run, keyed on the Database FQN (`<service>.<Namespace>`), recorded on the first `varchar`
column read when the query fails. See [contracts/vector-warnings.md](contracts/vector-warnings.md).

## Fixture catalog v4

`AI.Embedding` (additive):

| Column | DDL | `DATA_TYPE` / length | Row value | With the grant |
|---|---|---|---|---|
| `Vec` (v1) | `VECTOR(DOUBLE, 3)` | `varchar` / 1037 | `TO_VECTOR('0.1,0.2,0.3', DOUBLE)` (v1) | `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE, 3)` |
| `Vec4` | `VECTOR(INT, 4)` | `varchar` / 83 | `TO_VECTOR('1,2,3,4', INT)` | `ARRAY` / `INT` / `VECTOR(INT, 4)` |
| `vec_low` | `"vec_low" VECTOR(FLOAT, 2)` | `varchar` / 691 | `TO_VECTOR('0.5,0.25', FLOAT)` | `ARRAY` / `FLOAT` / `VECTOR(FLOAT, 2)` |

Without the grant, all three are `VARCHAR` with the lengths above.

Version history line: `4: "spec 004: AI.Embedding.Vec4 VECTOR(INT, 4) and AI.Embedding.vec_low VECTOR(FLOAT, 2)"`.
The self-check's columns for `AI.Embedding` gain the two columns (`varchar`). `EXPECTED` gains
`"vectors"`: `{(schema, table, column): (element, dimension)}`, which the integration tests use.

## Fixture catalog v7 (revision 2, additive)

| Object | How it is made | Columns (`DATA_TYPE` / length) | Row | With the grant |
|---|---|---|---|---|
| `AI.VectorBase` | abstract class, compiled with the Native API; projects no table | — | — | — |
| `AI.InheritedVector` | class `Extends (%Persistent, AI.VectorBase) [ DdlAllowed ]`, compiled with the Native API | `ID` (`bigint`, primary key `RowIDField_As_PKey`), `Label` (`varchar` / 40), `Vec` inherited (`varchar` / 1037) | `('inherited', TO_VECTOR('0.1,0.2,0.3', DOUBLE))` | `Vec`: `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE, 3)` |
| `AI.UnsizedVector` | `CREATE TABLE AI.UnsizedVector (Id INT PRIMARY KEY, Free VECTOR(FLOAT), Plain VECTOR)` | `Id` (`integer`), `Free` and `Plain` (`varchar` / 3641144) | `(1, TO_VECTOR('0.5,0.25', FLOAT), TO_VECTOR('1,2,3,4,5', DOUBLE))` | `Free`: `ARRAY` / `FLOAT` / `VECTOR(FLOAT)`; `Plain`: `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE)` |

- `omd_reader_dict` also gets `SELECT` on `%Dictionary.CompiledProperty`: `DICTIONARY_TABLES` lists
  both dictionary tables, and checks C8/C9 read each.
- The loader defines and compiles the two classes after the DDL (`CLASSES`). The cleanup drops
  `AI.InheritedVector` with `DROP TABLE`, which `DdlAllowed` permits and which removes its rows, then
  deletes `AI.VectorBase` (`CLEANUP_CLASSES`). A reload starts the row id over at 1.
- Both tables are in schema `AI`, so the readers' schema grant covers them, and they join
  `reader_tables`. `EXPECTED["vectors"]` gains the three columns, with dimension `None` for the
  unsized ones.

Version history line: `7: "spec 004: AI.InheritedVector (class-defined, its VECTOR Vec inherited from the abstract
AI.VectorBase) and AI.UnsizedVector (VECTOR(FLOAT) and VECTOR without a length); omd_reader_dict also holds SELECT
on %Dictionary.CompiledProperty (GAP-002)"`.
