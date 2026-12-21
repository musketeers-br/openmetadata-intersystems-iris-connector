# Sample dbt project (specs 007 and 014)

A two-model dbt-iris project (tested with dbt-iris 2.1.0, which needs dbt-core 1.10 or later and Python 3.10 or later) over the fixture catalog. It exists to produce the three dbt artifacts
(`manifest.json`, `catalog.json`, `run_results.json`) that the dbt lineage tests read. CI never runs dbt:
it uses the committed artifacts.

## Regenerate the artifacts

```bash
make iris-up iris-seed
make dbt-artifacts
make om-export
```

`make dbt-artifacts` first runs the fixture loader and stops unless the instance is at catalog v8. It rebuilds
`fixtures/dbt/.venv` when its dbt-iris differs from `requirements.txt`. It then runs
`dbt build` and `dbt docs generate`, and writes the artifacts to
`.om/ingestion/tests/integration/iris/data/dbt/`, with no absolute host path. Regenerating without a change
differs only in the fields listed in `specs/007-dbt-lineage/contracts/dbt-artifacts.md`.

## Why a separate environment

dbt runs from `fixtures/dbt/.venv`, built from `requirements.txt`, never from `.om/env`: dbt-core's own pins must not
constrain OpenMetadata's lock, and the dbt toolchain stays isolated from the connector (ADR-0002, ADR-0011). dbt-iris
2.1.0 declares the official `intersystems-irispython` as its dependency, so the driver is installed once, with a version,
and no vendored copy exists (GAP-022, resolved in dbt-iris 2.x). The pins are the versions the revalidation resolved
(`dbt-core` 1.12.8, `dbt-adapters` 1.25.0); dbt-iris 2.1.0 itself only sets minimums.

## Things to know

- The `stg_active_patient` model is declared as a `view`, and dbt-iris 2.1.0 builds a real view (GAP-021, resolved in
  dbt-iris 2.x); `patient_balance` is a table.
- The loader creates both `Analytics` relations itself (a table and a view), so every CI cell has them; dbt replaces them.
- The credentials in `profiles.yml` are the fixture's test-only defaults.
