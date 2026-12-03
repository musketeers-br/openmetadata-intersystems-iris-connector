# Feature Specification: UI help, docs, TLS and demo

**Feature Branch**: `008-ui-docs-demo`

**Created**: 2026-11-28

**Status**: Draft

**Input**: User description: "Give IRIS users a complete first-run experience in OpenMetadata. The IRIS connection form shows an in-app help panel describing every field (host and port, Namespace, username, password, connection options and arguments, filter patterns, TLS), in the same style as other OpenMetadata database connectors. The connector can connect to IRIS over TLS, configured the same way as other OpenMetadata database connectors. The connector documentation follows OpenMetadata's connector page layout: requirements and minimal grants (with the optional class-dictionary grant for VECTOR detail), metadata ingestion steps, scheduling, and related features (profiler, data quality, dbt, lineage). It explains how a Namespace and SQL schemas map to Database and Database Schemas, lists supported features, includes the IRIS type mapping table generated from the connector, the supported profiler metrics and tests, and the known limitations with links to the gap report, plus the licence terms of the optional IRIS driver extra. A demo takes someone new to the project from public images and the sample dataset to an ingested, profiled IRIS service with dbt lineage, using only written steps and one compose command, plus a short recorded walkthrough. Acceptance: every connection field has help text in the UI; a TLS connection to IRIS is documented and verified at least once (automated if time allows) — revised 2026-11-28, see Clarifications; a person new to the project completes the demo from the written steps in about 30 minutes; the type table in the docs is generated from the connector's mapping; every limitation in the docs links to a gap report entry. Out of scope: translations beyond en-US; a hosted demo."

**Covers**: FR-3, FR-20, FR-21 · **Architecture**: conventions (docs layout, English) · **ADRs**: [0003](../../docs/adr/0003-driver-optional-extra.md) (driver extra and its licence), [0004](../../docs/adr/0004-namespace-is-database.md) (Namespace is the Database), [0006](../../docs/adr/0006-single-type-map.md) (one type map), [0007](../../docs/adr/0007-vector-optional-enrichment.md) (VECTOR detail), [0008](../../docs/adr/0008-access-gaps-as-warnings.md) (access gaps), [0013](../../docs/adr/0013-gap-report.md) (gap report) · **Spike**: none (no spike feeds this spec) · **Builds on**: spec 000 (connection form and schema, with an unused TLS field), specs 002–007 (the behavior and the notes the docs describe), spec 001 (fixtures and loader)

**Cut order**: a separate TLS job in CI is cut. TLS itself is tested (TLS reopened, below). The help panel, the docs and the
demo are never cut: the demo is what reviewers see at the review checkpoint.

## Clarifications

### Session 2026-11-28

Pre-answered when the work was planned, confirmed here:

- Q: Where do the docs go? → A: A connector page in OpenMetadata's docs format, in this repository under
  `docs/connector/` first. Copying it into OpenMetadata's docs repository is spec 009's job.
- Q: Which file is the help panel? → A: OpenMetadata's per-connector en-US help markdown for the IRIS
  service, the same mechanism other database connectors use (exact path confirmed in the plan for 2.1.1).
- Q: What do the TLS settings look like? → A: The same fields as other OpenMetadata database connectors
  (the `sslConfig` block the IRIS connection schema already carries from spec 000), mapped to what the
  official driver needs to open a TLS connection.
- Q: How is TLS enabled on IRIS Community for the demo and the check? → A: Through `Security.Servers` (the
  superserver entry's `SSLConfig` and `SSLSupportLevel`) and a `Security.SSLConfigs` entry, with a self-signed
  CA, by scripts in the demo's TLS folder (TLS reopened, below).
- Q: What does the demo start from? → A: The IRIS Community image, OpenMetadata's public dependency images,
  and the OpenMetadata server and ingestion images built from this repository's overlay. A stock server
  rejects the `Iris` service type, so "public images" means public base images plus one documented local
  build. The demo's workflow files use the IRIS address on the compose network (`iris:1972`), because
  they and the UI's Test connection run in the ingestion container. `127.0.0.1` is used only for YAML run
  on the host (the docs' YAML page) and for the seed; never `localhost`.
- Q: Video? → A: A 3–5 minute screen recording of the demo, linked from the demo's README. It also serves as
  the UI recording that OpenMetadata's review asks for.
- Q: Where do contract changes go? → A: Into this repository only (spec artifacts, ADRs, `GAP-REPORT.md`).
  The planning repository is frozen (user decision, 2026-11-28).

`/speckit-clarify` pass (2026-11-28), no question left for the user:

- Q: Which gap entries count as "visible to users" (FR-014)? → A: Every entry, unless the link check's
  allow-list names it with a reason (for example, an entry fully hidden by the connector, such as a dialect
  defect the connector presets around). Leaving an entry out takes an explicit, reviewed reason instead of a
  judgment call.
- Q: Does "about 30 minutes" include building the images? → A: No. The clock starts at the compose command;
  the one-time image build is a stated prerequisite with its own expected time.
- Q: Who records the walkthrough? → A: The spec owner records it after the dry run's fixes. The link in the
  README is the deliverable.
- Q: Does the TLS check have to run on every track? → A: Superseded by the TLS decision below.

### TLS decision (user, 2026-11-28), withdrawn 2026-11-30

- 2026-11-28: the first implementation task could not turn superserver TLS on (it set
  `Security.System.SSLSuperServer`, which is not the setting that does it). The user chose "document only".
- 2026-11-30: withdrawn. A collaborator's test notes show TLS working end to end on 2026.1 once the superserver
  entry in `Security.Servers` gets `SSLConfig` and `SSLSupportLevel` (1 optional, 2 required). The change
  takes effect on the next connection. The "TLS not working" gap entry is withdrawn.

### TLS reopened (user, 2026-11-30)

Facts from the collaborator's notes. Their code-level parts are checked against this repository (research
R3); the runtime parts are re-checked by the first implementation task:

- Today the connector ignores `sslConfig`. With TLS required on the server, the connection fails after about
  5 s with "Communication timed out". With TLS optional, it connects **in plaintext without warning**, even
  with a CA filled in. This is a defect fixed by this spec, not a gap.
- The driver's `sslconfig` is the name of a section in a settings file that `ISC_SSLconfigurations` points
  to. The variable is process-wide and the file is read on every connect.
- The dialect ignores the URL query, so `sslconfig` reaches the driver only through the connect arguments,
  and the connection's `connectionOptions` field has no effect for IRIS.
- Peer verification checks only the certificate chain; the hostname check is a separate driver setting.

The eight TLS decisions, **decided by the user on 2026-11-30**:

1. Q: Where is TLS wired? → A: In the connector's own client builder, as OpenMetadata's Db2 and Hive
   connectors do. Every OpenMetadata path (test connection, ingestion, profiler, sampler) ends there, so no
   shared OpenMetadata file is patched.
2. Q: Check the hostname? → A: Yes, whenever a CA is given (the equivalent of verify-full).
3. Q: Add an SSL mode field (disable, require, verify-ca, verify-full)? → A: No, not in v1. It would change
   the connection schema and the form from spec 000. Encryption without a CA stays possible through
   `connectionArguments`, documented.
4. Q: A user who already set `ISC_SSLconfigurations`? → A: Without TLS settings, the connector leaves it
   alone, so a hand-made setup keeps working. With TLS settings, the connector's file starts with a copy of
   the user's file, so their sections still resolve.
5. Q: Hint on the timeout? → A: Yes. When the connect step fails with "Communication timed out" and no TLS
   settings are given, Test connection adds "the server may require TLS; fill in the SSL settings".
6. Q: `connectionOptions`? → A: Documented as having no effect for IRIS (use `connectionArguments`), and
   recorded as a gap entry. Hiding the field would change spec 000's schema, so it stays.
7. Q: Warn about plaintext now? → A: Yes. The README says, today and until this spec lands, that the TLS
   settings are ignored and a server with optional TLS gets plaintext credentials. It is a small task done
   first.
8. Q: Tests? → A: Unit tests of the settings file, the connect arguments and the variable handling, plus
   integration tests on the `latest-em` cell. Those enable TLS as optional on the cell's IRIS, with
   certificates generated at test time, and cover the right CA, a wrong CA, a wrong host and a client
   certificate. Optional TLS keeps every other test on plaintext. A separate CI job stays cut.

Follow-ups, 2026-11-30: the README warning (decision 7) is in PR #25, not yet merged. The fixture owner
approved the `latest-em` cell TLS toggle (decision 8) with conditions: optional TLS only, a teardown that restores
the saved values, the README test rule updated (task T008).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The connection form explains every field (Priority: P1)

An administrator adds an IRIS service in OpenMetadata. Next to the form, a help panel explains each field:
what to type, the default, and what it changes (host and port, Namespace, username, password, scheme, TLS,
connection options and arguments, filter patterns). It looks like the help of other database connectors,
and selecting a field shows its section.

**Why this priority**: the form is where every user starts, and OpenMetadata's review expects help for each
connector.

**Independent Test**: on a server built from the overlay, open the IRIS service form and check that each
field has a help section; separately, a check compares the connection schema's user fields with the help
sections.

**Acceptance Scenarios**:

1. **Given** a server built from the overlay, **When** an administrator opens the IRIS connection form,
   **Then** the help panel shows a section for every user-editable field, in en-US.
2. **Given** the form, **When** the administrator focuses the Namespace field, **Then** the panel shows the
   Namespace section, which says one service connects to one Namespace and that it becomes the Database.
3. **Given** a new user field is added to the IRIS connection schema without help, **When** the help check
   runs, **Then** it fails and names the field.

---

### User Story 2 - Connecting over TLS (Priority: P1)

An administrator whose IRIS superserver only accepts TLS fills in the TLS settings (CA certificate, and a
client certificate and key if the server requires them), the same way as for other OpenMetadata database
connectors. Test connection and ingestion then work over TLS.

**Why this priority**: production IRIS installations commonly require TLS; without it the connector cannot
be used there.

**Independent Test**: on IRIS Community `latest-em` with superserver TLS and a self-signed CA, run Test
connection and a metadata ingestion with the CA, then with a wrong CA and with a certificate for another
host. The client side is also unit-tested.

**Acceptance Scenarios**:

1. **Given** IRIS with superserver TLS, **When** the connection has the matching CA certificate, **Then**
   Test connection passes every step and a metadata ingestion of the sample dataset succeeds.
2. **Given** the same IRIS, **When** the CA does not match, or the server certificate names another host,
   **Then** Test connection fails on its connect step with a reason that names the TLS problem, and no
   certificate or key content appears in the logs.
3. **Given** a server that requires a client certificate, **When** the connection has a client certificate
   and key, **Then** it connects; without them, it fails on the connect step.
4. **Given** a server that requires TLS, **When** the connection has no TLS settings, **Then** Test connection
   fails on the connect step and suggests filling in the SSL settings.
5. **Given** IRIS without TLS, **When** the connection has no TLS settings, **Then** it behaves as before
   this spec.

---

### User Story 3 - A connector page that answers the usual questions (Priority: P1)

A data engineer evaluating the connector reads one page: what it needs, which grants each feature needs,
how to ingest from the UI or a YAML file, how to schedule it, what is supported (metadata, profiler, data
quality, dbt, lineage), how IRIS types appear, and what does not work and why.

**Why this priority**: FR-20; the page is what users and upstream reviewers read first.

**Independent Test**: read the page against OpenMetadata's connector page layout; run the type-table and
limitation-link checks.

**Acceptance Scenarios**:

1. **Given** the page, **When** it is compared with OpenMetadata's connector page layout, **Then** it has the
   same sections in the same order (requirements, metadata ingestion, scheduling, related features).
2. **Given** the connector's type mapping changes, **When** the docs check runs without regenerating the
   table, **Then** it fails; after the documented regenerate command, it passes.
3. **Given** the page's limitations, **When** the link check runs, **Then** every limitation links to an
   existing gap report entry, and every gap entry with a user-visible effect is linked from the page.
4. **Given** the page, **When** a reader looks up grants, **Then** it gives copy-paste SQL for the minimal
   grants per feature (metadata, profiler, data quality, dbt) and the optional class-dictionary grant for
   VECTOR detail.

---

### User Story 4 - A demo a newcomer can run alone (Priority: P1)

Someone new to the project follows the demo's README: one build step for the images, one compose command,
then numbered steps. They end with an IRIS service in OpenMetadata that is ingested, profiled and shows dbt
lineage. Each step says what they should see.

**Why this priority**: FR-21; it is what reviewers run at the checkpoint and what new users try first.

**Independent Test**: a person who did not write the demo follows only the README on a clean machine, with a
timer, and reports where they got stuck.

**Acceptance Scenarios**:

1. **Given** a machine with Docker and the documented memory, **When** the person runs the README's steps,
   **Then** they reach an ingested, profiled IRIS service with dbt lineage, with the sample dataset.
2. **Given** the images are built, **When** the timer runs from the compose command to the last step,
   **Then** the run takes about 30 minutes or less.
3. **Given** the demo is finished, **When** the README's teardown command runs, **Then** the demo's
   containers and volumes are removed and nothing else on the machine is.
4. **Given** the README, **When** a reader opens it, **Then** it links a 3–5 minute recorded walkthrough.

### Edge Cases

- TLS settings with a client certificate but no key, or the reverse: rejected with a clear message before
  connecting.
- TLS settings present but the server has no TLS: Test connection fails on the connect step with the
  driver's reason.
- A gap entry is added later: the link check fails until the page mentions it, if it has a user-visible
  effect.
- A demo machine with less memory than documented: the README says the minimum and what fails without it.
- A demo port is already in use: the README lists the ports and how to change them.
- The help panel and the docs say the same thing about each field; the docs reuse the help text instead of
  rewriting it.

## Requirements *(mandatory)*

### Functional Requirements

**Help panel (FR-3)**

- **FR-001**: The IRIS connection form MUST show an en-US help panel with one section per user-editable
  field of the IRIS connection schema: host and port, Namespace, username, password, scheme, TLS settings,
  connection options, connection arguments, and the schema, table and database filter patterns. It MUST use
  the same mechanism, section layout and field anchors as OpenMetadata's other database connectors, so
  focusing a field shows its section.
- **FR-002**: Each section MUST say what the field is, its default, and its IRIS-specific meaning where there
  is one. In particular:
  - the Namespace section says one service connects to one Namespace, which becomes the Database;
  - the username section says a login with `SELECT` is enough;
  - the filter section names the system schemas excluded by default.
- **FR-003**: A check MUST compare the user-editable fields of the IRIS connection schema with the help
  sections and fail, naming the field, when one has no section or a section has no field.

**TLS (FR-3)**

- **FR-004**: When the connection carries TLS settings (a CA certificate, plus an optional client
  certificate and key), the connector MUST connect to the IRIS superserver over TLS, using the same TLS
  fields as other OpenMetadata database connectors. Without TLS settings, it MUST connect as before.
- **FR-005**: TLS MUST go through the official driver's own TLS support (Principle II), with no proxy or
  tunnel added by the connector.
- **FR-006**: When a CA is given, the server certificate MUST be verified against it and its hostname MUST
  be checked. A verification failure MUST fail Test connection on its connect step, with a reason that names
  TLS.
- **FR-007**: Certificate and key contents MUST NOT be logged. Any file the connector writes to hand them
  to the driver MUST be readable by the current user only. It MUST be removed by OpenMetadata's TLS
  clean-up where that runs, and at the latest when the process exits.
- **FR-008**: A client certificate without a key, or a key without a certificate, MUST be rejected before
  connecting, with a message that names the missing part.
- **FR-009**: Unit tests MUST cover the mapping from TLS settings to the settings file and the driver's
  connect arguments (no TLS, CA only, CA with client certificate and key, the incomplete pairs), the handling
  of an existing `ISC_SSLconfigurations`, and the file permissions.
- **FR-010**: A TLS connection to IRIS Community MUST be verified against a real server at least once, with
  the client side unit-tested (FR-009). The check covers Test connection, a metadata ingestion of the sample
  dataset, a wrong CA, a wrong host and a client certificate. It is automated as integration tests on the
  `latest-em` cell (TLS optional on the server, certificates generated at test time), and run once by hand on
  the demo with TLS required. A separate TLS job in CI is cut.
- **FR-010a**: Without TLS settings, the connector MUST NOT change `ISC_SSLconfigurations`. With TLS settings,
  and a value already set by the user, the connector's settings file MUST start with a copy of the user's
  file.
- **FR-010b**: When the connect step fails with "Communication timed out" and the connection has no TLS
  settings, Test connection MUST add a hint that the server may require TLS.
- **FR-010c**: Until this spec lands, the README MUST warn that the TLS settings are ignored and that a server
  with optional TLS receives the credentials in plaintext. The warning is replaced by the docs' TLS section
  when TLS is wired.
- **FR-010d**: `GAP-REPORT.md` MUST gain, at the next free numbers after spec 007's GAP-022, entries for:
  - the official dialect ignoring the URL query, so `connectionOptions` has no effect for IRIS;
  - the official driver taking TLS only through a process-wide settings file, with the hostname check off by
    default.

  The docs page MUST link both as known limitations, and say to use `connectionArguments` for driver options.

**Connector documentation (FR-20)**

- **FR-011**: The connector page MUST follow OpenMetadata's connector page layout, in English, under
  `docs/connector/` in this repository. It MUST contain:
  - requirements: OpenMetadata and IRIS versions, the optional `iris` driver extra and its licence terms;
  - minimal grants per feature, as copy-paste SQL: metadata, profiler, data quality, dbt, and the optional
    class-dictionary grant for VECTOR detail;
  - metadata ingestion steps, from the UI and from a YAML file;
  - scheduling;
  - related features: profiler, data quality, dbt, lineage;
  - how a Namespace and its SQL schemas map to Database and Database Schemas;
  - supported features, the type mapping table, the supported profiler metrics and tests, and the known
    limitations.
- **FR-012**: The type mapping table MUST be generated from the connector's one type mapping by one
  documented command. A check MUST fail when the page's table differs from the mapping.
- **FR-013**: The profiler section MUST state:
  - only row-count sampling is supported (percentage and random sampling are not);
  - there are no histograms;
  - stream columns are not profiled;
  - the regex tests, and the in-set and regex tests on stream columns, are reported as aborted with a
    warning instead of a verdict;
  - the profiler thread count to set for IRIS Community.

  Each of these links to its gap entry.
- **FR-014**: Every limitation on the page MUST link to an existing `GAP-REPORT.md` entry. Every gap entry
  whose connector behavior is visible to users MUST be linked from the page. That includes the dbt-iris
  entries (GAP-021, GAP-022) and the profiler and data-quality entries of spec 006. A check MUST enforce both
  directions.
- **FR-015**: The page MUST describe dbt ingestion for IRIS from spec 007's notes: the profile's
  `namespace`, a separate environment for dbt, view models built as tables, the readers' `SELECT` on the
  models' schema, and keeping the build's run results.

**Demo (FR-21)**

- **FR-016**: A `demo/` folder MUST start, with one compose command, IRIS Community, OpenMetadata and its
  dependencies, using the server and ingestion images built from this repository's overlay (one documented
  build command), and load the sample dataset with the shared fixture loader.
- **FR-017**: The demo MUST include ready-made workflow files for metadata ingestion, profiling and dbt
  ingestion against the sample dataset. They use the IRIS address on the compose network (`iris:1972`)
  and the demo's throwaway credentials. `127.0.0.1` is only for YAML run on the host (the docs' YAML page)
  and for the seed.
- **FR-018**: The demo's README MUST give numbered steps from prerequisites (Docker, memory, free ports) to
  an ingested, profiled IRIS service with dbt lineage. Each step says what the user should see.
- **FR-019**: The demo MUST use only throwaway credentials, marked as such, and MUST have one teardown
  command that removes only its own containers and volumes.
- **FR-020**: The demo MUST include TLS scripts that enable superserver TLS on its IRIS container with a
  self-signed CA (through `Security.Servers`), and the README MUST show how to use them with the connection's
  TLS settings (FR-004).
- **FR-021**: One timed dry run MUST be done by a person who did not write the demo, following only the
  README. The time, the machine and every point where they got stuck are recorded, and the README is fixed.
- **FR-022**: A 3–5 minute recorded walkthrough of the demo MUST be linked from the README.

### Key Entities

- **Help section**: the help text for one connection field, keyed by the field's name in the connection
  schema.
- **TLS settings**: CA certificate, optional client certificate and key, given in the connection form or
  YAML.
- **Connector page**: the documentation page, with generated parts (type table) and links to gap entries.
- **Gap link**: a reference from a page limitation to a `GAP-REPORT.md` entry.
- **Demo**: compose file, workflow files, TLS scripts, README and the recorded walkthrough.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of the user-editable connection fields have a help section; the help check passes.
- **SC-002**: Over TLS, Test connection passes every step and the sample dataset ingests with no error, at
  least once on IRIS Community. A wrong CA and a wrong host each fail on the connect step every time. The TLS
  unit tests pass.
- **SC-003**: A person new to the demo reaches the last README step in about 30 minutes or less, timed from
  the compose command, with the images already built.
- **SC-004**: The type table check and the gap-link check pass; 0 limitations without a gap link, and 0
  user-visible gap entries left out.
- **SC-005**: 0 certificate or key contents in any log of the TLS runs and tests.
- **SC-006**: The README links a walkthrough of 3 to 5 minutes.
- **SC-007**: After teardown, 0 demo containers and 0 demo volumes remain, and no other container or volume
  changed.

## Assumptions

- Base: OpenMetadata 2.1.1, IRIS Community `latest-em` for the demo and the TLS checks. `Security.Servers` was
  checked on 2026.1 only; other tracks are not tested for TLS in this spec.
- The server and ingestion images are built from the overlay before the demo (`make om-image`). That build is
  a one-time prerequisite and is not counted in the 30 minutes; the README states how long it takes. No
  images are published to a registry (no hosted demo).
- The demo's dbt step uses spec 007's committed artifacts and fixture catalog v7 (both on `main`), so this spec's dbt step
  and its links to GAP-021 and GAP-022 need spec 007 merged first.
- The dry-run tester is the reviewer (Henrique Dias) unless someone newer to the project is available. They
  follow only the README.
- OpenMetadata's docs repository is the final home of the page; the copy is spec 009's.
- en-US only.

## Out of Scope

- Translations beyond en-US.
- A hosted demo, or images published to a registry.
- New connector features beyond TLS; the docs describe specs 002–007 as built.
- Copying the page to OpenMetadata's docs repository (spec 009).
- New spikes.
