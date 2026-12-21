# Research: dbt-iris 2.1.0 revalidation

Decisions for [spec.md](spec.md). Facts marked **public** come from the dbt-iris 2.1.0 wheel and PyPI metadata,
read on 2026-12-20. Everything about IRIS, OpenMetadata and the artifacts is **to be measured** by R1; no
result is assumed here. Where a task says "record", the result goes into the "Revalidation record" table at the
end of this file.

## R1 - The revalidation run (spike, read-only)

- **Decision**: before any repository change, build the sample project once per track with the new pins, in a
  scratch directory outside the repository, and fill the record.
- **Steps** (per track `latest-em`, `latest-cd`, `latest-preview`):
  1. `make iris-up TAG=<track> iris-seed` (catalog v7, as is);
  2. a scratch venv, Python 3.11, `uv pip install dbt-iris==2.1.0` and the `dbt-core` and `dbt-adapters`
     pair it resolves; record `uv pip list` for dbt, dbt-iris, dbt-adapters, dbt-common, `intersystems-irispython`
     and the absence of `sqlalchemy-*`;
  3. `dbt debug`, `dbt build`, `dbt docs generate` with the project and profile of `fixtures/dbt/` (copied, the
     repository files stay as they are until R2 decides);
  4. query `INFORMATION_SCHEMA.TABLES`, `.VIEWS` and `.COLUMNS` for `Analytics`;
  5. read the three artifacts: `database`, `schema`, `relation_type`, column types, manifest and catalog
     `dbt_schema_version`, `dbt_version`, `metadata.user_id`, and every field that is new compared with the
     committed 1.9.2 artifacts.
- **Open checks inside the run**:
  - an existing `BASE TABLE` named `stg_active_patient` (from catalog v7) is replaced by a view without a manual
    drop (the wheel's `handle_existing_table` path);
  - `GRANT SELECT ON SCHEMA Analytics` makes the view readable by `omd_reader` and `omd_reader_dict`;
  - the profile with `namespace: USER` still works (the alias), with the same keys as 1.9.2;
  - the "dbt v2 is available" banner and any new warnings (for example the `materialized_view` warning) do not
    appear for this project.
- **Rationale**: spec 007 started from a spike for the same reason; the facts in the spec are about the wheel,
  not about IRIS or OpenMetadata.

## R2 - Catalog v8: `stg_active_patient` as a view

- **Applies if** R1 shows `TABLE_TYPE = VIEW` for it.
- **Decision**: `CATALOG_VERSION = 8`. `VERSION_HISTORY[8]`: "Analytics.stg_active_patient created as a view
  (dbt-iris 2.x builds the view model as a view); Analytics.patient_balance unchanged". In the loader, the
  `DERIVED` statement becomes `CREATE VIEW Analytics.stg_active_patient AS <the model's SELECT>`. The cleanup
  list already drops by name; it must drop a view with `DROP VIEW`, so the cleanup records the type.
- **EXPECTED**: `objects` says `VIEW` for the relation (the column in `INFORMATION_SCHEMA.TABLES` for views),
  `columns` lists what IRIS reports for the view (R1 step 4), `rows` and `reader_tables` unchanged.
  The existing checks C1, C2, C5, C8 and C9 cover it; no new check id.
- **Test first**: `test_seed.py` offline expectations fail before the loader changes.
- **Reader view definitions**: spec 002's view path reads `VIEW_DEFINITION`. R1 records what each reader sees;
  a missing definition is an existing warning, not a new behavior.
- **Not applicable**: if R1 shows a table, v8 is not created; the gaps and docs tasks still run.

## R3 - GAP-021 and GAP-022

- **GAP-021** (view as table): the reproduction already is a query. On 2.1.0, the expected result is a `VIEW`
  row. Resolve only with it, per track. Wording: "Resolved in dbt-iris 2.0.0 or later (verified 2.1.0 on
  <tracks>)", with the 1.9.2 evidence kept below it as history.
- **GAP-022** (vendored driver): the 2.1.0 reproduction is: a fresh venv with `dbt-iris==2.1.0` lists
  `intersystems-irispython` with a version, `import iris` works, no vendored `intersystems_iris` package, and
  `dbt debug` passes. If yes on all tracks, resolved the same way.
- **Format**: the labels stay; `IRIS tracks` shows `not reproduced` per track run; the status goes into
  `Actual` and `User workaround`. No new label (the format test is unchanged). `Upstream` stays
  "not raised yet" (nothing to raise for a fixed gap, "not applicable" only if both developers agree).
- **`docs/upstream/gap_repros.py`**: it does not hold these two entries today; the 2.1.0 reproductions are run by
  hand through the quickstart, and added to that script only if it can host a dbt venv (it cannot: it has no dbt).

## R4 - Supported-version policy (decision 1)

- **Decision**: tested and documented: **dbt-iris 2.1.0**, with dbt-core 1.10+ and Python 3.10+. 1.9.x: "not
  tested; lineage reads only the three artifacts, so an older adapter that writes `database = <Namespace>` is
  expected to work, but the view and driver limitations of GAP-021 and GAP-022 apply to it".
- **Rationale**: the connector never imports dbt; compatibility lives in the artifact contract (ADR-0011), and
  the 1.9.2 evidence is kept in specs and the gap history. One tested version is what the fixtures can
  reproduce.
- **Alternatives**: a 1.9.2 matrix column (two venvs, two artifact sets, a second catalog) was rejected; dropping
  1.9.x mention entirely was rejected, since users still on it deserve the two known limitations.

## R5 - Environment and pins (decisions 4 and 5)

- **Decision**: `requirements.txt` pins `dbt-iris==2.1.0`, `dbt-core` and `dbt-adapters` at what R1 resolved
  (spec 007 used 1.12.7 and 1.24.6; dbt-iris 2.1.0 sets only minimums). It does not pin the driver: dbt-iris
  declares `intersystems-irispython>=5.4.0`, and the lock of the run is recorded.
- **Separate venv**: kept. The old reason (file collision with the vendored driver, GAP-022) is gone if R3 resolves
  it; the remaining reasons are that dbt-core's pins must not constrain OpenMetadata's lock (`.om/env` carries its
  own dbt-core through `collate-data-diff`), and ADR-0011's isolation rule.
- **`build-artifacts.sh`**: the guard string changes with the catalog version (`FIXTURES OK v7` today, v8 if R2);
  the venv Python stays 3.11 (3.10+ needed). A stale `fixtures/dbt/.venv` from 1.9.2 must be rebuilt: the script
  checks the installed dbt-iris version against `requirements.txt` and recreates the venv when they differ.

## R6 - Artifacts and OpenMetadata

- **Artifacts**: regenerate on `latest-em` only (spec 007 R4); the other tracks are build-and-read checks (R1).
  Any field or schema version that is new goes into spec 007's contract file as a note and is parsed by
  `collate-dbt-artifacts-parser` (part A check). If the parser rejects a new manifest schema version, that is a
  finding for the plan (a pin of the parser, a test-deps change), not something this spec patches around.
- **Part A**: new check 7, the artifact's relation type per model equals IRIS `TABLE_TYPE` (BASE TABLE or VIEW).
  Checks 1 to 6 keep their meaning; check 2 compares the catalog's column types with IRIS's for the view.
- **Part B**: `stg_active_patient` `tableType = View`, `patient_balance` Regular. Elasticsearch up, `OM_HOST_PORT` a
  full URL (spec 007 R7 notes). The US4 warning test is unchanged.
- **Dbt-side lineage edges**: unchanged (4); the view is a node with `depends_on` like a table.

## R7 - Docs and ADR

- ADR-0011: an `## Amendment` (the record is not renamed): the version tested is now 2.1.0, GAP-021 and GAP-022
  status, with the same decision (native ingestion, no dbt code in the connector). The line "may pull the
  community dialect" is kept as history.
- Connector docs: the dbt section (profile, separate environment, what to install) and the limitations table rows
  for GAP-021 and GAP-022 change from limitation to history, or are removed, depending on R3.
- Spec 007: add one line at the top of `quickstart.md`, `research.md` R6 and `data-model.md` pointing to this spec
  for the current pins and gap status. No history is rewritten.

## Revalidation record (filled by T002, run on 2026-12-20)

Run in a scratch directory outside the repository: a venv with `dbt-iris==2.1.0` only (Python 3.11, no other pin), a copy of
`fixtures/dbt/`, and the repository's fixture instance at catalog v7 (`make iris-up`-style start, loader `FIXTURES OK v7`).

| Track | IRIS build | dbt-core | dbt-adapters | dbt-common | dbt-iris | driver | `stg_active_patient` type | GAP-021 | GAP-022 | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| latest-em | 2026.1 (Build 234U), image `a4e22b1c61df` | 1.12.8 | 1.25.0 | 1.39.0 | 2.1.0 | `intersystems-irispython` 5.4.3 | `VIEW` (`INFORMATION_SCHEMA.TABLES`, with a `VIEWS` row) | not reproduced | not reproduced | `dbt debug` OK; `dbt build` PASS=5 in 0.73 s; `docs generate` OK |
| 2026.1 (second local image, same build number 234U, other digest `41b341d04aa4`) | 2026.1 (Build 234U) | 1.12.8 | 1.25.0 | 1.39.0 | 2.1.0 | 5.4.3 | `VIEW` | not reproduced | not reproduced (same venv) | `dbt build` PASS=5 |
| latest-cd | not tested: the image is not local and nothing is pulled | | | | | | | not tested | not tested | not tested |
| latest-preview | not tested: the image is not local and nothing is pulled | | | | | | | not tested | not tested | not tested |

### What the run showed (latest-em; the 2026.1 image repeated it)

- **Versions** (`uv pip list`): `dbt-core 1.12.8`, `dbt-adapters 1.25.0`, `dbt-common 1.39.0`, `dbt-iris 2.1.0`,
  `intersystems-irispython 5.4.3`; no `sqlalchemy-*` and no `sqlalchemy-iris`. dbt reports `iris: 2.1.0 - Up to date!`, no
  "dbt v2" banner and no `materialized_view` warning for this project. The resolved pair differs from spec 007's
  (1.12.7, 1.24.6): the pins of decision 5 become 1.12.8 and 1.25.0.
- **GAP-022 reproduction on 2.1.0**: `import intersystems_iris` fails (`No module named`), so nothing is vendored; `import iris`
  works and `iris.connect` exists (the official wheel's own `iris` package); `dbt debug` reports `Connection test: OK`
  with `namespace: USER` (the alias still works) and `database: USER`.
- **Relation types** (`INFORMATION_SCHEMA.TABLES` and `.VIEWS`, schema `Analytics`): before the build (loader state, v7)
  `patient_balance` and `stg_active_patient` are both `BASE TABLE` and `VIEWS` is empty. After `dbt build` over that
  state, with no manual drop: `patient_balance` `BASE TABLE`, `stg_active_patient` `VIEW`, and `VIEWS` has one row for it.
  dbt logs "created sql view model Analytics.stg_active_patient". So an existing v7 table is replaced by the view (the
  wheel's `handle_existing_table` path), and GAP-021's problem is gone.
- **Columns** (`INFORMATION_SCHEMA.COLUMNS`): the view reports `PatientId integer` and `FullName varchar(120)`, the same
  names, types and lengths as the table did; `patient_balance` is unchanged (`PatientId integer`, `FullName varchar(120)`,
  `Balance double`). So `EXPECTED["columns"]` needs no change for the view.
- **Reader visibility**: `omd_reader` and `omd_reader_dict` both list both relations with the right `TABLE_TYPE`, run
  `SELECT COUNT(*)` on the view (28 rows), and read its definition from `INFORMATION_SCHEMA.VIEWS.VIEW_DEFINITION`. The
  existing grant covers the view; the loader needs no new grant.
- **Artifacts against the committed 1.9.2 ones**: the schema versions are the same (`manifest` v12, `catalog` v1,
  `run-results` v6); the top-level keys, the `metadata` keys, the model node keys and the model `config` keys are the same
  sets; `dbt_version` goes from 1.12.7 to 1.12.8; `metadata.user_id` stays null. Every model and source has
  `database = USER` and the exact-case schema (`Analytics`, `Clinic`, `Billing`). The only content difference of the
  catalog is `stg_active_patient`: `metadata.type` `view` (was `table`); the manifest's model `config.materialized` was
  `view` before and still is, and its `relation_name` is `"Analytics"."stg_active_patient"`. The columns of the catalog
  entry are unchanged.
- **Not run in the spike**: the artifact parser (`collate-dbt-artifacts-parser`) and OpenMetadata part A and B need the
  overlay environment; the schema versions did not change, so the parser is expected to accept the files, and T010 and T012
  confirm it.

### Branch decision (T003)

**Branch A applies** on the tracks run: `stg_active_patient` is a view, so catalog v8 (R2) makes the loader create it as a
view; the readers need no new grant; `EXPECTED["columns"]` is unchanged for the view; the artifact diff against 1.9.2 is the
catalog type and the dbt version. GAP-021 and GAP-022 do not reproduce on 2.1.0 on `latest-em` and on the second 2026.1
image; `latest-cd` and `latest-preview` stay "not tested" (no image), so both entries are marked resolved for the tracks run
only and stay open for the other two (decision 3). The spike did not contradict the plan.
