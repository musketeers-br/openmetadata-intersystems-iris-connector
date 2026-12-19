# om-branch report

| | |
|---|---|
| Base | `db3a6465828bd4eaf311ad6ae8de65bbd8f998c5` (main), committed 2026-12-19T16:12:33Z |
| This repository | `32695bd1094d1d2844b405571f3555feae7b78c5` |
| Branch | `feature/iris-connector`, commit `454a77fc92054dfc8f94e83808e741915b597163` |
| Tree | `0874f0ed454d3f525e75b9b6473e745f9bfa6308` |
| Result | every check passed |
| Node image | `node:26.15.0-bookworm` |
| Duration | 7 min |

## Files

59 added, 28 edited or deleted, of which 20 are generated UI files.

Added (generated UI files left out):

- `docs/decisions/2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures.md`
- `docs/decisions/2026-12-17-iris-column-types-come-from-one-table-and-vector-is-optional-enrichment.md`
- `docs/decisions/2026-12-17-one-iris-service-is-one-namespace-and-the-namespace-is-the-database.md`
- `docs/decisions/2026-12-17-the-iris-default-schema-filter-yields-to-the-pipelines-schema-filter.md`
- `docs/decisions/2026-12-17-the-iris-dialect-state-is-preset-from-plain-sql-reads.md`
- `docs/decisions/2026-12-17-the-iris-driver-is-an-optional-extra-also-in-the-aggregate-extras.md`
- `docs/decisions/2026-12-19-an-iris-profile-query-wins-over-a-percentage-sample.md`
- `docs/decisions/2026-12-19-iris-vector-columns-are-read-once-and-published-complete.md`
- `ingestion/src/metadata/ingestion/source/database/iris/__init__.py`
- `ingestion/src/metadata/ingestion/source/database/iris/compiles.py`
- `ingestion/src/metadata/ingestion/source/database/iris/connection.py`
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
- `ingestion/tests/unit/topology/database/test_iris_expected.py`
- `ingestion/tests/unit/topology/database/test_iris_median.py`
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
- `ingestion/src/metadata/profiler/orm/registry.py`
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
- `ingestion__src__metadata__profiler__orm__registry.py.patch`: applied as is
- `ingestion__uv.lock.patch`: not applied; `ingestion/uv.lock` is regenerated with `uv lock`
- `openmetadata-service__src__main__java__org__openmetadata__service__secrets__converter__ClassConverterFactory.java.patch`: applied as is
- `openmetadata-spec__src__main__resources__json__schema__entity__services__databaseService.json.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__components__Database__ColumnFilter__ColumnFilter.component.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__components__Settings__Services__Services.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__components__common__ServiceDocPanel__ServiceDocPanel.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__constants__ServiceType.constant.ts.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__pages__AddServicePage__AddServicePage.component.tsx.patch`: not applied; it is demo only (`scripts/om-demo-only-patches`)
- `openmetadata-ui__src__main__resources__ui__src__utils__DataAssetServiceUtils.tsx.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__utils__DatabaseServicePureUtils.ts.patch`: the reviewed copy in `patches-upstream/`
- `openmetadata-ui__src__main__resources__ui__src__utils__EntityUtils.interface.ts.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__utils__ServiceIconUtils.ts.patch`: applied with a three-way merge
- `ingestion/LICENSE`: not copied (reference copy); same as the base's

## Checks

### 1. Diff paths equal the contents table: PASS

- Connector: 10 file(s)
- Tests: 34 file(s)
- Schema: 2 file(s)
- Test connection: 1 file(s)
- Server masking: 1 file(s)
- Decision records: 8 file(s)
- Packaging: 2 file(s)
- UI registration: 7 file(s)
- UI generated files: 20 file(s)
- Help panel: 1 file(s)
- Profiler: 1 file(s)

### 2. Formats: Python, Java, UI: PASS

- Python (`make py_format_check`): PASS (the logging-debt guard is red on the base too: 331 findings on the base, 331 on the branch, none added by the branch; `ruff format --check` on the branch's Python files passes) (log `.om-branch/logs/py-format.log`)
- Java (`spotless:check`, openmetadata-service): PASS (log `.om-branch/logs/java-format.log`)
- UI (`lint:base`, `pretty:base --check` on 5 file(s), `license-header-check`): PASS (log `.om-branch/logs/ui-format.log`)

### 3. Generated files are current: PASS

- the untouched base regenerates to its committed UI files: NOTICE
  the base's own committed generated files are stale: regenerating on the untouched base changes 15 file(s), none from this connector; they are left out of the branch (every file):
   M openmetadata-ui/src/main/resources/ui/public/jsons/connectionSchemas/connections/serviceConnection.json
   M openmetadata-ui/src/main/resources/ui/src/generated/api/automations/createWorkflow.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/api/services/createApiService.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/api/services/ingestionPipelines/createIngestionPipeline.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/entity/automations/testServiceConnection.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/entity/automations/workflow.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/entity/services/apiService.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/entity/services/connections/api/restConnection.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/entity/services/connections/serviceConnection.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/entity/services/ingestionPipelines/ingestionPipeline.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/entity/services/ingestionPipelines/serviceProgressEvent.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/metadataIngestion/testSuitePipeline.ts
   M openmetadata-ui/src/main/resources/ui/src/generated/metadataIngestion/workflow.ts
   M openmetadata-ui/src/main/resources/ui/src/jsons/ingestionSchemas/testSuitePipeline.json
   M openmetadata-ui/src/main/resources/ui/src/jsons/ingestionSchemas/workflow.json
  (a notice, not a failure: the drift belongs to the base)
- the branch's generated UI files are the regeneration of its schemas (less the base's own drift), committed: PASS
- the Python models match the branch's schemas (`scripts/check_generated_models.py --check`) and include the IRIS connection: PASS (log `.om-branch/logs/models-check.log`)

### 4. The driver enters only through the iris plugin entry; no core dependency changed: PASS

- uv.lock packages added: intersystems-irispython 5.4.1, sqlalchemy-intersystems-iris 1.0.2
- extras that install the driver: `all`, `all-dev-env`, `iris`, `slim`
- for comparison, extras that install `hdbcli`: `all`, `all-dev-env`, `sap-hana`, `slim`
- for comparison, extras that install `teradatasql`: `all`, `all-dev-env`, `slim`, `teradata`, `test`, `test-unit`

### 5. Licence headers on added Python files: PASS

- added Python files: 41

### 6. The connector's unit tests pass: PASS

- pytest with OpenMetadata's settings on `tests/unit/topology/database/test_iris*.py`, in the environment synced from the branch's `uv.lock` (groups `test` and `typing`, extra `iris`, Python 3.13): 254 passed, 45 warnings in 32.27s (log `.om-branch/logs/unit-tests.log`)

### 7. Static check (basedpyright) on the connector's sources: PASS

- basedpyright 1.39.3 with OpenMetadata's configuration and baseline (a new error fails), on the 11 Python source file(s) the branch adds or changes, in the environment synced from the branch's `uv.lock` (groups `test` and `typing`, extra `iris`, Python 3.13): 0 errors, 39 warnings, 0 notes (log `.om-branch/logs/static-check.log`)

## Sizes

| | GB |
|---|---|
| Work directory | 3.6 |
| Git objects | 0.3 |
| UI `node_modules` | 1.3 |
| Python environment (checks 3, 6, 7) | 0.9 |
| OpenMetadata's tool environments (`ingestion/.nox`) | 0.1 |
| Free on the filesystem | 17.6 |
