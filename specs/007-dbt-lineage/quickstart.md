# Quickstart: dbt lineage

> Superseded for the current pins, the relation types and the status of GAP-021 and GAP-022 by spec 014 (`specs/014-dbt-iris-revalidation/`, dbt-iris 2.1.0). This document is history and is not rewritten.

Validation guide. Commands run from the repository root unless noted. Results so far come from
`latest-em` only (SPIKE-05).

## Q1 — Fixtures at v6

```bash
make iris-up TAG=latest-em && make iris-seed
```

Expected: `FIXTURES OK v6`, with `PASS` lines for both `Analytics` tables under C1 (object), C2
(columns), C5 (rows) and C8/C9 (reader reads).

## Q2 — Artifact check on one cell (no server)

```bash
make test-cell TAG=latest-em LOGIN=reader
```

Expected: `test_dbt.py` part A passes, and part B is skipped with "needs a server built from the overlay".
Repeat with `LOGIN=admin` and `LOGIN=reader_dict`.

## Q3 — Regenerate the artifacts

```bash
make dbt-artifacts
```

```bash
make om-export
```

Expected: the guard sees `FIXTURES OK v6`, and dbt reports 2 models and 3 tests passing. On an
unchanged project, `git diff` on the three artifacts shows only the fields in
[contract "Allowed diff on regeneration"](contracts/dbt-artifacts.md#allowed-diff-on-regeneration).
Q2 still passes.

## Q4 — Full ingestion (needs a server)

Start the OpenMetadata server built from the overlay (`make om-image` and its compose), export
`OM_HOST_PORT` and `OM_JWT` (ingestion-bot token), then run Q2 again. Elasticsearch must be up: the dbt
source finds tables through search, and without it no model matches. `OM_HOST_PORT` must be a full URL,
such as `http://localhost:8585/api`.

Expected: part B passes for `admin` and `reader`. It checks 5 matches, 4 edges, descriptions, 3 test
cases `Success`, a second run changing nothing, and, with `Analytics` excluded, a warning naming each
model table.

## Q5 — Gap reproductions

Run the GAP-021 and GAP-022 reproductions from `GAP-REPORT.md` on `latest-em`, `latest-cd` and
`latest-preview`, then run `pytest fixtures/iris/test_gap_report.py`.

## Q6 — No dbt in the connector

```bash
grep -rli dbt overlay/ingestion/src/metadata/ingestion/source/database/iris/
```

Expected: no output. `.om/env` has no `dbt-iris` (its `dbt-core` comes from OpenMetadata's own
`collate-data-diff`, not from this spec); `fixtures/dbt/.venv` lists no `sqlalchemy-iris`.

## For spec 008 (connector docs)

- In the dbt-iris profile, set `namespace:` to the Namespace that the IRIS service connects to. It
  becomes the dbt `database`, and that is what makes the models match.
- Run dbt in its own environment, and pin `dbt-core`. dbt-iris carries its own copy of the driver (GAP-022), so
  it needs no driver install, and the official driver must not be installed next to it (its files collide).
- `view` models are tables in IRIS with dbt-iris 1.9.2, and OpenMetadata shows them as regular tables
  (GAP-021).
- The read login needs `SELECT` on the dbt target schema (the schemas the models write to), or their tables
  are not ingested and the dbt run warns once or more per model. (Fixtures: `GRANT SELECT ON SCHEMA Analytics`.)
- Keep the `run_results.json` from `dbt build`; `dbt docs generate` overwrites it.
