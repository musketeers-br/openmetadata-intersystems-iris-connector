# Data model: dbt lineage

> Superseded for the current pins, the relation types and the status of GAP-021 and GAP-022 by spec 014 (`specs/014-dbt-iris-revalidation/`, dbt-iris 2.1.0). This document is history and is not rewritten.

## Fixture catalog v6 (additive)

Confirmed by the fixture owner (Henrique Dias), 2026-11-28, with these conditions:

- `GRANT SELECT ON SCHEMA Analytics` runs after the users are recreated; the CTAS runs after the `Clinic` and `Billing` rows; both tables are in `CLEANUP_TABLES`.
- Names are delimited and lower case, as dbt-iris creates them (`"Analytics"."patient_balance"`, `"Analytics"."stg_active_patient"`), or the FQNs do not match.
- Both tables are in `EXPECTED` (objects, columns, `BASE TABLE`) and in the self-check, with the counts 60 and 28. With `Analytics` in `READER_SCHEMAS`, `test_access`, `test_types` and `test_vector` cover the schema on their own.
- A CI drift test (part A) compares the columns and types of the committed `catalog.json` with `INFORMATION_SCHEMA` of `Analytics` in every cell (the spike ran on `latest-em` only; 2026.3 has diverged before, GAP-020).
- One line in spec 005's grants table and in spec 008's docs note: the read login needs `SELECT` on the dbt target schema.

`VERSION_HISTORY[6]`: "spec 007: Analytics.patient_balance and Analytics.stg_active_patient (the dbt
sample models' relations, both tables, GAP-021); SELECT on schema Analytics for both readers".

| Object | Kind | Columns (SQL catalog type) | Rows | Created as |
|---|---|---|---|---|
| `Analytics.patient_balance` | table | `PatientId` integer, `FullName` varchar, `Balance` double | one per `Clinic.Patient` row (60 at v5 data) | `CREATE TABLE … AS SELECT p.PatientId, p.FullName, b.Balance FROM Clinic.Patient p LEFT JOIN Billing.Patient b ON b.Code = 'B-' \|\| CAST(p.PatientId AS VARCHAR(10))` |
| `Analytics.stg_active_patient` | table (dbt `view` model, GAP-021) | `PatientId` integer, `FullName` varchar | distinct patients with an encounter where `Active = 1` (28 at v5 data) | `CREATE TABLE … AS SELECT DISTINCT p.PatientId, p.FullName FROM Clinic.Patient p JOIN Clinic.Encounter e ON e.PatientId = p.PatientId WHERE e.Active = 1` |

- Expected row counts are computed in `seed.py` from `clinic_rows()`, the generator the loader inserts
  from, not from literals. `expected.py` is not used, because it imports `seed.py`.
- Both tables go into `EXPECTED["objects"]` (`BASE TABLE`), `["columns"]`, `["rows"]` and
  `["reader_tables"]`. They have no `constraints` entry.
- `READER_SCHEMAS` gains `Analytics`, so `GRANT SELECT ON SCHEMA Analytics TO omd_reader, omd_reader_dict`
  runs with the other schema grants on every load.
- Cleanup drops both tables before the source tables, like the other derived objects, so a reload works
  whether or not dbt rebuilt them in between.
- Self-check: **no new check id**. Through `EXPECTED`, C1 checks the objects, C2 the columns, C5 the row
  counts, and C8/C9 that both readers can read the tables.
- Unchanged: every v1–v5 object, column, row, login and grant.
- Existing tests that pick up `Analytics`: `test_access.py`, `test_types.py` and `test_vector.py` iterate
  `READER_SCHEMAS` against `EXPECTED`, so they include both tables. They pass once `EXPECTED` lists the
  tables (tasks T007, T010). Spec 002's tests use subset checks or their own include filters, so they
  are not affected.
- This section, `VERSION_HISTORY` and `EXPECTED` are this repository's documentation of v6 (spec FR-009). They are the only
  source (the planning repository is frozen, 2026-11-28).

## Sample dbt project (`fixtures/dbt/`)

| Item | Value |
|---|---|
| Project | `iris_fixture`, profile `iris_fixture`, models under `models/` |
| Profile | `namespace: USER`, `schema: Analytics`, host, port, user and password from `env_var` with fixture defaults |
| Sources | `clinic.Patient`, `clinic.Encounter` (schema `Clinic`), `billing.Patient` (schema `Billing`), identifiers quoted |
| Model `stg_active_patient` | `materialized: view`; description "Patients with at least one active encounter."; `PatientId` described, tests `not_null`, `unique` |
| Model `patient_balance` | `materialized: table`; description "Each clinic patient with the billing balance, when there is one."; `PatientId` described, test `not_null`; `Balance` described |
| Macro | `generate_schema_name` returns the configured schema unchanged |
| Pins | `requirements.txt`: dbt-core 1.12.7, dbt-adapters 1.24.6, dbt-iris 1.9.2 |

## Committed artifacts (`overlay/ingestion/tests/integration/iris/data/dbt/`)

| File | Holds | Rule |
|---|---|---|
| `manifest.json` | nodes, sources, `depends_on`, descriptions | `database = USER` on every model and source |
| `catalog.json` | relation type and columns per node | columns equal the loader's tables (part A check 2) |
| `run_results.json` | build results | `args.which = build`; tests `pass`; no absolute host path |
| all three | — | no absolute host path; manifest `metadata.user_id` null |

## Expected OpenMetadata result (service `<svc>`)

| Asset | Must hold |
|---|---|
| `<svc>.USER.Analytics.patient_balance` | `tableType = Regular`; description and the `PatientId`, `Balance` descriptions; `dataModel.modelType = DBT`; upstream `Clinic.Patient`, `Billing.Patient` |
| `<svc>.USER.Analytics.stg_active_patient` | `tableType = Regular` (GAP-021); description and `PatientId` description; upstream `Clinic.Patient`, `Clinic.Encounter` |
| `<svc>.USER.Clinic.Patient` | IRIS description unchanged; downstream both models |
| `<svc>.USER.Billing.Patient` | distinct from `Clinic.Patient`; downstream `patient_balance` |
| `<svc>.USER.Clinic.Encounter` | downstream `stg_active_patient` |
| Test cases | `not_null_stg_active_patient_PatientId`, `unique_stg_active_patient_PatientId`, `not_null_patient_balance_PatientId`, each `Success` |

Lineage edges, exactly four, all with lineage source `DbtLineage`:

| From | To |
|---|---|
| `Clinic.Patient` | `Analytics.patient_balance` |
| `Billing.Patient` | `Analytics.patient_balance` |
| `Clinic.Patient` | `Analytics.stg_active_patient` |
| `Clinic.Encounter` | `Analytics.stg_active_patient` |

## Gap entries

| Id | Title | Component | Connector behavior |
|---|---|---|---|
| GAP-021 | dbt-iris materializes `view` models as tables | dbt-iris | none; the table is reported as it is |
| GAP-022 | dbt-iris vendors an unversioned copy of the driver instead of depending on it | dbt-iris | none; the fixture venv does not install the official driver, whose files would collide with the copy |
