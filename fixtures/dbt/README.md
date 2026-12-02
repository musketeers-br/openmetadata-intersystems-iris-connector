# Sample dbt project (spec 007)

A two-model dbt-iris project over the fixture catalog. It exists to produce the three dbt artifacts
(`manifest.json`, `catalog.json`, `run_results.json`) that the dbt lineage tests read. CI never runs dbt:
it uses the committed artifacts.

## Regenerate the artifacts

```bash
make iris-up iris-seed
make dbt-artifacts
make om-export
```

`make dbt-artifacts` first runs the fixture loader and stops unless the instance is at catalog v7. It then runs
`dbt build` and `dbt docs generate`, and writes the artifacts to
`.om/ingestion/tests/integration/iris/data/dbt/`, with no absolute host path. Regenerating without a change
differs only in the fields listed in `specs/007-dbt-lineage/contracts/dbt-artifacts.md`.

## Why a separate environment

dbt runs from `fixtures/dbt/.venv`, built from `requirements.txt`, never from `.om/env`: dbt-iris needs
`sqlalchemy-iris`, which conflicts with the connector's official dialect (ADR-0002, ADR-0011). dbt-iris
brings its own copy of the driver, so the official `intersystems-irispython` is deliberately not installed here
(GAP-022).

## Things to know

- The `stg_active_patient` model is declared as a `view`, but dbt-iris builds a table (GAP-021).
- The loader creates both `Analytics` tables itself, so every CI cell has them; dbt drops and rebuilds them.
- The credentials in `profiles.yml` are the fixture's test-only defaults.
