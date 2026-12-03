# Contract: test interface

Implements FR-016..FR-022. File: `overlay/ingestion/tests/integration/iris/conftest.py`. Owner: spec 001.
New needs go through the fixture owner.

## Environment (the only interface between CI or Makefile and tests)

| Variable | Example | Meaning |
|---|---|---|
| `IRIS_HOST` | `127.0.0.1` | unset → testcontainers fallback (`latest-em`) |
| `IRIS_PORT` | `1972` | superserver port |
| `IRIS_NAMESPACE` | `USER` | |
| `IRIS_TAG` | `latest-cd` | reporting and tag-specific expectations only; fallback uses it as the image tag (default `latest-em`) |
| `IRIS_LOGIN` | `reader_dict` | `admin` · `reader` · `reader_dict` (default `reader`) |
| `IRIS_ADMIN_USER` / `IRIS_ADMIN_PASSWORD` | `_SYSTEM` / `SYS` | local runs only, same as the loader ([fixture-loader](fixture-loader.md)); default from the catalog's `admin` login; CI never sets them (FR-015, FR-017). The reader logins' credentials always come from the catalog |

## Fixtures (all `scope="session"`)

| Fixture | Type | Contract |
|---|---|---|
| `iris_cell` | frozen dataclass `IrisCell(tag, login, host, port, namespace, username, password, is_admin, has_dict_grant)` + property `name` → `iris-<tag>-<login>` | values from env + catalog; invalid login → `pytest.UsageError` |
| `iris_service_connection` | generated model `IrisConnection` (`metadata.generated.schema.entity.services.connections.database.irisConnection`) for the cell's login: `hostPort`, `username`, `authType=BasicAuth(password=…)`, `namespace` | built from `iris_cell`; no skip, because spec 000 is part of the tree |
| `iris_engine` | SQLAlchemy `Engine`: `metadata.ingestion.source.database.iris.connection.IrisConnection(iris_service_connection).client` | ADR-0015 presets apply because the connector applies them; disposed at session end |
| `iris_admin_service_connection` | generated model `IrisConnection` for the administrator | setup, assertions, and tests that run as admin by design (`test_workflow.py`) |
| `iris_admin_engine` | same, for admin | **only** for setup and assertions, never for the behavior under test |
| `seeded` | `None` | CI and Makefile: runs `self_check` as admin and fails the session if it does not pass. Fallback: `load` first. Every integration test depends on it, directly or through the engines |
| `iris_tls` | `tests.integration.iris.tls.IrisTls` | see [TLS](#tls-iris_tls) below; skips outside the `latest-em` cells |

### TLS (`iris_tls`)

Added for spec 008 (TLS wired to the driver). The fixture turns TLS on, as **optional**, on the cell's
default superserver for the rest of the session, so connections without TLS keep working for every
other test. It runs on the `latest-em` cells only (all three logins) and skips elsewhere with a reason.

| Member | Meaning |
|---|---|
| `ca` | `KeyPair(certificate, key)`, PEM text: the CA that signed the server certificate. Use it as `sslConfig.caCertificate` |
| `other_ca` | a CA that signed nothing on the server: validation must fail with it |
| `client` | a client certificate and key signed by `ca`, for mutual TLS |
| `client_certificate_required()` | context manager: within the block, the server requires a client certificate signed by `ca` |
| `certificate_for_another_host()` | context manager: within the block, the server presents a certificate signed by `ca` for `wronghost.invalid`, so only a hostname check rejects it |
| `tls_required()` | context manager: within the block, TLS is required (`SSLSupportLevel=2`), so a connection without TLS fails |

Outside the fixture, spec 008's demo uses the class directly:
- `IrisTls(..., valid_days=N)` sets how long the certificates stay valid (default 1);
- `start(level=SSL_REQUIRED)` turns TLS on as required instead of optional (`SSL_OPTIONAL`, the default). Any other level is rejected.

How it works:

- **Certificates.** They are generated for each session with `cryptography`, valid for one day unless `valid_days` says otherwise. The server certificate names the cell's host, `localhost` and `127.0.0.1`.
- **Setup without Docker.** The administrator, through the driver's Native API in `%SYS`, writes the server files under the manager directory (`omd-test-tls/`), creates the SSL configuration `OMDTestTLS`, and sets it on the default superserver (`Security.Servers`, `SSLSupportLevel=1`, or `2` with `level=SSL_REQUIRED`).
- **Required TLS.** While TLS is required, the server refuses the administrator's usual connection without TLS. So the administrator then connects over TLS: it checks the server against `ca` (no hostname check) and offers `client`, so `stop()` and the switches keep working. Its client settings file lives in a local temporary directory, removed by `stop()`. `ISC_SSLconfigurations` is set only for the duration of each of its connects, then its previous value comes back. The variable belongs to the whole process, so do not connect from another thread while the administrator connects.
- **Restore.** At session end the fixture restores the superserver's previous `SSLConfig` and `SSLSupportLevel`, and deletes the configuration and the files, even when tests fail.
- **Recovery.** A session that was killed leaves the superserver on `OMDTestTLS`. The next session first returns it to the image default, no TLS, and removes what was left. If that session left TLS required, a connection without TLS is refused, so `start()` connects over TLS without checking the server: the old CA is gone. If `start()` fails before it records the previous settings, teardown changes nothing on the server, and the next session fixes what a killed session left. It still removes the local directory, which `start()` may have written while trying TLS.
- **xdist.** pytest-xdist gives each worker its own session, so each worker would run its own `start()`, and one worker's teardown would undo another's setup. Every test in `tests/integration/iris/` is in `xdist_group("iris_suite")` (rule 5), this fixture's tests and 008's included. With `--dist loadgroup` they all run on one worker. Run with `-n` only together with `--dist loadgroup`. CI and `make test-cell` do not use xdist.
- **Connections.** Each operation opens its own administrator connection: a connection kept open across a change of the TLS settings stopped answering.
- **Self-test.** `test_tls_fixture.py` checks the fixture through the driver alone, with its own settings file and no connector code:
  - a connection without TLS still works;
  - TLS works with `ca`, with `VerifyHost=1`;
  - `other_ca` fails;
  - the other-host certificate fails only with `VerifyHost=1`;
  - mutual TLS fails without `client` and works with it;
  - with TLS required, a connection without TLS fails, TLS with `ca` works, and both switches still work inside the block;
  - `start()` rejects levels other than optional and required, and `valid_days` sets the certificates' lifetime;
  - after a failed `start()`, `stop()` leaves no local files.

  The tests for the last two items need no IRIS but keep `@pytest.mark.iris`, because the runs select `-m iris`.

Private: `_iris_endpoint` yields `(host, port, tag, started_here)` and owns the fallback container
lifecycle. `iris_cell` depends on `seeded`, so every test that asks for its cell checks the fixtures.
Import shared names absolutely (`from tests.integration.iris.data.seed import LOGINS`) and run
pytest from `.om/ingestion`.

## Marker

`@pytest.mark.iris` on every integration test. It is registered by the conftest's `pytest_configure`.
Run selection: `-m iris`.

## Rules for test authors

1. Branch expectations on `iris_cell.has_dict_grant` / `iris_cell.is_admin`, never on `login` strings.
2. A test that does not apply calls `pytest.skip(f"... ({iris_cell.name})")`. Never skip silently,
   never `return` early.
3. Never create IRIS users or datasets. Create objects only in `Scratch`, drop them in a `finally` or
   fixture teardown, and never assert on objects you did not create. Never create or drop
   `Scratch.Keep`: the loader owns it, and it keeps `Scratch` listed in the catalog (GAP-009).
   Never change the instance's security or server settings, with one exception: the TLS settings,
   only through `iris_tls`, which restores them.
4. Need a new shared case? Add it to the fixture catalog (additive) in your spec's PR; the fixture
   owner reviews it.
5. OpenMetadata's root integration conftest applies unchanged: `xdist_group("iris_suite")` is
   automatic, by path, for every test in `tests/integration/iris/`, and image pulls are retried on
   transient registry errors. The group takes effect only with `--dist loadgroup`. Session fixtures
   (`seeded`, `iris_tls`) assume a single session, so under xdist always pass `--dist loadgroup`.
6. Do not read `IRIS_*` variables in a test module. Spec 000's `test_connection.py` and
   `test_workflow.py` did this before the conftest existed, and 001 migrates both to `iris_cell` and
   `iris_service_connection` (FR-025, research R15).
7. Tests that need an OpenMetadata server (spec 000's `test_workflow.py`) skip with a reason when
   `OM_HOST_PORT` / `OM_JWT` are unset, with a module-level `skipif` so no IRIS fixture is set up first. The matrix has no server, so they skip in every cell; that is
   expected and listed in each job summary.

## Placeholder test (`test_harness.py`)

| Test | Assertion | Cells |
|---|---|---|
| `test_select_one` | `SELECT 1` through `iris_engine` returns 1 | all 9 |
| `test_dictionary_toggle` | `SELECT TOP 1 Name FROM %Dictionary.PropertyDefinition` (`CompiledProperty` until fixture catalog v3) succeeds iff `has_dict_grant`; otherwise the error carries `-99` | all 9 |
| `test_cell_identity` | `SELECT $ZVERSION` contains `IRIS`; the value is recorded as a test property for the job summary | all 9 |
