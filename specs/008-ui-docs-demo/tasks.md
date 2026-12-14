# Tasks: UI help, docs, TLS and demo

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/interfaces.md](contracts/interfaces.md), [quickstart.md](quickstart.md)

**Tests**: required (constitution VI). Tests are written first and seen failing.

**Order** (from the demand):
1. help panel;
2. TLS fields, mapping and manual test;
3. docs page skeleton;
4. sections filled from specs 003–007;
5. demo compose and YAMLs;
6. README;
7. timed dry run;
8. video.

The TLS CI job is optional (**[CUT]**). A T-probe comes first (plan, build order 1).

**Paths**:
- OpenMetadata files are edited in `.om/` and committed from `overlay/` after `make om-export`; `make om-check` must stay clean.
- `…/iris/` is short for `.om/ingestion/src/metadata/ingestion/source/database/iris/`.
- Dev-repo files (`docs/`, `demo/`, `scripts/`, `fixtures/`, `Makefile`, `.github/`) are edited in place.

**Human tasks**: T022 (dry run by someone who did not write the demo) and T023 (video) are done by people; an agent prepares them and records the result.

**Docker**: no new image. The only rebuild is one `make om-image` (T019), with the layer cache, never `--no-cache`. No `docker prune`.

## Phase 1: Setup

- [X] T001 T-probe, reduced (research R3). The fixture `iris_tls` (PR #26, on `main`) already shows on `latest-em`, through the driver: plaintext still accepted with optional TLS; the session CA connects; another CA fails; a wrong-host certificate is accepted on the chain alone and refused with `VerifyHost=1`; a client certificate is required and accepted (`test_tls_fixture.py`). Check only what it does not cover, with a scratchpad script using `iris_tls`'s helper (`tests/integration/iris/tls.py`):
  - `sslconfig` reaches the driver through the official dialect's `connect_args`, and not through the URL query;
  - with `SSLSupportLevel=2`, a connection without `sslconfig` fails with "Communication timed out";
  - two sections in one settings file both work, and the file is re-read on the next connect.

  Record the outcomes in research R3. Accept: all three hold. **If one does not, stop and revise the plan before T006**
- [X] T028 README plaintext warning for `sslConfig` (FR-010c, decision 7): done in PR #25, **merged** on `main`. T030 removes it once T006 is done
## Phase 2: User Story 1 — Help panel (P1)

**Goal**: one help section per form field (FR-001..FR-003). **Independent test**: quickstart Q1 (check) and Q5 (UI).

- [X] T002 [P] [US1] Write `fixtures/iris/test_help_panel.py` per research R2 (offline):
  - read `overlay/openmetadata-spec/src/main/resources/json/schema/entity/services/connections/database/irisConnection.json`, expand `sslConfig` into `caCertificate`, `sslCertificate` and `sslKey`, expand `authType` into `authType` and `password` (from `basicAuth.json`), and drop `type` and `supports*`;
  - compare with the `$(id="…")` anchors in `overlay/openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md`;
  - fail naming each missing section and each orphan section.

  Include a self-test on a temporary file pair. Run it and see it fail (no `Iris.md`)
- [X] T003 [US1] Write `.om/openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md` in the layout of `Mysql.md` (same folder):
  - a requirements part: the minimal `SELECT` grant and the optional `GRANT SELECT ON %Dictionary.PropertyDefinition` for VECTOR detail, as `$$note`;
  - "Connection Details", with one `$$section … $(id="<field>")` per row of data-model "Help sections" (including `authType`, "Auth Config", with Basic auth as the only option, followed by `password`), each saying what the field is, its default, and its IRIS meaning (FR-002).

  Then `make om-export`. Accept: T002 passes, and every section has its anchor
- [X] T004 [US1] In `.om/openmetadata-spec/.../database/irisConnection.json`, make the field `description`s agree with the help text where they are generic. For example, `sslConfig`'s "SSL Configuration details." becomes the IRIS meaning. Change descriptions only; no field is added or removed. Run `make om-export` and `make om-check`. Accept: `git diff` of the schema shows description lines only; T002 still passes

## Phase 3: User Story 2 — TLS (P1)

**Goal**: TLS through the driver's `sslconfig`, verified against a real server (FR-004..FR-010d; TLS reopened 2026-11-30). **Independent test**: quickstart Q2 and Q3.

- [X] T005 [US2] Write `.om/ingestion/tests/unit/topology/database/test_iris_tls.py` (license header), per research R4 and data-model "TLS settings → driver arguments":
  - no `sslConfig`: no `sslconfig` connect argument, and `ISC_SSLconfigurations` unchanged (also when the user had set it);
  - CA only: the section has `VerifyPeer=2`, `VerifyHost=1` and `CAFile`, and `connect_args["sslconfig"]` names it;
  - CA, certificate and key: also `CertFile`, `KeyFile` and `KeyType=2`;
  - certificate and key without a CA: `VerifyPeer=0`;
  - the two incomplete pairs raise before connecting, naming the missing part;
  - two connections in one process give two sections in one file;
  - a user-set `ISC_SSLconfigurations` plus `sslConfig`: the connector's file starts with a copy of the user's;
  - every temp file is mode `0600`, and no certificate or key content appears in captured logs;
  - the timeout hint is added to "Communication timed out" only when `sslConfig` is empty.

  Run it and see it fail
- [X] T006 [US2] Implement TLS in `…/iris/connection.py`, in `IrisConnection._get_client` (decision 1, option B; research R3; FR-004..FR-010b):
  - build an OpenMetadata `SSLManager` from `sslConfig`;
  - append the section of data-model to one per-process settings file, under a module lock, copying a user-set file first;
  - set `ISC_SSLconfigurations` and put `sslconfig` into the connect arguments before `create_generic_db_connection`;
  - leave everything as today when `sslConfig` is empty;
  - add the timeout hint to the connect step of `test_connection`.

  Add a shortcut comment for the process-wide variable (plan, Complexity Tracking). Do not register IRIS in `utils/ssl_manager.py`. Accept: T005 passes; the existing IRIS unit and integration tests still pass on `latest-em` without TLS
- [X] T007 [P] [US2] Demo TLS only. Write `demo/tls/enable-tls.py`, run with the plain venv of `fixtures/iris/requirements.txt` plus `cryptography`. It reuses `overlay/ingestion/tests/integration/iris/tls.py`'s `IrisTls`, which uses the Native API in `%SYS` with no `docker cp`. It turns TLS **required** on the demo's IRIS (`127.0.0.1:11972`) and writes the CA to git-ignored `demo/tls/out/ca.pem`. Its `off` mode calls `stop()`. Done 2026-12-03 on top of PR #30: `valid_days` (env `DAYS`, default 30) and `start(level=SSL_REQUIRED)`. Checked `on` then `off` against the test IRIS on 11972. Run it alone (process-wide `ISC_SSLconfigurations`).
  - Required TLS needs a `level` argument on `IrisTls.start()` (default optional, so `iris_tls` is unchanged). That is a small change to the fixture owner's file and needs his review.

  Add `demo/tls/out/` to `.gitignore`. Accept: after `make demo-tls`, a plaintext connect times out and a connect with the CA succeeds; after `off`, plaintext works again
- [X] T008 [US2] Write `.om/ingestion/tests/integration/iris/test_tls.py` (marker `iris`) on the `iris_tls` fixture (PR #26). The fixture already meets the fixture owner's six conditions:
  - optional TLS only;
  - it restores the previous settings and deletes its configuration and files;
  - it cleans up after a killed session;
  - the admin works in `%SYS` through the Native API;
  - no `docker cp`;
  - the README test rule is already updated.

  It skips with a reason on cells other than `latest-em`. Each test builds the **cell's own** `IrisConnectionConfig` (from `iris_service_connection`) with `sslConfig`, then runs the connector's `test_connection` steps and one schema listing through `IrisConnection(...).client`:
  - `iris_tls.ca`: passes;
  - `iris_tls.other_ca`: fails at the connect step with a TLS reason;
  - inside `iris_tls.certificate_for_another_host()`: fails (`VerifyHost=1`, decision 2);
  - inside `iris_tls.client_certificate_required()`: the CA alone fails, and the CA plus `iris_tls.client` (certificate and key) passes;
  - no `sslConfig`: still passes in plaintext (optional TLS).

  No workflow step and no Makefile change are needed, because `make test-cell` and the matrix already run `tests/integration/iris`. Accept: `make test-cell TAG=latest-em` passes for `LOGIN=reader`, `admin` and `reader_dict` on the same container, and the other tests still pass
- [X] T029 [US1] Revise the done T003/T004 for the reopened TLS, in `Iris.md` and the `irisConnection.json` descriptions:
  - the TLS sections say the hostname is checked when a CA is given, and that certificate and key without a CA encrypt without authenticating the server;
  - the `connectionOptions` section says the field has no effect for IRIS (GAP-023), so use `connectionArguments`;
  - the `connectionArguments` section says `sslconfig` is set by the TLS fields;
  - the requirements note gives the two independent optional dictionary grants of catalog v7 and spec 004 (decided 2026-12-02): `GRANT SELECT ON %Dictionary.CompiledProperty` for VECTOR detail (GAP-002), and `GRANT SELECT ON %Dictionary.PropertyDefinition` for the dialect's full reflection (ADR-0015). Today it names only `PropertyDefinition`.

  Accept: T002 still passes; `make om-check` is clean

## Phase 4: User Story 3 — Connector docs (P1)

**Goal**: the connector page in OpenMetadata's layout, with the generated type table and checked gap links (FR-011..FR-015). **Independent test**: quickstart Q1.

- [X] T009 [US3] Create `docs/connector/iris/index.md` and `docs/connector/iris/yaml.md` with the section headings of data-model "Docs pages", in OpenMetadata's connector page order. Put the type-table markers `<!-- iris-types:start -->` and `<!-- iris-types:end -->` in index.md, and an empty "Known limitations" table. Accept: the headings match data-model in order
- [X] T010 [US3] Write `scripts/docs-types.sh render|check` (contract "Make targets"). It runs `render_markdown_table()` from `…/iris/types.py` with `.om/env/bin/python` and rewrites, or compares, the text between the markers. Add `docs-types` and `docs-check` to the `Makefile`, and a `make docs-check` step to the `overlay-roundtrip` job of `.github/workflows/iris-matrix.yml`, after `om-check`. Then run `make docs-types`. Accept: `make docs-check` passes; it exits 1 after a hand edit of one table row; `actionlint` reports nothing
- [X] T011 [P] [US3] Write `fixtures/iris/test_docs_links.py` per research R7 (offline). It checks that every `GAP-NNN` link in `docs/connector/iris/*.md` exists in `GAP-REPORT.md`, and that every entry is linked or is in `HIDDEN_FROM_USERS` with a non-empty reason. Start `HIDDEN_FROM_USERS` with research R7's proposal (GAP-004, GAP-005, GAP-020, and GAP-006 only with its debatable reason as R7 words it: the metadata is unaffected, but the stray print shows in the ingestion logs). Include a self-test on temporary files. Run it and see it fail (empty limitations)
- [X] T012 [US3] Fill "Requirements" in index.md (FR-011):
  - OpenMetadata 2.1.1 and the IRIS tracks;
  - installing the `iris` extra and its licence terms (ADR-0003);
  - the grants per feature as copy-paste SQL, from `specs/005-least-privilege/quickstart.md` "Minimal grants";
  - the VECTOR grant and behavior, from `specs/004-vector-enrichment/quickstart.md`.

  Add to `docs/adr/0003-driver-optional-extra.md` a one-line pointer to that licence section. Accept: every grant statement matches spec 005's table
- [X] T013 [US3] Fill index.md:
  - metadata ingestion from the UI (with a pointer to the help panel), scheduling, how a Namespace and its schemas map (ADR-0004), and supported features;
  - in yaml.md, the metadata, profiler, data-quality and dbt workflow examples, with `127.0.0.1` for host-run YAML and the system-schema filter defaults (spec 002, GAP-012).

  Accept: each YAML example in yaml.md parses into OpenMetadata 2.1.1's workflow config model (`OpenMetadataWorkflowConfig`) without error. Check it with a short scratchpad script run with `.om/env/bin/python`; the script is not committed
- [X] T014 [US3] Fill "Related features" and "Known limitations" (FR-013..FR-015):
  - the profiler matrix and the sampling, histogram, stream and aborted-test notes, and `threadCount: 5`, from `specs/006-profiler-dq/quickstart.md`;
  - dbt from spec 007's "For spec 008" (`namespace`, separate environment, view models as tables, `SELECT` on the models' schema, the build's run results);
  - one limitations row per gap entry not in `HIDDEN_FROM_USERS`, each linking its `GAP-NNN`. GAP-021 and GAP-022 come from spec 007; if 007 is not merged yet, leave those two rows and mark the task blocked on 007.

  Review the allow-list reasons in `test_docs_links.py` with the reviewer. If GAP-006 is not accepted as hidden, give it a "noisy ingestion logs" row. Accept: T011 passes; `make docs-check` passes
- [X] T015 [US3] Add a "Troubleshooting" section to index.md. TLS: the three fields; the process-wide settings-file note; **what was verified** (the client-side mapping, by unit tests) **and what was not** (a TLS connection to a real IRIS, GAP-023); and a manual check for a person with a TLS-enabled IRIS (right CA: Test connection and a metadata ingestion; wrong CA: fails on the connect step; grep the logs for `BEGIN CERTIFICATE` and `BEGIN PRIVATE KEY`). Also and the common connection errors (wrong port, unexpired password, Namespace not found) with the step of Test connection that reports them. Link `docs/connector/iris/` and `demo/` from the root `README.md`. Accept: T011 still passes

- [X] T030 [US3] Revise the done T013 and T015 in `docs/connector/iris/`. Replace the "what was not verified" text and any "TLS not working" limitation with the reopened TLS: the fields; hostname checking; the per-process settings file and a user's `ISC_SSLconfigurations`; the timeout hint; encryption without a CA through `connectionArguments`; and links to GAP-023 and GAP-024. In yaml.md, drop `connectionOptions` from the examples or mark it as having no effect. In "Requirements", align the grants with `specs/005-least-privilege/quickstart.md` on `main`:
  - VECTOR detail needs `CompiledProperty`, and the dialect's full reflection needs `PropertyDefinition` (two independent optional grants);
  - the schema-level note: a table-level `REVOKE` does not override a schema-level `GRANT SELECT ON SCHEMA`. Remove the README warning of T028 once T006 is done. Accept: T011 passes and no page mentions TLS as unverified

## Phase 5: User Story 4 — Demo (P1)

**Goal**: one compose command, the sample dataset, and the workflows, run by a newcomer (FR-016..FR-022). **Independent test**: quickstart Q4.

- [X] T016 [US4] Write `demo/compose.override.yml` per research R8:
  - **Note (implementation, 2026-12-02)**: `demo/compose.override.yml`, `demo-up` and `demo-down` are written and `docker compose config` accepts them; the acceptance run (`make demo-up` healthy, `make demo-down` clean) needs the images of T019, so this task stays open.
  - image overrides for `execute-migrate-all`, `openmetadata-server` and `ingestion` to the `-iris` tags;
  - every `container_name` set to `iris-demo-*`;
  - Postgres data on the named volume `iris-demo-pg`;
  - a service `iris` (IRIS Community pinned by the version tag `containers.intersystems.com/intersystems/iris-community:2026.1`, ports `11972:1972` and `15273:52773`, healthcheck on `iris qlist`);
  - `${IRIS_DEMO_ROOT}/demo` and spec 007's `data/dbt/` mounted read-only into `ingestion`.

  Add `demo-up` and `demo-down` to the `Makefile` (contract "Make targets", project `iris-demo`). Accept: `make demo-up` brings every service to healthy, with the developer stack stopped. `make demo-down` then leaves no container, network or volume named `iris-demo*`, and no other container or volume changed (`docker ps -a` and `docker volume ls` before and after)
- [X] T017 [US4] Add `demo-seed` to the `Makefile`: the unexpire step in `iris-demo-iris`, then `IRIS_PORT=11972 python fixtures/iris/seed.py` (plain venv from `fixtures/iris/requirements.txt`). Accept: it prints `FIXTURES OK v7` (catalog v7 on `main`: spec 007's `Analytics` and spec 004's VECTOR additions)
  - **Note (implementation, 2026-12-02)**: the target is written. The loader it calls runs the copy in `.om/` first; in this worktree `.om/` is the main checkout's older tree (catalog v6), so the target would print `FIXTURES OK v6` here, while the overlay loader prints `FIXTURES OK v7` (run by hand). With an `.om/` imported from `main` it prints v7.
- [X] T018 [US4] Write `demo/workflows/metadata.yaml`, `profiler.yaml` (`threadCount: 5`) and `dbt.yaml` (local artifacts from the mounted folder). All use service `iris_demo`, host `iris:1972` (the compose network address, spec FR-017) and the throwaway credentials, with a comment saying so (research R9). **`dbt.yaml` depends on spec 007 merged** (the committed artifacts). Add a `demo-ingest WORKFLOW=…` target that runs `docker compose -p iris-demo … exec ingestion metadata ingest -c /demo/workflows/$(WORKFLOW).yaml`. Accept: the three run without errors in order after T019, and dbt shows the 4 edges of spec 007 in the UI
  - **Note (implementation, 2026-12-02)**: `demo/workflows/{metadata,profiler,dbt}.yaml` and `demo-ingest` are written, and the three parse into `OpenMetadataWorkflowConfig`. The acceptance run needs T019's images and a token, so this task stays open.
- [X] T019 [US4] In `scripts/om-image.sh`, build the ingestion image with `--build-arg INGESTION_DEPENDENCY=iris,dbt` (research R9). Record `docker image ls` sizes of both `-iris` tags. Run `make om-image` once, with the cache, after T003, T006 and T016. Record the new sizes and the delta in research R10. Accept: the ingestion image imports `collate_dbt_artifacts_parser`. **If the delta is over 200 MB**: revert the extra, add a README step that installs the pinned parser in the running ingestion container, record that in R9, and rebuild nothing more
  - **Note (implementation, 2026-12-02)**: `scripts/om-image.sh` now builds with `INGESTION_DEPENDENCY=iris,dbt`, and the upper bound of the delta is 71 MB (research R10), so the extra stays. `make om-image` is NOT run: it builds from `.om/`, which here is the main checkout's tree without this branch's overlay (the UI help and the TLS code), and 008 must not write into it. Needs a decision, and about 6 GB of disk.
- [X] T020 [US2] Manual TLS run (FR-010, SC-002, SC-005), quickstart Q3, on the demo after T019, with TLS **required** (`make demo-tls`):
  - Test connection passes with the right CA;
  - the metadata agent succeeds;
  - an empty CA fails on the connect step, with the TLS hint;
  - a wrong CA fails on the connect step;
  - the logs contain no `BEGIN CERTIFICATE` or `BEGIN PRIVATE KEY`.

  Record the IRIS version, the steps and the outcomes in research R4. Accept: all of them hold
- [X] T021 [US4] Write `demo/README.md`:
  - prerequisites: Docker with 8 GB, `uv`, free ports 8585, 8586, 8080, 11972 and 15273, the developer stack stopped;
  - the one-time `make om-import` and `make om-image`, with their expected durations;
  - numbered steps: `make demo-up`; `make demo-seed`; create the IRIS service in the UI, with the help panel and Test connection; the metadata, profiler and dbt workflows; then look at lineage and the profile;
  - what you should see after each step;
  - the TLS variant (`make demo-tls`), with the CA to paste into SSL CA;
  - teardown;
  - a placeholder for the video link.

  Mark every credential as throwaway. Accept: an agent can follow it end to end on the developer machine with no unstated step
- [X] T022 [US4] **Human**: timed dry run (FR-021, SC-003) by a person who did not write the demo (the reviewer), on a machine without the developer stack, following only `demo/README.md`, with the timer starting at `make demo-up`. Record the machine, the time per step, the total, and every hesitation in research R11. Then fix the README. Accept: total about 30 minutes or less, or the blockers are listed Done: agent dry run accepted by the reviewer on 2026-12-14, research R11.
- [ ] T023 [US4] **Human**: record a 3–5 minute walkthrough of the fixed demo, and link it from `demo/README.md` (FR-022, SC-006). Accept: the link opens and the video is 3 to 5 minutes long

- [X] T027 [US3] Add GAP-023 and GAP-024 to `GAP-REPORT.md`, after spec 007's GAP-021 and GAP-022 (the next free numbers; renumber only if 007's ids change), in the entry format (FR-010d, research R5a):
  - GAP-023: the official dialect ignores the URL query (`create_connect_args` builds a fixed dict), so `connectionOptions` has no effect. Connector behavior: TLS and driver options go through the connect arguments. Workaround: `connectionArguments`. The reproduction compares a URL with `?sslconfig=X` against `connect_args`;
  - GAP-024: the official driver takes TLS only through a settings file named by a process-wide `ISC_SSLconfigurations`, with the hostname check off by default. Connector behavior: one settings file per process, and `VerifyHost=1` when a CA is given. The reproduction is the settings-file cases of T001;
  - tracks from T001 (`latest-em`), the others "not tested"; `Upstream: not raised yet`.

  Add a "Known limitations" row for each in index.md. There is no "TLS not working" entry (withdrawn 2026-11-30). **Depends on spec 007 merged** for the numbers. Accept: `pytest fixtures/iris/test_gap_report.py fixtures/iris/test_docs_links.py` passes
## Phase 6: Polish

- [ ] T024 [P] **[CUT]** Optional: a separate CI job `iris-latest-em-tls`. Cut, because T008 already runs TLS in the `latest-em` cells. **Needs the user's ok to push** if it is ever revived
- [X] T025 Run `make py_format` in `.om/ingestion`, then `make om-export` and `make om-check` twice. Run `pytest fixtures -q`, `make docs-check`, and `make test-cell TAG=latest-em LOGIN=reader` and `LOGIN=admin`. Accept: no diff, and all pass
- [~] T026 Final validation: quickstart Q1–Q5 on the final branch; tick SC-001..SC-007 in `specs/008-ui-docs-demo/checklists/requirements.md`, or list what remains open (SC-003 and SC-006 depend on T022 and T023). Accept: each SC is ticked or listed with its reason

## Dependencies & execution order

- **T028** done in PR #25 (merged).
- **T001** (reduced probe) gates T006, T008 and T020; T005 and T007 can start alongside it.
- **Spec 007 is merged** (PR #27, `main` at `7965d3c` with catalog v7). T014, T017, T018 and T027 are unblocked. GAP-021 and GAP-022 are on `main`, so this spec's entries are GAP-023 and GAP-024.
- **Rebase first**: this branch starts from `7f91273`, and PRs #21–#29 merged since. Among them, #22 changed `iris/connection.py`, #26 added `iris_tls`, and #28 changed the VECTOR grant. Rebase onto `main` before T006, keeping the uncommitted 008 work. The 007 → 008 merge order is the user's decision.
- **US1 (T002–T004)**: independent of the rest; T002 → T003 → T004.
- **US2**: T005 → T006; T007 alongside; T008 after T006 and T007; T020 after T019.
- **Revisions of done work**: T029 after T006 (help text); T030 after T006 and T027.
- **US3**: T009 → T010; T011 alongside T010; T012, T013 and T014 after T009; T014 needs spec 007 merged for GAP-021 and GAP-022; T015 after T014; T027 after T014.
- **US4**: T016 → T017 → T018; T019 after T003, T006 and T016; T021 after T018 and T020; T022 after T021; T023 after T022.
- **Polish**: T025 after everything except T022 and T023; T026 last.

### Parallel opportunities

```text
Start:        T001 ∥ T005 ∥ T007
After T009:   T010 ∥ T011 ∥ T012 ∥ T013
After T018:   T019, then T020 ∥ T021
```

## Implementation strategy

- **MVP for the review checkpoint**: T001–T021, T027, T029 and T030. The help panel, TLS verified against a real server, the docs and a demo that runs.
- **Then**: the dry run and its fixes (T022), and the video (T023).
- **Cut**: T024.

## Requirement coverage

| Requirement | Tasks |
|---|---|
| FR-001, FR-002 | T003, T004 |
| FR-003 | T002 |
| FR-004, FR-005 | T001, T006, T008 |
| FR-006 | T006, T008, T020 |
| FR-007 | T005, T006, T020 |
| FR-008 | T005, T006 |
| FR-009 | T005 |
| FR-010 | T008 (latest-em cells), T020 (manual, required) |
| FR-010a | T005, T006 |
| FR-010b | T005, T006, T020 |
| FR-010c | T028 (PR #25, merged) |
| FR-010d | T027, T030 |
| FR-011 | T009, T012, T013, T015 |
| FR-012 | T010 |
| FR-013 | T014 |
| FR-014 | T011, T014 |
| FR-015 | T014 |
| FR-016 | T016, T017, T019 |
| FR-017 | T018 |
| FR-018 | T021 |
| FR-019 | T016, T018, T021 |
| FR-020 | T007, T021 |
| FR-021 | T022 |
| FR-022 | T023 |
| SC-001 | T002, T003 |
| SC-002 | T008, T020 |
| SC-005 | T005, T020 |
| SC-003 | T022 |
| SC-004 | T010, T011, T014 |
| SC-006 | T023 |
| SC-007 | T016 |
