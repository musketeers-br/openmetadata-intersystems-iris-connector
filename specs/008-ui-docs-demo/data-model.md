# Data model: UI help, docs, TLS and demo

## Help sections (`Iris.md`)

| Anchor id | Field | Must say |
|---|---|---|
| `scheme` | SQLAlchemy scheme | the default, and that only the official dialect is supported |
| `username` | login | a login with `SELECT` on the target schemas is enough; points to the grants section |
| `authType` | Auth Config | Basic auth is the only option (username and password) |
| `password` | Basic auth password | stored as a secret |
| `hostPort` | host and superserver port | `host:port`; the superserver port (default 1972), not the web port |
| `namespace` | Namespace | one service is one Namespace, which becomes the Database |
| `caCertificate`, `sslCertificate`, `sslKey` | TLS | CA alone for server verification; certificate and key together for client auth |
| `connectionOptions` | URL options | **no effect for IRIS**: the dialect ignores the URL query (GAP-023); use `connectionArguments` |
| `connectionArguments` | driver arguments | passed to the driver; `sslconfig` is set by the TLS fields, so leave it out unless TLS is set up by hand |
| `databaseFilterPattern`, `schemaFilterPattern`, `tableFilterPattern` | filters | the default system-schema exclusions (spec 002) |

Not documented in the panel: `type`, and the `supports*` flags. These are not form fields.

## TLS settings → driver arguments

| `sslConfig` given | Section written to the process's settings file | Connect arguments and variable |
|---|---|---|
| none | none | none; `ISC_SSLconfigurations` left as the user set it, or unset |
| `caCertificate` | `TLSMinVersion=16`, `TLSMaxVersion=32`, `VerifyPeer=2`, `VerifyHost=1`, `CAFile=<temp CA>` | `sslconfig=<section>`; `ISC_SSLconfigurations=<process file>` |
| CA + `sslCertificate` + `sslKey` | the CA case + `CertFile`, `KeyFile`, `KeyType=2` | same |
| certificate and key, no CA | `VerifyPeer=0` + `CertFile`, `KeyFile`, `KeyType=2` (encrypts, does not authenticate the server; documented) | same |
| `sslCertificate` without `sslKey`, or the reverse | — | error before connecting, naming the missing part |

- One settings file per process, written under a lock, with one section per connection
  (`omd_<unique id>`). If the user had set `ISC_SSLconfigurations`, the file starts with a copy of theirs.
- Temp files (CA, certificate, key, settings file) are user-only. They are removed by OpenMetadata's clean-up
  where it runs, and otherwise at process exit.
- The runtime behavior of these keys is re-checked by T001 (research R3).

## Docs pages (`docs/connector/iris/`)

| Page | Sections (OpenMetadata layout) | Generated or checked |
|---|---|---|
| `index.md` | Requirements (versions, `iris` extra and licence, grants per feature, VECTOR grant) · Metadata ingestion (UI) · Scheduling · Related: profiler (matrix, sampling, `threadCount`), data quality, dbt, lineage · Namespace → Database · Supported features · Type mapping · Known limitations · Troubleshooting (TLS: the fields, hostname checking, the settings file and `ISC_SSLconfigurations`, the timeout hint, encryption without a CA through `connectionArguments`, GAP-024) | type table rendered (R6); limitation links checked (R7) |
| `yaml.md` | the same flow from YAML: metadata, profiler, data quality, dbt workflow examples | links checked |

Known-limitations row: `| What you see | Why | Gap |`, with `[GAP-NNN](../../../GAP-REPORT.md#gap-nnn-…)`.

## Demo (`demo/`)

| File | Role |
|---|---|
| `compose.override.yml` | images, container names, named Postgres volume, `iris` service (R8) |
| `workflows/metadata.yaml`, `profiler.yaml`, `dbt.yaml` | run in the ingestion container against `iris:1972` (R9) |
| `tls/enable-tls.py` | required superserver TLS for the demo, reusing `IrisTls` (Native API, certificates generated with `cryptography`); writes `tls/out/ca.pem` |
| `README.md` | prerequisites, numbered steps with what you should see, ports, teardown, timing, video link |

Make targets: `demo-up`, `demo-seed`, `demo-ingest`, `demo-tls`, `demo-down`.

## Gap coverage

Every `GAP-REPORT.md` entry is linked from the docs or is listed in `HIDDEN_FROM_USERS` with a reason
(R7). GAP-021 and GAP-022 come from spec 007 and need it merged. GAP-023 (dialect
ignores the URL query) and GAP-024 (driver TLS only through a process-wide settings file) are added by
this spec (research R5a), each with a limitations row. The connector ignoring `sslConfig` is a defect fixed
here, not a gap.
