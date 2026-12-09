# om-branch report

| | |
|---|---|
| Base | `295c81dc40c70778e3a439d7c9b8eba67a1876f6` (main), committed 2026-12-08T11:55:12-08:00 |
| This repository | `4bcbc7d76cefbe8ea4640f2407ae2f477868e306` |
| Branch | `feature/iris-connector`, commit `d335473a217e932e2a54e88f370f015b22736627` |
| Tree | `76b7bf455d0ca33122b4d4888c7d64272accb77b` |
| Result | every check passed |
| Node image | `node:22.23.5-bookworm` |
| Duration | 5 min |

## Files

52 added, 27 edited or deleted, of which 20 are generated UI files.

Added (generated UI files left out):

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
- `openmetadata-service/src/main/java/org/openmetadata/service/secrets/converter/IrisConnectionClassConverter.java`
- `openmetadata-service/src/main/resources/json/data/testConnections/database/iris.json`
- `openmetadata-spec/src/main/resources/json/schema/entity/services/connections/database/irisConnection.json`
- `openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md`
- `openmetadata-ui/src/main/resources/ui/src/assets/img/service-icon-iris.LICENSE.md`
- `openmetadata-ui/src/main/resources/ui/src/assets/img/service-icon-iris.svg`

Edited (generated UI files left out):

- `ingestion/setup.py`
- `ingestion/src/metadata/profiler/orm/functions/median.py`
- `ingestion/src/metadata/profiler/orm/registry.py`
- `ingestion/uv.lock`
- `openmetadata-service/src/main/java/org/openmetadata/service/secrets/converter/ClassConverterFactory.java`
- `openmetadata-spec/src/main/resources/json/schema/entity/services/databaseService.json`
- `openmetadata-ui/src/main/resources/ui/src/utils/DatabaseServicePureUtils.ts`
- `openmetadata-ui/src/main/resources/ui/src/utils/EntityUtils.interface.ts`
- `openmetadata-ui/src/main/resources/ui/src/utils/ServiceIconUtils.ts`

## Edits

- `ingestion__setup.py.patch`: applied as is
- `ingestion__src__metadata__profiler__orm__functions__median.py.patch`: applied as is
- `ingestion__src__metadata__profiler__orm__registry.py.patch`: applied as is
- `ingestion__uv.lock.patch`: not applied; `ingestion/uv.lock` is regenerated with `uv lock`
- `openmetadata-service__src__main__java__org__openmetadata__service__secrets__converter__ClassConverterFactory.java.patch`: applied as is
- `openmetadata-spec__src__main__resources__json__schema__entity__services__databaseService.json.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__utils__DatabaseServicePureUtils.ts.patch`: the reviewed copy in `patches-upstream/`
- `openmetadata-ui__src__main__resources__ui__src__utils__EntityUtils.interface.ts.patch`: applied as is
- `openmetadata-ui__src__main__resources__ui__src__utils__ServiceIconUtils.ts.patch`: applied as is
- `ingestion/LICENSE`: not copied (reference copy); same as the base's

## Checks

### 1. Diff paths equal the contents table: PASS

- Connector: 10 file(s)
- Tests: 34 file(s)
- Schema: 2 file(s)
- Test connection: 1 file(s)
- Server masking: 2 file(s)
- Packaging: 2 file(s)
- UI registration: 5 file(s)
- UI generated files: 20 file(s)
- Help panel: 1 file(s)
- Profiler: 2 file(s)

### 2. Formats: Python, Java, UI: PASS

- Python (`make py_format_check`): PASS (log `.om-branch/logs/py-format.log`)
- Java (`spotless:check`, openmetadata-service): PASS (log `.om-branch/logs/java-format.log`)
- UI (`lint:base`, `pretty:base --check` on 3 file(s), `license-header-check`): PASS (log `.om-branch/logs/ui-format.log`)

### 3. Generated files are current: PASS

- the untouched base regenerates to its committed UI files: PASS
- the branch's generated UI files are the regeneration of its schemas, committed: PASS
- the Python models match the branch's schemas (`scripts/check_generated_models.py --check`) and include the IRIS connection: PASS (log `.om-branch/logs/models-check.log`)

### 4. The driver enters only through the iris plugin entry; no core dependency changed: PASS

- uv.lock packages added: intersystems-irispython 5.4.1, sqlalchemy-intersystems-iris 1.0.2
- extras that install the driver: `all`, `all-dev-env`, `iris`, `slim`
- for comparison, extras that install `hdbcli`: `all`, `all-dev-env`, `sap-hana`, `slim`
- for comparison, extras that install `teradatasql`: `all`, `all-dev-env`, `slim`, `teradata`, `test`, `test-unit`

### 5. Licence headers on added Python files: PASS

- added Python files: 41

### 6. The connector's unit tests pass: PASS

- pytest with OpenMetadata's settings on `tests/unit/topology/database/test_iris*.py`, in the environment synced from the branch's `uv.lock` (groups `test` and `typing`, extra `iris`, Python 3.12): 236 passed, 37 warnings in 7.76s (log `.om-branch/logs/unit-tests.log`)

### 7. Static check (basedpyright) on the connector's sources: PASS

- basedpyright 1.39.3 with OpenMetadata's configuration and baseline (a new error fails), on the 12 Python source file(s) the branch adds or changes, in the environment synced from the branch's `uv.lock` (groups `test` and `typing`, extra `iris`, Python 3.12): 0 errors, 41 warnings, 0 notes (log `.om-branch/logs/static-check.log`)

## Sizes

| | GB |
|---|---|
| Work directory | 3.5 |
| Git objects | 0.4 |
| UI `node_modules` | 1.3 |
| Python environment (checks 3, 6, 7) | 1.1 |
| OpenMetadata's tool environments (`ingestion/.nox`) | 0.1 |
| Free on the filesystem | 940.3 |
