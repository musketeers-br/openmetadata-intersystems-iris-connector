# Implementation Plan: UI help, docs, TLS and demo

**Branch**: `008-ui-docs-demo` (from `main` at `7f91273`, which has specs 000–006; the dbt parts need spec 007 merged) | **Date**: 2026-11-28 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/008-ui-docs-demo/spec.md`

## Summary

The first-run experience: an en-US help panel, TLS through the official driver, a connector page whose
type table and limitation links are checked, and a demo on images built from this repository.

- **Help panel**: overlay `public/locales/en-US/Database/Iris.md`, with one `$$section` per form field. An
  offline check compares it with `irisConnection.json` (research R1, R2).
- **TLS, reopened 2026-11-30, eight decisions settled by the user** (spec Clarifications; R3, R4, R5): `IrisConnection._get_client` wires `sslConfig` to the driver.
  - It writes one settings file per process, one section per connection, with the hostname checked when a CA
    is given, and passes `connect_args["sslconfig"]`.
  - It leaves a user's `ISC_SSLconfigurations` alone without `sslConfig`, and adds a timeout hint.
  - Tests: unit tests; integration tests on `latest-em` cells with TLS optional on the cell's IRIS and
    certificates generated at test time; one manual run with TLS required.
  - The README warns about the plaintext risk first. No schema change: `sslConfig` exists since spec 000, and
    there is no SSL mode field.
- **Docs**: `docs/connector/iris/{index,yaml}.md` in OpenMetadata's layout.
  - The type table is rendered from `iris/types.py` (`make docs-types`) and checked in CI
    (`make docs-check`).
  - Every limitation links a gap entry, checked both ways by an offline test with a reviewed allow-list
    (R6, R7).
- **Demo**: `make demo-up` layers `demo/compose.override.yml` over OpenMetadata's 2.1.1 quickstart compose.
  It uses the overlay images, an IRIS Community service pinned by version tag, `iris-demo-*` names and named
  volumes.
  - There are seed, TLS and teardown targets, three workflow files run in the ingestion container, and a
    README with numbered steps.
  - There is a timed dry run by the reviewer and a 3–5 minute video (R8, R9, R11).

## Technical Context

**Language/Version**: Python 3.11 (connector, tests, checks), Markdown (help, docs), POSIX shell (scripts),
Docker Compose v2.

**Primary Dependencies**: OpenMetadata 2.1.1 (`SSLManager`, `ServiceDocPanel`, quickstart compose),
`intersystems-irispython` 5.4.1 (`sslconfig`), `sqlalchemy-intersystems-iris` 1.0.2, `openssl` (tests, demo).

**Storage**: N/A (demo data is the shared fixtures in a throwaway IRIS container).

**Testing**: pytest. Unit: `test_iris_tls.py`. Offline: `test_help_panel.py` and `test_docs_links.py` in
`pytest fixtures`. Integration: `test_tls.py` on `latest-em` cells. `make docs-check` runs in CI.

**Target Platform**: macOS or Linux with Docker (8 GB for the demo), GitHub-hosted runners for CI.

**Project Type**: connector overlay, docs and demo tooling.

**Performance Goals**: demo in about 30 minutes or less from `make demo-up`, images built (SC-003).

**Constraints**:
- official driver only;
- no certificate or key content in logs;
- the demo touches only its own containers and volumes;
- en-US;
- the planning repository is frozen, so every decision is recorded here.

**Scale/Scope**: about 12 help sections, 2 docs pages, 1 connection function, 3 workflow files, 2 TLS scripts.

## Constitution Check

| Gate | Plan | Status |
|---|---|---|
| I. Framework First | OpenMetadata's `ServiceDocPanel` markdown, `SSLManager` temp files and quickstart compose, reused unchanged | ✅ |
| II. Official Driver Only | TLS through the driver's own `sslconfig`; no tunnel or proxy | ✅ |
| III. IRIS Fidelity | Docs state Namespace → Database and exact case; the type table comes from the one map | ✅ |
| IV. Least Privilege | Docs give the minimal grants per feature (spec 005); the demo's service can use `omd_reader` | ✅ |
| V. Nothing Silent | Every limitation links a gap entry; the hidden ones are listed with reasons | ✅ |
| VI. Tested on the Matrix | Offline checks in every cell. TLS is unit-tested, integration-tested on the `latest-em` cells (TLS optional on the server, certificates at test time), and run once by hand with TLS required. Other tracks skip with a reason | ✅ with the noted limit |
| VII. Upstream-Ready | OpenMetadata's help and docs layouts; the UI recording comes from the demo video | ✅ |
| VIII. English Artifacts | ✅ | ✅ |
| Workflow: spike reviewed first | No spike feeds this spec | ✅ n/a |

**Post-design re-check**: unchanged. ADR-0003 gains a pointer to the docs' licence section. No new ADR: TLS
reuses existing mechanisms, which research R3 documents.

## Project Structure

### Documentation (this feature)

```text
specs/008-ui-docs-demo/
├── plan.md               # this file
├── research.md           # R1 help, R2 help check, R3 TLS mapping (probe), R4 TLS check, R5 IRIS TLS (probe),
│                         #   R6 docs, R7 gap links, R8 demo compose, R9 workflows, R10 image rebuild, R11 dry run
├── data-model.md         # help sections, TLS mapping table, docs sections, demo files
├── quickstart.md         # Q1–Q5
├── contracts/interfaces.md
├── checklists/requirements.md
└── tasks.md              # /speckit-tasks
```

### Source code

```text
# OpenMetadata tree (edited in .om/, exported to overlay/)
overlay/openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md   # new
overlay/ingestion/src/metadata/ingestion/source/database/iris/connection.py           # + TLS mapping
overlay/ingestion/tests/unit/topology/database/test_iris_tls.py                       # new
overlay/ingestion/tests/integration/iris/test_tls.py                                  # new, latest-em cells
overlay/openmetadata-spec/.../database/irisConnection.json                            # descriptions only, if the panel needs them

# Dev-repo files
docs/connector/iris/index.md, docs/connector/iris/yaml.md     # new
scripts/docs-types.sh                                         # new
scripts/om-image.sh                                           # INGESTION_DEPENDENCY=iris,dbt (R9)
fixtures/iris/test_help_panel.py, fixtures/iris/test_docs_links.py   # new
demo/compose.override.yml, demo/workflows/*.yaml, demo/tls/*.sh, demo/README.md   # new
demo/tls/enable-tls.py                                        # new: required TLS for the demo, reusing tests/integration/iris/tls.py (IrisTls, Native API)
overlay/ingestion/tests/integration/iris/tls.py               # + a `level` argument on IrisTls.start() (default optional; fixture owner's review)
Makefile                                                      # docs-types, docs-check, demo-up/seed/ingest/tls/down
.github/workflows/iris-matrix.yml                             # docs-check step
GAP-REPORT.md                                                 # GAP-023 (dialect URL query), GAP-024 (driver TLS settings file)
README.md                                                     # plaintext warning first (FR-010c), then links
docs/adr/0003-driver-optional-extra.md                        # pointer to the docs licence section
README.md                                                     # link to docs and demo
```

**Structure Decision**:

- **Docs in two pages** (UI and YAML), as OpenMetadata's connector docs are split, so spec 009 copies them
  as they are.
- **No compose copy**: the demo is an override of the pinned OpenMetadata compose inside `.om/`, so it
  cannot drift from 2.1.1.
- **The TLS mapping stays in `iris/connection.py`**: there is no patch to OpenMetadata's shared
  `ssl_manager.py`.

## Docker Footprint

| Item | Change | Size |
|---|---|---|
| Images, new | **none**. IRIS Community is pinned by version tag, `containers.intersystems.com/intersystems/iris-community:2026.1` (a digest is dropped by the registry once the tag moves on). Postgres and Elasticsearch are OpenMetadata's pinned 2.1.1 images, already local | 0 |
| Images, rebuilt in place | `openmetadata-iris/openmetadata-server:2.1.1-iris` (help panel in the UI bundle) and `openmetadata-iris/openmetadata-ingestion:2.1.1-iris` (TLS code; `iris,dbt` extras), by one `make om-image` with the layer cache and the `om-iris-m2` volume, **not** `--no-cache` (R10) | server ~1.1 GB; ingestion 5.55 GB + dbt extra delta (measured; fallback above +200 MB) |
| Dangling layers after the rebuild | the replaced layers of the two tags | up to ~6.6 GB reclaimable; no prune without the user's ok |
| Containers | demo: `iris-demo-{postgresql,elasticsearch,migrate,server,ingestion,iris}`, only while the demo runs | ~0.8 GB writable layers while running |
| Volumes | `iris-demo-pg` (Postgres data), plus OpenMetadata's `es-data` and three `ingestion-volume-*` under project `iris-demo`; IRIS data stays in its container (throwaway) | ~0.6 GB, removed by `make demo-down` |
| Compose files | one override (`demo/compose.override.yml`); OpenMetadata's compose reused from `.om/` | — |
| `.dockerignore` | unchanged; `om-image` builds from `.om` with OpenMetadata's own ignore files | — |
| CI | one `make docs-check` step in `overlay-roundtrip`. The TLS tests use the `iris_tls` fixture (PR #26: Native API, no Docker access), with no workflow step, no new job and no image | ~0 |

The only rebuild is the one `make om-image` the help panel and TLS code need. No task depends on a
rebuild without cache.

## Build order

1. **README warning** (FR-010c) and **T-probe again** with the `Security.Servers` setup (R5): confirm the
   runtime facts of R3. If they do not hold, stop and revise the plan.
2. **Help panel** `Iris.md` and its offline check.
3. **TLS wiring** in `IrisConnection._get_client`, with unit tests first; then `test_tls.py` on the
   `iris_tls` fixture.
4. **Docs skeleton** in OpenMetadata's layout, `docs-types.sh` and the docs check in CI.
5. **Docs content** from specs 003–007, the limitations table and the link check with its allow-list.
6. **Demo**: the override, the make targets, the workflows and the TLS scripts. Then `make om-image` once
   (`iris,dbt`), and the manual TLS run with TLS required. GAP-023 and GAP-024 with their docs rows.
7. **README** with numbered steps; the timed dry run by the reviewer; fixes.
8. **Video**, linked in the README.
9. A separate CI TLS job: cut.

## Dependencies

- **Spec 000**: the form, `sslConfig` in the schema, `make om-image`.
- **Spec 001**: the loader, `pytest fixtures` in every cell, the matrix workflow.
- **Specs 002–006**: the behavior and the quickstart notes the docs describe.
- **Spec 007**: merged (PR #27). The dbt artifacts, GAP-021 and GAP-022, and the dbt notes are on `main`.
  Catalog v7 (PR #28, spec 004) adds the VECTOR fixtures and the reader_dict grant on
  `%Dictionary.CompiledProperty`.
- **PR #26**: the `iris_tls` fixture (optional TLS on `latest-em` cells, restored at session end), used
  by T008 and, with a `level` argument, by the demo.
- **Spec 009**: copies `docs/connector/iris/` upstream.
- **Settled**: T028 is done in PR #25 (README warning, not yet merged). The fixture owner approved T008's TLS toggle with six conditions (tasks T008, research R4).
- **Merged since this branch started** (`7f91273` → `main` `7965d3c`): #21–#29. #22 changed `iris/connection.py`
  (basedpyright), which T006 edits. #25 put the README TLS warning on `main`. #26 added `iris_tls`. #28 made
  VECTOR detail read `%Dictionary.CompiledProperty`. **Rebase onto `main` before T006**, keeping the
  uncommitted 008 work.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Integration tests change the `latest-em` cell's superserver TLS setting (optional TLS, restored at the end) | A real TLS server is needed, and a separate CI job is cut | It goes through the fixture owner's `iris_tls` (PR #26), which meets his six conditions; the README test rule already names it |
| A process-wide environment variable (`ISC_SSLconfigurations`) for the driver's TLS | The driver reads TLS settings only from a named section of a settings file | There is no per-connection CA argument in driver 5.4.1; a tunnel would break Principle II. One file per process with one section per connection, written under a lock, keeps several services apart (GAP-024) |
| The demo's workflows use `iris:1972`, not `127.0.0.1` | They run in the ingestion container, on the compose network | Host-run workflows would need the developer environment and a second host address for the UI's Test connection |
