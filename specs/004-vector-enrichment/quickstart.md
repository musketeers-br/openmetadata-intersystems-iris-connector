# Quickstart: VECTOR enrichment

## VECTOR columns (docs note for spec 008)

IRIS's SQL catalog reports `VECTOR` columns as `VARCHAR`. Their element type and dimension are in
the class dictionary. To catalog them as vectors, give the ingestion login one optional, read-only
grant:

```sql
GRANT SELECT ON %Dictionary.CompiledProperty TO omd_ingest
```

| | With the grant | Without it |
|---|---|---|
| `Embedding VECTOR(DOUBLE, 384)` | data type `ARRAY`, array data type `DOUBLE`, shown as `VECTOR(DOUBLE, 384)` | `VARCHAR` with the length IRIS reports |
| `Embedding VECTOR(FLOAT)` (no length) | data type `ARRAY`, array data type `FLOAT`, shown as `VECTOR(FLOAT)` | `VARCHAR` with the length IRIS reports |
| Ingestion status | — | one `IRIS-VECTOR-GRANT` hint per run, naming the grant |
| Everything else | unchanged | unchanged |

A VECTOR column a class inherits from a superclass is cataloged the same way. A `VECTOR` declared
without an element type is `DOUBLE`.

The official dialect has its own optional grant, `GRANT SELECT ON %Dictionary.PropertyDefinition TO
omd_ingest`, for its full reflection (calculated columns, index details); it is the one the "class
dictionary" step of Test Connection checks. The two grants are independent: neither gives what the
other gives.

Alternative: an administrator can create a view over `%Dictionary.CompiledProperty` and grant the
view instead of the table. It works, but the view lists the VECTOR properties of every class in the
Namespace, including system classes and tables the login cannot read. The connector does not ship
one.

Limits:

- **Views:** a view's VECTOR columns stay `VARCHAR`, because a view's columns have no dictionary
  property.
- **Name disclosure:** the grant shows class and property names of the whole Namespace, not data.

## Developer check

Prerequisite: fixtures at catalog v7 (`FIXTURES OK v7`).

1. **Unit tests**, no IRIS:

   ```bash
   cd .om/ingestion
   ../env/bin/python -m pytest tests/unit/topology/database/test_iris_vector.py -q
   ```

2. **Integration**: `make test-cell TAG=latest-em LOGIN=reader_dict`, then `reader`, then `admin`.
   `test_vector.py` expects:
   - `reader_dict` and `admin`:
     - `AI.Embedding.Vec` is `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE, 3)`;
     - `Vec4` is `ARRAY` / `INT` / `VECTOR(INT, 4)`;
     - `vec_low` is `ARRAY` / `FLOAT` / `VECTOR(FLOAT, 2)`;
     - `AI.InheritedVector.Vec` (inherited) is `ARRAY` / `DOUBLE` / `VECTOR(DOUBLE, 3)`;
     - `AI.UnsizedVector.Free` is `ARRAY` / `FLOAT` / `VECTOR(FLOAT)`, `Plain` is `ARRAY` / `DOUBLE` /
       `VECTOR(DOUBLE)`;
     - no hint.
   - `reader`:
     - `Vec` is `VARCHAR(1037)`, `Vec4` is `VARCHAR(83)`, `vec_low` is `VARCHAR(691)`;
     - `AI.InheritedVector.Vec` is `VARCHAR(1037)`; `Free` and `Plain` are `VARCHAR(3641144)`;
     - exactly one `IRIS-VECTOR-GRANT` naming `omd_reader`, ending with the refused read's first line.

3. **UI** (needs `make om-image` and a running server): ingest the fixtures as `omd_reader_dict` and
   open `AI.Embedding`. The schema tab shows the three columns as `vector(…)`, in lowercase, because
   the server lowercases every `dataTypeDisplay`. Record a screenshot in ADR-0007 (done 2026-11-28).
