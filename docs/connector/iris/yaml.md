# Run the IRIS connector with YAML

The same flow as [index.md](index.md), with workflow files and the `metadata` command. Install the connector
first (`pip install "openmetadata-ingestion[iris]"`, see Requirements there).

Every example needs an OpenMetadata server address and a bot token under `workflowConfig`. Replace the values
in angle brackets. When the workflow runs on your machine and IRIS runs in Docker, use `127.0.0.1:1972`; inside a
Docker network, use the container name.

## Metadata

```yaml
source:
  type: iris
  serviceName: iris_local
  serviceConnection:
    config:
      type: Iris
      hostPort: 127.0.0.1:1972
      username: omd_ingest
      authType:
        password: <password>
      namespace: USER
  sourceConfig:
    config:
      type: DatabaseMetadata
      includeViews: true
      # A pipeline pattern replaces the connection's default completely (GAP-012):
      # repeat the system-schema exclusions if you set one.
      schemaFilterPattern:
        excludes: ["^%", "^INFORMATION_SCHEMA$", "(?-i:^Ens(?:$|[A-Z_]))"]
sink:
  type: metadata-rest
  config: {}
workflowConfig:
  openMetadataServerConfig:
    hostPort: http://localhost:8585/api
    authProvider: openmetadata
    securityConfig:
      jwtToken: <token>
```

```bash
metadata ingest -c metadata.yaml
```

## Profiler

```yaml
source:
  type: iris
  serviceName: iris_local
  serviceConnection:
    config:
      type: Iris
      hostPort: 127.0.0.1:1972
      username: omd_ingest
      authType:
        password: <password>
      namespace: USER
  sourceConfig:
    config:
      type: Profiler
      schemaFilterPattern:
        includes: ["^Clinic$"]
processor:
  type: orm-profiler
  config: {}
sink:
  type: metadata-rest
  config: {}
workflowConfig:
  openMetadataServerConfig:
    hostPort: http://localhost:8585/api
    authProvider: openmetadata
    securityConfig:
      jwtToken: <token>
```

## Data quality

```yaml
source:
  type: TestSuite
  serviceName: iris_local
  sourceConfig:
    config:
      type: TestSuite
      entityFullyQualifiedName: iris_local.USER.Clinic.Patient
processor:
  type: orm-test-runner
  config:
    testCases:
      - name: patient_has_rows
        testDefinitionName: tableRowCountToBeBetween
        entityLink: "<#E::table::iris_local.USER.Clinic.Patient>"
        parameterValues:
          - name: minValue
            value: 1
sink:
  type: metadata-rest
  config: {}
workflowConfig:
  openMetadataServerConfig:
    hostPort: http://localhost:8585/api
    authProvider: openmetadata
    securityConfig:
      jwtToken: <token>
```

## dbt

dbt runs in its own environment and writes three artifacts. OpenMetadata reads them; it does not run dbt.

```yaml
source:
  type: dbt
  serviceName: iris_local
  sourceConfig:
    config:
      type: DBT
      dbtConfigSource:
        dbtConfigType: local
        dbtCatalogFilePath: <path>/catalog.json
        dbtManifestFilePath: <path>/manifest.json
        dbtRunResultsFilePath: <path>/run_results.json
sink:
  type: metadata-rest
  config: {}
workflowConfig:
  openMetadataServerConfig:
    hostPort: http://localhost:8585/api
    authProvider: openmetadata
    securityConfig:
      jwtToken: <token>
```
