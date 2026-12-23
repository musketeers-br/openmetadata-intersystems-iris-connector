# om-branch report

| | |
|---|---|
| Base | `91dd1b168d023e19d3de3dbb1e1d415b525bccbc` (main), committed 2026-12-23T09:50:06-08:00 |
| This repository | `bf720f8b52e825531d007564942204a714f4ea79` |
| Branch | `feature/iris-connector`, commit `53cb2ee7dba37668771336f8e7c743fff062fa77` |
| Tree | `b8b704fd75bc69fd1aa2b78066d42798319df973` |
| Result | every check passed |
| Node image | `node:26.15.1-bookworm` |
| Duration | 8 min |

## Files

65 added, 33 edited or deleted, of which 20 are generated UI files.

Added (generated UI files left out):

- `docs/decisions/2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures.md`
- `docs/decisions/2026-12-17-iris-column-types-come-from-one-table-and-vector-is-optional-enrichment.md`
- `docs/decisions/2026-12-17-one-iris-service-is-one-namespace-and-the-namespace-is-the-database.md`
- `docs/decisions/2026-12-17-the-iris-default-schema-filter-yields-to-the-pipelines-schema-filter.md`
- `docs/decisions/2026-12-17-the-iris-dialect-state-is-preset-from-plain-sql-reads.md`
- `docs/decisions/2026-12-17-the-iris-driver-is-an-optional-extra-also-in-the-aggregate-extras.md`
- `docs/decisions/2026-12-19-an-iris-profile-query-wins-over-a-percentage-sample.md`
- `docs/decisions/2026-12-19-iris-vector-columns-are-read-once-and-published-complete.md`
- `docs/decisions/2026-12-19-iris-warning-dedup-sets-are-capped-at-1000-keys.md`
- `docs/decisions/2026-12-22-iris-test-connection-passes-when-a-table-or-a-view-is-visible.md`
- `ingestion/src/metadata/ingestion/source/database/iris/__init__.py`
- `ingestion/src/metadata/ingestion/source/database/iris/compiles.py`
- `ingestion/src/metadata/ingestion/source/database/iris/connection.py`
- `ingestion/src/metadata/ingestion/source/database/iris/dedup.py`
- `ingestion/src/metadata/ingestion/source/database/iris/lineage.py`
- `ingestion/src/metadata/ingestion/source/database/iris/metadata.py`
- `ingestion/src/metadata/ingestion/source/database/iris/queries.py`
- `ingestion/src/metadata/ingestion/source/database/iris/sampler.py`
- `ingestion/src/metadata/ingestion/source/database/iris/service_spec.py`
- `ingestion/src/metadata/ingestion/source/database/iris/test_suite_interface.py`
- `ingestion/src/metadata/ingestion/source/database/iris/types.py`
- `ingestion/tests/integration/iris/__init__.py`
- `ingestion/tests/integration/iris/conftest.py`
- `ingestion/tests/integration/iris/data/__init__.py`
- `ingestion/tests/integration/iris/data/dbt/catalog.json`
- `ingestion/tests/integration/iris/data/dbt/manifest.json`
- `ingestion/tests/integration/iris/data/dbt/run_results.json`
- `ingestion/tests/integration/iris/data/expected.py`
- `ingestion/tests/integration/iris/data/seed.py`
- `ingestion/tests/integration/iris/profiler_harness.py`
- `ingestion/tests/integration/iris/test_access.py`
- `ingestion/tests/integration/iris/test_connection.py`
- `ingestion/tests/integration/iris/test_data_quality.py`
- `ingestion/tests/integration/iris/test_dbt.py`
- `ingestion/tests/integration/iris/test_harness.py`
- `ingestion/tests/integration/iris/test_metadata_core.py`
- `ingestion/tests/integration/iris/test_profiler.py`
- `ingestion/tests/integration/iris/test_sampling.py`
- `ingestion/tests/integration/iris/test_tls.py`
- `ingestion/tests/integration/iris/test_tls_fixture.py`
- `ingestion/tests/integration/iris/test_types.py`
- `ingestion/tests/integration/iris/test_vector.py`
- `ingestion/tests/integration/iris/test_workflow.py`
- `ingestion/tests/integration/iris/tls.py`
- `ingestion/tests/unit/topology/database/test_iris.py`
- `ingestion/tests/unit/topology/database/test_iris_access.py`
- `ingestion/tests/unit/topology/database/test_iris_access_guard.py`
- `ingestion/tests/unit/topology/database/test_iris_compiles.py`
- `ingestion/tests/unit/topology/database/test_iris_connection_checks.py`
- `ingestion/tests/unit/topology/database/test_iris_dq_skip.py`
- `ingestion/tests/unit/topology/database/test_iris_expected.py`
- `ingestion/tests/unit/topology/database/test_iris_median.py`
- `ingestion/tests/unit/topology/database/test_iris_profiler_skip.py`
- `ingestion/tests/unit/topology/database/test_iris_sampler.py`
- `ingestion/tests/unit/topology/database/test_iris_test_suite.py`
- `ingestion/tests/unit/topology/database/test_iris_tls.py`
- `ingestion/tests/unit/topology/database/test_iris_types.py`
- `ingestion/tests/unit/topology/database/test_iris_vector.py`
- `openmetadata-service/src/main/resources/json/data/testConnections/database/iris.json`
- `openmetadata-spec/src/main/resources/json/schema/entity/services/connections/database/irisConnection.json`
- `openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md`
- `openmetadata-ui/src/main/resources/ui/src/assets/img/service-icon-iris.LICENSE.md`
- `openmetadata-ui/src/main/resources/ui/src/assets/img/service-icon-iris.svg`

Edited (generated UI files left out):

- `ingestion/setup.py`
- `ingestion/src/metadata/data_quality/processor/test_case_runner.py`
- `ingestion/src/metadata/data_quality/runner/base_test_suite_source.py`
- `ingestion/src/metadata/profiler/orm/registry.py`
- `ingestion/src/metadata/profiler/processor/processor.py`
- `ingestion/src/metadata/profiler/source/database/base/profiler_source.py`
- `ingestion/src/metadata/profiler/source/profiler_source_interface.py`
- `ingestion/uv.lock`
- `openmetadata-service/src/main/java/org/openmetadata/service/secrets/converter/ClassConverterFactory.java`
- `openmetadata-spec/src/main/resources/json/schema/entity/services/databaseService.json`
- `openmetadata-ui/src/main/resources/ui/src/constants/ServiceType.constant.ts`
- `openmetadata-ui/src/main/resources/ui/src/utils/DataAssetServiceUtils.tsx`
- `openmetadata-ui/src/main/resources/ui/src/utils/DatabaseServicePureUtils.ts`
- `openmetadata-ui/src/main/resources/ui/src/utils/EntityUtils.interface.ts`
- `openmetadata-ui/src/main/resources/ui/src/utils/ServiceIconUtils.ts`

## Edits

- `ingestion__setup.py.patch`: applied as is
- `ingestion__src__metadata__data_quality__processor__test_case_runner.py.patch`: applied as is
- `ingestion__src__metadata__data_quality__runner__base_test_suite_source.py.patch`: applied as is
- `ingestion__src__metadata__profiler__orm__registry.py.patch`: applied as is
- `ingestion__src__metadata__profiler__processor__processor.py.patch`: applied as is
- `ingestion__src__metadata__profiler__source__database__base__profiler_source.py.patch`: applied with a three-way merge
- `ingestion__src__metadata__profiler__source__profiler_source_interface.py.patch`: applied as is
- `ingestion__uv.lock.patch`: not applied; `ingestion/uv.lock` is regenerated with `uv lock`
- `openmetadata-service__src__main__java__org__openmetadata__service__secrets__converter__ClassConverterFactory.java.patch`: applied as is
- `openmetadata-spec__src__main__resources__json__schema__entity__services__databaseService.json.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__components__Database__ColumnFilter__ColumnFilter.component.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__components__Settings__Services__Services.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__components__common__ServiceDocPanel__ServiceDocPanel.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__constants__ServiceType.constant.ts.patch`: applied with a three-way merge
- `openmetadata-ui__src__main__resources__ui__src__pages__AddServicePage__AddServicePage.component.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__utils__DataAssetServiceUtils.tsx.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__utils__DatabaseServicePureUtils.ts.patch`: the reviewed copy in `patches-upstream/`
- `openmetadata-ui__src__main__resources__ui__src__utils__EntityUtils.interface.ts.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__utils__ServiceIconUtils.ts.patch`: applied with a three-way merge
- `ingestion/LICENSE`: not copied (reference copy); same as the base's

## Checks

### 1. Diff paths equal the contents table: PASS

- Connector: 11 file(s)
- Tests: 37 file(s)
- Schema: 2 file(s)
- Test connection: 1 file(s)
- Server masking: 1 file(s)
- Decision records: 10 file(s)
- Packaging: 2 file(s)
- UI registration: 7 file(s)
- UI generated files: 20 file(s)
- Help panel: 1 file(s)
- Profiler: 4 file(s)
- Data quality: 2 file(s)

### 2. Formats: Python, Java, UI: PASS

- Python (`make py_format_check`): PASS (log `.om-branch/logs/py-format.log`)
- Java (`spotless:check`, openmetadata-service): PASS (log `.om-branch/logs/java-format.log`)
- UI (`lint:base`, `pretty:base --check` on 5 file(s), `license-header-check`): PASS (log `.om-branch/logs/ui-format.log`)

### 3. Generated files are current: PASS

- the untouched base regenerates to its committed UI files: PASS
- the branch's generated UI files are the regeneration of its schemas (less the base's own drift), committed: PASS
- the Python models match the branch's schemas (`scripts/check_generated_models.py --check`) and include the IRIS connection: PASS (log `.om-branch/logs/models-check.log`)

### 4. The driver enters only through the iris plugin entry; no core dependency changed: PASS

- uv.lock packages added: intersystems-irispython 5.4.1, sqlalchemy-intersystems-iris 1.0.2
- extras that install the driver: `all`, `all-dev-env`, `iris`, `slim`
- for comparison, extras that install `hdbcli`: `all`, `all-dev-env`, `sap-hana`, `slim`
- for comparison, extras that install `teradatasql`: `all`, `all-dev-env`, `slim`, `teradata`, `test`, `test-unit`

### 5. Licence headers on added Python files: PASS

- added Python files: 45

### 6. The connector's unit tests pass: PASS

- pytest with OpenMetadata's settings on `tests/unit/topology/database/test_iris*.py`, in the environment synced from the branch's `uv.lock` (groups `test` and `typing`, extra `iris`, Python 3.12): 290 passed, 45 warnings in 9.49s (log `.om-branch/logs/unit-tests.log`)

### 7. Static check (basedpyright) on the connector's sources: PASS

- basedpyright 1.39.3 with OpenMetadata's configuration and baseline (a new error fails), on the 17 Python source file(s) the branch adds or changes, in the environment synced from the branch's `uv.lock` (groups `test` and `typing`, extra `iris`, Python 3.12): 0 errors, 39 warnings, 0 notes (log `.om-branch/logs/static-check.log`)

## Sizes

| | GB |
|---|---|
| Work directory | 3.9 |
| Git objects | 0.4 |
| UI `node_modules` | 1.3 |
| Python environment (checks 3, 6, 7) | 1.1 |
| OpenMetadata's tool environments (`ingestion/.nox`) | 0.1 |
| Free on the filesystem | 939.3 |
