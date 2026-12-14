# Research: UI help, docs, TLS and demo

No spike feeds this spec. Each decision below is from reading OpenMetadata 2.1.1 (the dev repo's `.om/`),
the official driver 5.4.1, and specs 000–007. The first implementation task (T-probe) checks the TLS
decisions. Its 2026-11-28 run used the wrong server setting; TLS was reopened on 2026-11-30 (R3, R5).

## R1 — Help panel mechanism

- **Decision**: a new overlay file `openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md`.
- **Evidence**: `ServiceDocPanel.tsx` loads `${language}/${serviceType}/${serviceName}.md`, falling back
  to en-US, and focusing a field scrolls to the `$$section … $(id="<field>")` block whose id equals the
  field's JSON-schema property. `Mysql.md` is the model: a requirements part, then one `$$section` per field
  (`hostPort`, `username`, `password`, `caCertificate`, `sslCertificate`, `sslKey`, `connectionOptions`,
  `connectionArguments`, the filter patterns).
- **Field list** (from `irisConnection.json`): `scheme`, `username`, `authType` (a `oneOf` with Basic auth
  only, rendered as an "Auth Config" section plus its `password` field, as in `Mysql.md`), `hostPort`,
  `namespace`, `sslConfig` (rendered as `caCertificate`, `sslCertificate`, `sslKey`), `connectionOptions`,
  `connectionArguments`, `databaseFilterPattern`, `schemaFilterPattern`, `tableFilterPattern`. The
  `supports*` flags and `type` are not shown in the form and get no section.
- **Shows in the UI only after `make om-image`**: the UI is bundled in the server image.
- **Alternatives considered**: field descriptions in the JSON schema only — rejected. They are tooltips,
  not the panel FR-001 asks for. They are still kept accurate, because the docs reuse them.

## R2 — Help check

- **Decision**: `fixtures/iris/test_help_panel.py`, an offline test. It reads `irisConnection.json`, expands
  `sslConfig` into its three ids and `authType` into `authType` plus `password` (from `basicAuth.json`),
  drops the non-form properties (`type`, `supports*`), and compares the
  result with the `$(id="…")` anchors in `Iris.md`. It fails, naming the field, on a field without a
  section or a section without a field (FR-003). It runs in every cell's `pytest fixtures` step, so no
  workflow change is needed.

## R3 — TLS through the official driver (reopened 2026-11-30)

The eight decisions referred to below are the user's, decided 2026-11-30 (spec, "TLS reopened").

- **Verified in this repository** (code read, 2026-11-30):
  - **the connector ignores `sslConfig`**: `iris/connection.py` has no TLS code. `IrisConnection._get_client`
    calls `create_generic_db_connection` with `get_connection_args_common`, so only `connectionArguments`
    reach the driver;
  - **the dialect drops the URL query**: `sqlalchemy_intersystems_iris` 1.0.2's `create_connect_args` builds
    a fixed dict (hostname, port, namespace, username, password, `autoCommit`) and never reads `url.query`. So
    the `connectionOptions` that `get_connection_url` appends to the URL have no effect;
  - **OpenMetadata's TLS hook skips IRIS**: `check_ssl_and_init` has no IRIS registration, so it returns
    `None`. `get_ssl_connection` (sampler, profiler) never calls `cleanup_temp_files`; `CommonDbSourceService`
    does, on close;
  - the precedent for wiring TLS in a connector's own client builder: Db2's and Hive's `connection.py`;
  - the driver docstring (`iris/_elsdk_.py`): `sslconfig` is a section name in the file
    `ISC_SSLconfigurations` points to.
- **Since verified by the fixture owner's `iris_tls` tests** (PR #26, `test_tls_fixture.py`, `latest-em`,
  driver only): plaintext still accepted with optional TLS; the CA connects and another CA fails; a wrong-host
  certificate passes on the chain alone and fails with `VerifyHost=1`; client certificates required and
  accepted; the `Security.Servers` setup. T001 (reduced) checks the rest: the dialect's `connect_args` route,
  the timeout with required TLS, and two sections and re-reading of one file.
- **T001 outcome (2026-12-02, `latest-em` 2026.1, scratchpad script on `iris_tls`'s helper, not committed)**:
  1. `sslconfig` passed through the official dialect's `connect_args` reaches the driver: with the server on
     required TLS, a connect with `connect_args={"sslconfig": "omd_a"}` works;
  2. with `SSLSupportLevel=2`, a connection without `sslconfig` fails with "Communication timed out"
     (error code 60);
  3. two sections in one settings file both work, and a section appended to the file after the first connect
     is read by the next connect in the same process;
  4. a URL-query `sslconfig` is not used (the dialect drops the query), as read in the code.
  A lesson for the script: with TLS required, even the administrator's plaintext connection times out, so the
  server must be put back through a TLS connection (or `docker exec`).
- **Originally not verified here** (no IRIS run in that planning pass):
  - plaintext with TLS optional on the server;
  - the 5 s "Communication timed out" with TLS required;
  - the file being read on every connect;
  - several sections in one file;
  - `VerifyPeer=2` checking the chain only, and `VerifyHost=1` adding the hostname check;
  - mutual TLS with `CertFile`, `KeyFile` and `KeyType=2`;
  - the `Security.Servers` setup.
- **Decision** (decision 1, option B):
  - `IrisConnection._get_client` builds an OpenMetadata `SSLManager` from `sslConfig` (CA, certificate and
    key in user-only temp files);
  - it appends one section per connection to **one settings file per process**, under a lock. That section
    holds `TLSMinVersion=16` and `TLSMaxVersion=32`, plus:
    - with a CA: `VerifyPeer=2`, `VerifyHost=1` (decision 2) and `CAFile`;
    - otherwise: `VerifyPeer=0`;
    - with both a certificate and a key: `CertFile`, `KeyFile` and `KeyType=2`;
  - it sets `ISC_SSLconfigurations` to that file and `connect_args["sslconfig"]` to the section name.
  - Without `sslConfig`, nothing changes and the variable is left alone. With `sslConfig` and a user-set
    variable, the connector's file starts with a copy of the user's file (decision 4).
  - An incomplete certificate/key pair raises before connecting.
  - The `do_connect` listener (`preset_dialect_state`, ADR-0015) sees the same connect arguments, so it also
    works over TLS.
- **Temp files**: they live until `CommonDbSourceService` cleans them up, or until the process exits for the
  `get_ssl_connection` paths, as for every OpenMetadata connector. The settings file is removed with them.
- **Timeout hint** (decision 5): Test connection's connect step adds "the server may require TLS; fill in the
  SSL settings" to "Communication timed out" when `sslConfig` is empty.
- **Alternatives considered**:
  - registering IRIS in `utils/ssl_manager.py` (option A): rejected, it is one more patch to a shared file
    for no gain;
  - an SSL mode field: out of v1 (decision 3), since it would change spec 000's schema;
  - a tunnel or proxy: rejected (FR-005).

## R4 — TLS checks

- **Unit** (`test_iris_tls.py`):
  - the settings-file content for each case;
  - the connect arguments;
  - one file per process with several sections;
  - the variable left alone without `sslConfig`;
  - the copy of a user's file;
  - the incomplete pairs, the 0600 permissions, and no secret in logs;
  - the timeout hint.
- **Integration on the `latest-em` cell** (`test_tls.py`, decision 8): it uses the fixture owner's `iris_tls`
  fixture (PR #26, `tests/integration/iris/tls.py`).
  - The fixture makes this session's certificates with `cryptography`, writes them into the instance, and
    turns **optional** TLS on, all from the administrator through the driver's Native API in `%SYS`; there is no
    `docker cp`. At session end it restores the previous settings and deletes its configuration and files, and
    it cleans up after a killed session.
  - It offers `ca`, `other_ca`, `client`, `certificate_for_another_host()` and
    `client_certificate_required()`.
  - It meets the six conditions the fixture owner set on 2026-11-30, and the README's test rule already names
    it.
  - `test_tls.py` adds only the connector's side: the cell's own login with `sslConfig`, through
    `IrisConnection` and its test-connection steps. No workflow step is added.
- **By hand, once, on the demo** with TLS **required** (`SSLSupportLevel=2`): Test connection, a metadata
  ingestion, the plaintext-refused case with the timeout hint, and a log grep for `BEGIN CERTIFICATE` and
  `BEGIN PRIVATE KEY`.
  - **Run, 2026-12-03 (T020)**: demo stack `iris-demo` (`make demo-up` 65 s, `make demo-seed` 3 s, fixtures v7),
    IRIS for UNIX 2026.1 (Build 234U), `latest-em`, `make demo-tls` (1 s), TLS required. The checks ran from
    inside the ingestion container with `hostPort: iris:1972` and the connector's `sslConfig`, as the UI and the
    agents use it, with a token of the demo's own ingestion-bot (never written down). They did **not** go
    through the browser: the Test connection steps are the connector's own (`CheckAccess` and the rest, run at
    the start of the workflow), not the UI page.
    - Plaintext from the host: refused (communication timeout). The driver's timeout error carries the hint
      "The server may require TLS: fill in the SSL settings."
    - Right CA (`demo/tls/out/ca.pem`): connects; `CheckAccess` passes; the metadata agent ends with 0 errors,
      `Success % 100` (20 processed records in the source step, 3 warnings, 8 s).
    - No CA: fails on `CheckAccess`, with the TLS hint; the workflow stops (`SourceConnectionException`).
    - Wrong CA (another self-signed CA): fails on `CheckAccess` (`SSL_ERROR_SSL`, "protocol error"); the
      workflow stops.
    - Logs of `iris-demo-iris`, `iris-demo-openmetadata-server` and `iris-demo-ingestion`, after all of the
      above: 0 matches for `BEGIN CERTIFICATE` and `BEGIN PRIVATE KEY`.
    - First attempt failed with `X509_check_host failed`: the fixture's server certificate named only
      `127.0.0.1` and `localhost`, not `iris`. `enable-tls.py` now adds `iris` to the certificate's names.
    - Not done: the browser steps (paste the CA in SSL CA, click Test connection, clear it) and the 3 warnings'
      cause was not read. `make demo-tls-off` was run afterwards. The test service the run created was
      hard-deleted.
- **Cut**: a separate CI job `iris-latest-em-tls`.

## R5 — Superserver TLS on IRIS Community

- **Lesson (2026-11-28 probe)**: TLS did not answer because the probe set `Security.System.SSLSuperServer`,
  which does not turn superserver TLS on. The "document only" decision and its "TLS not working" gap entry
  are withdrawn.
- **Working setup** (collaborator's notes, 2026.1; re-checked by T001):
  1. `Security.SSLConfigs.Create("<name>", .p)` with `CertificateFile`, `PrivateKeyFile`, `CAFile`, `Type=1`,
     `Enabled=1`, and `VerifyPeer` 0 (or 3 to require a client certificate);
  2. open `Security.Servers` `"1972||0.0.0.0"` and set `SSLConfig="<name>"` and `SSLSupportLevel` (1
     optional, 2 required);
  3. `%Save()`.

  It takes effect on the next connection, with no restart. `iris_tls` does the same through the Native API
  and writes the certificate files into the instance itself, so no Docker access is needed.

## R5a — Gap candidates (real ones only)

- **GAP-023 — the dialect ignores the URL query.** Component: official dialect. Effect: `connectionOptions`
  has no effect for IRIS. Workaround: `connectionArguments`. Reproduction: an engine for
  `iris://…/USER?sslconfig=X` connects in plaintext, while `connect_args={"sslconfig": "X"}` uses TLS.
- **GAP-024 — the driver takes TLS only through a process-wide settings file, with the hostname check off by
  default.** Component: official driver. Effect: the connector keeps one settings file per process and turns
  `VerifyHost` on itself. Reproduction: the settings-file cases of T001.
- **Not gaps**:
  - the connector ignoring `sslConfig`: a defect, fixed in this spec;
  - OpenMetadata's `get_ssl_connection` not cleaning temp files: framework-wide, not IRIS.
- Numbers follow spec 007's GAP-021 and GAP-022; they shift if 007's ids change.

## R6 — Connector docs layout and generated parts

- **Decision**: `docs/connector/iris/index.md` (UI flow) and `docs/connector/iris/yaml.md` (YAML flow). They
  follow OpenMetadata's per-connector page layout: requirements, metadata ingestion, scheduling, related
  features, troubleshooting. Spec 009 copies them upstream.
- **Content sources**:
  - type table: `render_markdown_table()` in `iris/types.py` (spec 003), between markers;
  - VECTOR note: spec 004's quickstart;
  - grants: spec 005's minimal-grants table;
  - profiler matrix and the `threadCount` 5: spec 006's quickstart;
  - dbt: spec 007's "For spec 008";
  - licence: ADR-0003.
- **Type table check**: `scripts/docs-types.sh render|check`, run with `.om/env/bin/python`.
  - `render` rewrites the table between `<!-- iris-types:start -->` and `<!-- iris-types:end -->`;
  - `check` exits 1 when the table differs;
  - CI runs `check` in the `overlay-roundtrip` job, which has `.om/env` (one added step).
- **Limitations**: one table, "Known limitations", with one row per limitation: what the user sees and a
  `GAP-NNN` link.

## R7 — Gap-link check

- **Decision**: `fixtures/iris/test_docs_links.py`, offline. It parses `GAP-REPORT.md` headings and the docs
  pages, and checks:
  - every `GAP-NNN` linked from the docs exists;
  - every entry is linked, unless it is in `HIDDEN_FROM_USERS` in the test, each with a one-line reason
    (spec clarification).
- **Initial allow-list proposal**, reviewed in the docs task:
  - GAP-004 and GAP-005: dialect state that the connector presets (ADR-0015), invisible to users;
  - GAP-006: a stray `print` in the dialect. **Debatable**: the ingested metadata is unaffected, but it
    writes one stdout line per reflected column, which users see in the ingestion logs. Keep it hidden only
    if the reviewer agrees; otherwise give it a limitations row ("noisy ingestion logs");
  - GAP-020: the connector compiles around it.

  Every other entry, GAP-021 and GAP-022 included, must be linked.

## R8 — Demo compose (Docker footprint)

- **Decision**: no new image, and no copied OpenMetadata compose file. `make demo-up` runs one command:

  ```bash
  docker compose -p iris-demo -f .om/docker/docker-compose-quickstart/docker-compose-postgres.yml -f demo/compose.override.yml up -d
  ```

- **`demo/compose.override.yml`**:
  - server, migrate and ingestion images → `openmetadata-iris/openmetadata-{server,ingestion}:2.1.1-iris`
    (from `make om-image`); postgres and elasticsearch stay OpenMetadata's pinned 2.1.1 images;
  - every `container_name` → `iris-demo-*`, so the demo never collides with a developer stack;
  - Postgres data on a named volume `iris-demo-pg` instead of the bind mount under `.om/`. The other
    volumes keep their names under project `iris-demo`;
  - a service `iris`: IRIS Community pinned by version tag
    (`containers.intersystems.com/intersystems/iris-community:2026.1`; a digest is dropped by the registry once the tag moves on), with
    ports `11972:1972` and `15273:52773` and a healthcheck. Its data stays in the container, throwaway.
- **Seeding**: `make demo-seed` runs the password unexpire step in `iris-demo-iris`, then
  `IRIS_PORT=11972 fixtures/iris/seed.py` from the host (plain venv, `fixtures/iris/requirements.txt`).
- **Teardown**: `make demo-down` runs `docker compose -p iris-demo … down -v`, which removes only
  project `iris-demo`'s containers, network and volumes.
- **Ports**: 8585/8586 (server), 8080 (Airflow), 11972 and 15273 (IRIS). A developer stack on the same
  ports must be stopped first; the README says how.

## R9 — Demo workflows

- **Decision**: the demo creates the service in the UI (that is where the help panel and Test connection
  are shown). The service's host is `iris:1972`, the compose network name, because Test connection and
  UI-run agents run in the ingestion container.
- **Workflow files** `demo/workflows/{metadata,profiler,dbt}.yaml` use the same `iris:1972`. They run inside
  the ingestion container (`docker compose … exec ingestion metadata ingest -c /demo/…`), with `demo/`
  mounted read-only. This is spec FR-017: the IRIS address on the compose network (`iris:1972`), because
  there only the service name works. `127.0.0.1` is only for YAML run on the host (the examples in
  `docs/connector/iris/yaml.md`) and for the host-side seed (`127.0.0.1:11972`); never `localhost`. The
  README says so.
- **dbt in the ingestion image**: the image is built with only the `iris` extra and lacks
  `collate-dbt-artifacts-parser` (checked: `PackageNotFoundError`).
  - Decision: `scripts/om-image.sh` builds the ingestion image with `INGESTION_DEPENDENCY=iris,dbt`;
  - the task measures the size delta;
  - if it adds more than 200 MB, fall back to installing the pinned parser in the running container as a
    README step, and record that.
- **Profiler**: `threadCount: 5` (spec 006).
- **dbt**: spec 007's committed artifacts, mounted from `overlay/ingestion/tests/integration/iris/data/dbt/`.
  This needs spec 007 merged.

## R10 — Images rebuilt by this spec (justified)

- The help panel (UI bundle) and the TLS mapping (ingestion code) only reach the demo through
  `make om-image`. That is one rebuild of both existing tags, with Docker's layer cache and the `om-iris-m2`
  Maven volume, not `--no-cache`.
- The same tags are replaced, so the old layers become dangling: about 1 GB for the server and up to
  5.5 GB for the ingestion image, reclaimable. No `docker prune` without the user's ok.

- **Measured before the rebuild (T019, 2026-12-02)**: the `dbt` extra resolves to 112 pinned packages
  (`collate-dbt-artifacts-parser`, `boto3`, `google-cloud-storage`, `azure-storage-blob`, `azure-identity` and
  their dependencies). Their wheels weigh 28 MB, and installed into an empty venv they take **71 MB**. That is an
  upper bound for the image delta, because the iris image already holds part of them; it is under the 200 MB
  limit, so the extra stays. The real delta from `docker image ls` is recorded here after `make om-image`.

- **Measured after the rebuild (T019, 2026-12-03)**: ingestion `2.1.1-iris` 5.55 GB -> **5.59 GB** (about +40 MB, under
  the 200 MB limit, so the `dbt` extra stays); server `2.1.1-iris` 1.12 GB -> 1.09 GB. The ingestion image imports
  `collate_dbt_artifacts_parser` and the `iris` source package. The `docker image ls` sizes are rounded to 10 MB,
  and the earlier sizes came from the image already on disk, not from a clean build.

## R11 — Dry run and video

- **Dry run** (FR-021): the reviewer follows only `demo/README.md` on a machine without the developer
  stack, with a timer from `make demo-up`. Times per step and every hesitation go in this file; the
  README is fixed after.
- **Video** (FR-022): 3–5 minutes, recorded by the spec owner after the fixes, linked in the README. Its
  hosting is the owner's choice.

### Dry run of 2026-12-13

- **Who and how**: an agent dry run, by an automated agent at Henrique's request, not by a person, so it records
  the timing and the README's gaps but not a first reader's hesitations. The reviewer accepted it as T022 on
  2026-12-14. The
  commands ran in a shell; steps 3 to 5 ran in a headless Chromium with the UI in English (1600×1000). The bot token
  came from the same API the UI's copy button uses and went through `OM_JWT`, never into a file.
- **Machine**: Windows 11, WSL2 Ubuntu 24.04, Docker Desktop 29.10.1 with 7.75 GiB for Docker and 20 CPUs.
  Deviation: another project's IRIS stack (three containers, about 0.8 GB, ports 1972, 52773 and 3000) kept running;
  no port clash. The developer stack's containers were stopped.
- **Code and images**: a fresh clone at `8566a03` (with `.om/` from `make om-import`); images `2.1.1-iris` built on
  2026-12-09; `iris-community:2026.1` already on disk, so `make demo-up` pulled nothing.

| Step | Time | Result |
|---|---|---|
| Port check | 0 s | nothing listening |
| 1. `make demo-up` | 3 min 07 s | exit 0, five containers up, the migration `Exited` |
| 2. `make demo-seed` | 3 s | `FIXTURES OK v7`, IRIS 2026.1 (Build 234U) |
| 3. Sign in | about 1 min (estimate) | empty home page |
| 4. Service and help panel | 3–5 min (estimate) | Test Connection in 5.5 s, 3 of 4 checks; service created |
| 5. Bot token | about 1 min (estimate) | token masked, copy button |
| 6. Metadata | 17 s | exit 0, `Errors: 0`, 100 % |
| 7. Profiler | 24 s | exit 0, Profiler summary `Errors: 2` (`Encounter.Notes`, GAP-017), workflow 98.85 % |
| 8. dbt | 13 s | exit 0, `Errors: 0`, 100 % |
| `make demo-down` | 8 s | no container, volume or network named `iris-demo`; the other stack untouched |

The commands take about 4 minutes; with a person in the UI the whole run is estimated at 10 to 15 minutes, under
the 30 minutes of SC-003.

**What the README did not say**, fixed in `demo/README.md` in the same change unless marked open:

1. `make demo-up` always needs `.om/` (the Compose file comes from there); the README asked for `make om-import` only
   when the images were missing.
2. `make demo-up` took 3 minutes with the images on disk, not 1–2; it also prints a harmless "attribute `version` is
   obsolete" warning.
3. The port check left out 9300, and on WSL with Docker Desktop `lsof` does not see the ports Docker publishes.
4. The UI follows the browser's language; the README's menu names are the English ones.
5. Help panel (quickstart Q5): it passes. For Username, Host and Port, and Namespace the panel opens on the
   connector's requirements and the field's section sits below them (scroll); Password and the SSL fields open on
   their own section. The panel's group header for "Connection" ("Reach your warehouse…", naming account and
   warehouse) is OpenMetadata's generic text, not the connector's. Reviewer's decision: a gap entry, GAP-025.
6. Test Connection shows "Establish Connection" first (not `CheckAccess`), then 3 of 4 checks, with a yellow
   "partially successful" banner because the optional `GetClassDictionary` warns.
7. The wizard has no way to save the service alone: its last button is **Create & Deploy**, which also deploys an
   AutoPilot agent. In the demo that deploy fails, and the service page shows "AutoPilot agents encountered an
   exception": OpenMetadata's agent runner imports `presidio_analyzer`, which the demo's ingestion image lacks
   (it is built with the `iris` and `dbt` extras only, T019). The file workflows are unaffected. Reviewer's
   decision: the README says the message is expected and that the demo uses the file workflows; the image is not
   rebuilt. Adding the PII extra to the demo image is left as a later improvement.
8. The bot list shows **IngestionBot**, not `ingestion-bot`.
9. The profiler's summary says `Errors: 2` for the stream column `Encounter.Notes`, not `Errors: 0`.
10. The profile tab is **Data Observability** (Table Profile, Column Profile, Data Quality), not "Profiler & Data
    Quality".
11. The workflow files still said to replace a token placeholder; they read `OM_JWT`.
12. The demo login `omd_reader` had no grant on `%Dictionary.CompiledProperty`, so `AI.Embedding`'s VECTOR
    columns showed as `varchar(…)` (the documented behaviour without that optional grant). Reviewer's decision: a
    demo-only grant in `make demo-seed` (`demo/vector-grant.py`), with the shared fixtures unchanged. Checked on
    2026-12-14 on the same machine: `make demo-seed` passes twice in a row (the loader recreates the login, and the
    grant runs after it each time); the metadata workflow ends `Errors: 0`, and `Vec`, `Vec4` and `vec_low` are
    cataloged as `vector(double, 3)`, `vector(int, 4)` and `vector(float, 2)`. `GetClassDictionary` still warns,
    because the grant does not cover `%Dictionary.PropertyDefinition`.

As the README describes: the seed, the `GetClassDictionary` `ERROR` line in the metadata log, no system schemas,
60 rows in `Clinic.Patient`, the lineage of `patient_balance` and `stg_active_patient`, the dbt tests `Success`, and a
clean teardown. The optional TLS part was not run.
