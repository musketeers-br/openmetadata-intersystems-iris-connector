# Contract: commands and checks of spec 008

## Make targets

| Target | Does | Needs |
|---|---|---|
| `make docs-types` | `scripts/docs-types.sh render`: rewrites the type table in `docs/connector/iris/index.md` between `<!-- iris-types:start -->` and `<!-- iris-types:end -->` | `.om/env` |
| `make docs-check` | `scripts/docs-types.sh check`: exit 1 when the table differs from `render_markdown_table()` | `.om/env`; run in CI's `overlay-roundtrip` job |
| `make demo-up` | `docker compose -p iris-demo -f .om/docker/docker-compose-quickstart/docker-compose-postgres.yml -f demo/compose.override.yml up -d` | images from `make om-image` |
| `make demo-seed` | unexpire step in `iris-demo-iris`, then `IRIS_PORT=11972 fixtures/iris/seed.py` | plain venv from `fixtures/iris/requirements.txt` |
| `make demo-tls` | `demo/tls/enable-tls.py required` (reuses `IrisTls`, Native API) | plain venv + `cryptography` |
| `make demo-down` | the same compose command with `down -v` | — |

Paths in `compose.override.yml` that point into this repository (`demo/`, the dbt artifacts) are given as
`${IRIS_DEMO_ROOT}`, which the make targets set to the repository root. Compose resolves relative paths
against the first file's folder, which is inside `.om/`.

## Offline checks (`pytest fixtures`, every cell)

| Test | Fails when |
|---|---|
| `fixtures/iris/test_help_panel.py` | a form field of `irisConnection.json` has no `$(id=…)` section in `Iris.md`, or a section has no field |
| `fixtures/iris/test_docs_links.py` | a docs `GAP-NNN` link has no entry; an entry is neither linked nor in `HIDDEN_FROM_USERS` with a reason |

## TLS

| Item | Value |
|---|---|
| Connection fields | `sslConfig.caCertificate`, `sslConfig.sslCertificate`, `sslConfig.sslKey` (schema unchanged; no SSL mode field) |
| Driver | `connect_args["sslconfig"]=<section>` + `ISC_SSLconfigurations=<process settings file>` (data-model) |
| Server setup | the `iris_tls` fixture (PR #26) for tests; `demo/tls/enable-tls.py` for the demo |
| Unit test | `overlay/ingestion/tests/unit/topology/database/test_iris_tls.py` (research R4) |
| Integration test | `…/tests/integration/iris/test_tls.py`, marker `iris`, on `iris_tls`; runs on `latest-em` cells, skips with a reason elsewhere |
| CI | no workflow change; a separate TLS job is cut |
| Timeout hint | "Communication timed out" with no `sslConfig` → "the server may require TLS; fill in the SSL settings" |
