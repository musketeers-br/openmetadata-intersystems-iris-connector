# ADR-0007 — VECTOR detail is an optional, capability-detected enrichment

- **Status:** Accepted · **Date:** 2026-11-24 · **Revised:** 2026-11-26 (SPIKE-03, spec 004); 2026-12-02 (CompiledProperty, VECTOR without a length; fixture catalog v7) · **Deciders:** Henry Pereira, Henrique Dias
- **Spine:** AD-7 · **Binds:** FR-11 to FR-14 · **Constitution:** IV, V

## Context

Validated on IRIS 2026.1 (`latest-em`) and 2026.3 (`latest-cd`, `latest-preview`):

- `INFORMATION_SCHEMA.COLUMNS` reports every VECTOR column as `varchar`, with a length that depends on the element type and dimension (`VECTOR(DOUBLE, 3)` → 1037, `VECTOR(INT, 4)` → 83, `VECTOR(FLOAT, 2)` → 691). No catalog column tells it from a string (GAP-001).
- The real type lives in the class dictionary, with `Type = %Library.Vector` and the element type and dimension in `Parameters` (GAP-002):
  - `%Dictionary.CompiledProperty` has every property of the compiled class, inherited ones included. Its `Parameters` lists every parameter of the type, empty ones too (`…,DATATYPE,DOUBLE,…,LEN,3,…`).
  - `%Dictionary.PropertyDefinition` has only the properties a class declares itself (`DATATYPE,DOUBLE,LEN,3`). A table whose VECTOR column comes from a superclass has no row there. Revision 1 (SPIKE-03) chose this table, and such columns stayed `VARCHAR` with no warning; revision 2 reads `CompiledProperty`.
  - A VECTOR declared without a length has no `LEN` (`PropertyDefinition`) or an empty one (`CompiledProperty`). A VECTOR declared without an element type is `DOUBLE`. The SQL catalog reports such a column as `varchar`, length 3641144.
- `GRANT SELECT ON %Dictionary.CompiledProperty TO <user>` is enough to read it. It is independent of `PropertyDefinition`, which the dialect reads for full reflection and Test Connection and the ADR-0015 preset probe (GAP-005); neither grant gives the other.
- Without the grant, the read fails with `SQLCODE -99` (privilege violation), which is catchable (GAP-002).
- A view over `CompiledProperty`, granted instead of the table, also works for a login with no other dictionary grant. But it lists the VECTOR properties of every class in the Namespace, including system classes and tables the login cannot read.
- IRIS DDL accepts five element types: `DOUBLE`, `FLOAT`, `DECIMAL`, `INT` (also `INTEGER`) and `STRING`. Others are refused with `SQLCODE -262`.

OpenMetadata has no VECTOR `DataType`:
- the generic parser maps `VECTOR` to `BINARY`;
- Snowflake registers `VECTOR` in `ischema_names`;
- pgvector gives `dataType = NULL`, and MariaDB 11.8's VECTOR breaks the column read (SPIKE-03).

## Decision

- **Never a prerequisite:** core ingestion never requires `%Dictionary` access (constitution IV).
- **One read per run:** the connector reads every VECTOR property of the Namespace in one query, joining `CompiledProperty` with `INFORMATION_SCHEMA.TABLES` on `CLASSNAME = parent`, so each property, inherited or not, maps to its exact `(schema, table)`. An abstract superclass projects no table, so its rows drop out of the join. The column is `SqlFieldName` when set (the DDL name is not a valid property name, as for `"vec_low"`), else `Name`. The read runs lazily, on the first table with a `varchar` column, and the result is kept for the run.
- **Two optional grants:** `CompiledProperty` for VECTOR detail; `PropertyDefinition` for the dialect's full reflection (ADR-0015, GAP-005). The VECTOR read does not consult the preset, which probes the other table: it always runs once, and its own failure decides the hint. The preset and the Test Connection step stay on `PropertyDefinition`.
- **The hint:** when the query fails, the run gets **one** status warning, keyed on the Database FQN: `IRIS-VECTOR-GRANT: if this Namespace has VECTOR columns, GRANT SELECT ON %Dictionary.CompiledProperty TO <username> to catalog their element type and dimension`, followed by the first line of the error. The text is conditional, because such a login cannot tell whether the Namespace has VECTOR columns (review decision, 2026-11-26). VECTOR columns are then cataloged as their SQL type (`VARCHAR`).
- **No view in v1:** the connector does not ship a view over `CompiledProperty`. The docs mention one only as an alternative, with the warning above (decision, 2026-12-02).
- **Odd parameters:** unusable `DATATYPE` or `LEN` keeps the column `VARCHAR`, and an unknown element type gives `ARRAY` of `UNKNOWN`. Either way the column gets one `IRIS-VECTOR-PARAMS` warning.
- **Native metadata wins:** if a future IRIS release reports VECTOR in `DATA_TYPE`, the column is cataloged as `ARRAY` from that text and the dictionary is not used for it (FR-13).
- **Representation:**
  - `dataType = ARRAY`;
  - `arrayDataType` = the element type: `DOUBLE`, `FLOAT`, `DECIMAL`, `INT` or `STRING`;
  - `dataTypeDisplay = "VECTOR(<TYPE>, <dim>)"`, for example `VECTOR(DOUBLE, 3)`, or `"VECTOR(<TYPE>)"` for a VECTOR declared without a length, for example `VECTOR(FLOAT)`.

  The connector sets the column's SQLAlchemy type to `ARRAY(<element type>)` and its display. The framework's column handler derives `arrayDataType` from the array's item type, as for any other source.
- **Test Connection:** includes the dictionary check as a **non-mandatory** step (`GetClassDictionary`, probing `SELECT TOP 1 Name FROM %Dictionary.PropertyDefinition`). A failure is reported as an optional hint, not a failed connection.

## Consequences

- Tiers 1 and 2 work with a plain SQL login. Tier 3 needs one read-only grant, `CompiledProperty`, which the docs list next to the dialect's `PropertyDefinition`. The grant shows class and property names of the whole Namespace, not data.
- The enrichment lives in `iris/types.py` (element table, parsing, representation, messages) and `iris/metadata.py` (the per-run read, called from the column hook after spec 003's type map). Its query lives in `iris/queries.py`.
- **Limits:** a view's VECTOR columns stay `VARCHAR`, because a view's columns have no dictionary property. (Revision 1 also left an inherited VECTOR column `VARCHAR`; revision 2 removes that limit.)
- One query per run with the grant: about 400 ms on the fixtures.
- Spec 004 is the first cut inside the MVP if time runs short. Without it, VECTOR columns are still cataloged, as `VARCHAR`.

## Validation

Spec 004, on all three release tracks, with `AI.Embedding.Vec VECTOR(DOUBLE, 3)`, `Vec4 VECTOR(INT, 4)` and `"vec_low" VECTOR(FLOAT, 2)`:

- **With the grant:** as `omd_reader_dict` and `_SYSTEM`, the three columns are `ARRAY` / `DOUBLE`, `INT`, `FLOAT` / `VECTOR(DOUBLE, 3)`, `VECTOR(INT, 4)`, `VECTOR(FLOAT, 2)`, with no hint.
- **Without it:** as `omd_reader`, they are `VARCHAR(1037)`, `VARCHAR(83)` and `VARCHAR(691)`, and a run over every readable fixture has exactly one hint.
- **Revision 2 (fixture catalog v7):** `AI.InheritedVector.Vec`, inherited from the abstract `AI.VectorBase`, is `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE, 3)`; `AI.UnsizedVector`'s `Free VECTOR(FLOAT)` and `Plain VECTOR` are `ARRAY` / `FLOAT` / `VECTOR(FLOAT)` and `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE)`, as `_SYSTEM` and `omd_reader_dict` (now granted `CompiledProperty`). As `omd_reader`, they are `VARCHAR(1037)` and `VARCHAR(3641144)`, still with one hint per run.
- **UI check (2026-11-28, spec 004 T022):** passed. The setup was:
  - a server built from the overlay with `make om-image`, at `main` 74d820b;
  - Postgres and Elasticsearch from OpenMetadata's quickstart compose file;
  - one metadata run as `omd_reader_dict` against `latest-em`, which ended at 100% with no warnings and no hint.

  The schema tab of `AI.Embedding` shows the three columns as `vector(double, 3)`, `vector(int, 4)` and `vector(float, 2)`, and the API returns `ARRAY` with `DOUBLE`, `INT` and `FLOAT` as the array data types. The text is lowercase because the server lowercases every `dataTypeDisplay` when it stores a column (`DatabaseUtil.validateColumnDataTypeDisplay`), the same as `varchar(500)` and `integer` on the same table. The connector sends `VECTOR(DOUBLE, 3)`.

  ![Schema tab of AI.Embedding on a server built from the overlay](assets/0007-vector-ui.png)
