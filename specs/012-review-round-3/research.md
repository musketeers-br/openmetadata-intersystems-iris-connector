# Research: Review round 3

Facts were read on 2026-12-19 from the overlay on `main` (`5dd0d2c`) and the base OpenMetadata tree in `.om/`. Line numbers are
indicative. Nothing here cites private correspondence.

## R1. Gitar: a lazy listing escapes the access-gap handler

- **Symptom**: a database error raised while a listing is iterated is not caught; no `IRIS-ACCESS` warning, the schema fails.
- **Root cause** (`iris/metadata.py`, `query_table_names_and_types` and `query_view_names_and_types`, about lines 266–275):
  `return super()...` inside `with self.report_access_gap(...)`. The `with` block covers only the call, not later iteration.
  Verified: the claim is correct for any parent that returns a generator.
- **Fix**: `return list(super()...)` in both methods; the trailing `return []` stays for the handled case.
- **Other `report_access_gap` sites** (all in `iris/metadata.py`; to be re-listed by the grep of task T008):
  | Site | Returns inside the block | Lazy? |
  |---|---|---|
  | `get_table_description` | `inspector.get_table_comment(...).get("text")` | no, a string |
  | `get_schema_definition` | a string from the view definition | no |
  | `_get_columns_with_constraints` (three blocks) | assigns lists (`list(...)`, comprehension, `.get`) | no |
  | `_get_columns_internal` | assigns `inspector.get_columns(...)` | no (a list from the inspector) |
  | `map_column_types` | builds a dict from `rows` inside the block | no, consumed inside |
  | `check_readable` | `exec_driver_sql(...).close()` | no |
  | the two listings | `super()...` | **yes** (this fix) |
  Only the two listings return something lazy. T008 repeats the grep and records any new site.
- **Tests** (2, in `test_iris_access.py`, reusing its fakes): a parent patched to return a generator that raises a
  `SQLAlchemyError` on the first `next`; assert an empty result, one `IRIS-ACCESS` warning with the schema FQN, no exception,
  for tables and for views. Both fail before the fix. (A third, working-listing check is covered by existing tests.)

## R2. Greptile P1: the default lineage run fails

- **Symptom**: with default settings the lineage step raises `AttributeError` after the view lineage.
- **Verified path** (base `lineage_source.py`, `_iter`): `processQueryLineage` defaults to `true` in the pipeline schema. After
  the view and procedure lineage, `_iter` checks `hasattr(self.service_connection, "supportsLineageExtraction")`. The IRIS
  connection schema declares that property (`irisConnection.json`, `supportsLineageExtraction`), so the check passes and
  `yield_query_lineage()` runs. It reads `query_lineage_producer()` → `get_table_query()`: with no `queryLogFilePath` it calls
  `yield_table_query()`, which calls `get_sql_statement()`, and that uses `self.sql_stmt`, which `IrisLineageSource` never
  defines. The `AttributeError` is deliberately not caught (the base comment says a code bug must propagate).
  `IrisLineageSource` today only overrides `create` (`iris/lineage.py`).
- **Existing evidence**: `tests/integration/iris/test_metadata_core.py` (about line 238) sets `processQueryLineage: False` with the
  comment that the defaults would make the run report an error: the connector's own tests already work around the failure, and
  the docs page lists only "view lineage". There is no gap entry for query-log lineage yet (the earlier plan said it was a later spec).
- **What other connectors do**: of the connection schemas, 32 do not declare `supportsLineageExtraction`; those sources hit the
  base's `else` branch, which only logs "Lineage extraction is not supported" (a log line, not a status entry). Connectors that
  do declare it supply `sql_stmt`.
- **Options**:
  1. **Override `yield_table_query` in `IrisLineageSource` (chosen)**: one `IRIS-LINEAGE-UNSUPPORTED` status warning
     ("query-log lineage is not available on IRIS; view lineage was produced"), yield nothing. `queryLogFilePath` still works
     because `get_table_query` only calls `yield_table_query` when no file path is set. Visible in the run's status (Principle V),
     no schema change, no UI change, one method.
  2. Remove `supportsLineageExtraction` from `irisConnection.json`: the base then only logs a line, and it would also turn off
     the log-file path (the same guard), change the generated model and the form, and add a UI build. Rejected.
  3. Set `processQueryLineage` false by default for IRIS: the pipeline schema is shared; rejected.
- **Warning policy**: a new code `IRIS-LINEAGE-UNSUPPORTED` in the family of the existing record (a gap is a warning, never
  a failure); one per run. The message names the setting to turn off (`processQueryLineage`) so the user can silence it. The
  warning is recorded only when `processQueryLineage` is on (the method is reached only then).
- **Gap entry**: a new `GAP-026` after GAP-025 in `GAP-REPORT.md` (the implementer takes the next free id): "IRIS has no
  statement history the connector can read", with the connector behavior above; the docs page row "Query-log lineage" points to it.
- **Tests** (3, in `test_iris.py`, class `Test002Lineage`): (1) default configuration, no log file: iterate the source with a
  fake service connection and graph; assert no exception, one `IRIS-LINEAGE-UNSUPPORTED` warning, the view-lineage stage still
  ran (fails before: `AttributeError`); (2) `processQueryLineage` false: no warning; (3) `queryLogFilePath` set to a one-row
  csv: the row is read through the base method and no warning is recorded.

## R3. Greptile P2: TLS temporary files

- **Claim checked** (`iris/connection.py`): `prepare_tls` builds an `SSLManager` (three temp files) and `_get_client` registers
  `ssl_manager.cleanup_temp_files` with `_on_close`, which runs only on `IrisConnection.close()`. The base's
  `get_connection(...)` (`source/connections.py`) returns `create_connection(...).client` and discards the owner without
  closing it; `get_ssl_connection` (used by `SQASampler`) ends there. `SSLManager` and `secure_tempfile` register no `atexit` hook
  and no finalizer (grep: none). So the three files stay on disk for every client obtained that way: **the claim is true for the
  CA, certificate and key files**, and they outlive the process.
- **Where the claim is partly wrong**: the *settings file* (`ISC_SSLconfigurations`) is already removed at exit by
  `drop_tls_settings_file`, registered with `atexit` in `_append_tls_section`; only the three PEM files leak. And "disposing the
  engine leaves the files" is not a defect to fix: a disposed SQLAlchemy engine can open new connections, and each new
  connection reads those files through the settings file, so removing them on `dispose()` would break a legitimate reuse.
  (`SQASampler` calls `pool.dispose()` and may keep the engine.)
- **Options**: (1) `weakref.finalize(engine, ssl_manager.cleanup_temp_files)` (chosen: runs when the engine is garbage
  collected and at interpreter exit, `atexit=True`; ties cleanup to the engine's lifetime as the reviewer asks; leaves the
  owner's `close()` path, which is idempotent, in place; the bound method holds the manager, not the engine, so it does not
  keep the engine alive); (2) an `engine_disposed` event listener: rejected, see above; (3) a module registry cleaned by `atexit`
  only: files would live until exit even for a long-lived process that rebuilds clients; rejected as weaker than (1).
- **Tests** (2, in `test_iris_tls.py`, no driver needed; the engine creation is patched to return a plain object that supports
  weak references): (1) files exist while the engine is referenced and are gone after `del` and `gc.collect()` (fails before);
  (2) a disposed-but-referenced engine still has its files, and `close()` followed by the finalizer does not raise.

## R4. Gitar: records for the VECTOR rule and for "a profile query wins"

- **4a**: new record `2026-12-19-iris-vector-columns-are-read-once-and-published-complete` (the implementer may shorten the slug):
  Decision in one sentence: `_vector_cache` is assigned only after the dictionary read completes, under a per-source lock, so
  every worker sees no cache or the complete one; a failed read is attempted and warned once per run (`IRIS-VECTOR-GRANT`) and
  yields an empty complete cache. Guard: the three tests of `test_iris_vector.py` added by spec 011. Consequences: also states
  the size class of the map (R5). `_vector_columns` cites it as `ADR:<date>-<slug>`.
- **4b**: spec 011 did amend the warning record to v2 and its Amendment says it, but the amendment is not discoverable from the
  title and the sampler cites the older record. Decision: a **dedicated record** `2026-12-19-an-iris-profile-query-wins-over-a-percentage-sample`
  with the sentence "The IRIS sampler neither applies nor rejects a percentage sample when a profile query supplies the rows,
  because the base sampler reads the rows from the query and never applies the percentage", guard `test_iris_sampler.py`; the
  sampler's `_check_percentage` docstring cites it; the v2 amendment of the warning record gets one line pointing to it
  (records are never renamed or rewritten). The reviewer may also have read a branch that did not yet carry the amendment; either
  way the dedicated record answers it.

## R5. Old P2 (a): the caches

Sizes and decision, with evidence:

- `_vector_cache`: the query (`IRIS_VECTOR_COLUMNS`) selects only properties of type `%Library.Vector`, so the map holds one
  small entry per VECTOR column in the Namespace, not one per table or column of the catalog; it is built once and never grows
  after publication. It is a lookup table read once, not an accumulating cache. A cap would drop rows and produce the wrong
  catalog (VARCHAR for a VECTOR column), the defect fixed in spec 011. **Recommendation: leave it unbounded and say why in the
  4a record** (AGENTS.md allows an exception when the structure cannot grow with the input after its single fill; the record is
  the documented reason). Scoping it per schema would change the one-read-per-run contract and is not worth it at this size class.
- `_access_gaps_reported` and `_vector_params_reported`: per-run sets of `(fqn, feature)` and parameter strings; they grow with
  the number of *problem* objects. **Bound them with a cap of 1000 entries** (inside AGENTS.md's 100–1000). At the cap the key is
  not stored and the warning is still recorded (duplicates are possible past the cap; nothing is lost; Principle V). A small helper
  in `iris/metadata.py` (`first_report(seen, key, cap)` returning True if the warning should be recorded) serves both sets.
  `_unknown_types` already has its own structure (`UnknownTypes`); the implementer checks it for a cap and notes the result.
- **Tests** (3, in `test_iris_access.py` and `test_iris_vector.py`): below the cap a repeat is suppressed; at the cap a new key
  is still reported and the set does not grow; the helper is shared by both sets.

## R6. Old P2 (b): the median SQL

- **Check**: `iris/compiles.py` already registers a connector-specific hook (`@compiles(coalesce, "iris")`), is imported by
  `service_spec.py` (so it is registered whenever the connector is used), and the shared `median.py` defines `MedianFn` and holds
  one `@compiles(MedianFn, Dialects.X)` per dialect (about 25 of them, including the IRIS one added by our patch). Other
  connectors' code lives in the shared file because they are upstream; ours can live in our module. AGENTS.md has no rule against
  it; the reviewer's concern is that a shared file carries connector code.
- **Decision**: move the function into `iris/compiles.py` as `@compiles(MedianFn, "iris")` importing `MedianFn` from the shared
  module (a read-only import), delete the hunk, and remove `patches/ingestion__src__metadata__profiler__orm__functions__median.py.patch`
  (and its reviewed copy in `patches-upstream/` if one exists). The upstream branch then no longer touches `median.py`.
  Risk: registration order. `service_spec` is imported before the profiler compiles anything for an IRIS source, as for the existing
  `COALESCE`; a test imports only `compiles` and asserts the registration. `test_iris_median.py` (5 tests) must pass unchanged.
- **Test** (1, `test_iris_compiles.py`): compiling `MedianFn` for the IRIS dialect after importing only the connector's `compiles`
  gives the same SQL as the existing fixture text.

## R7. Old P2 (c): the icon import

- **Check** (`ServiceIconUtils.ts`): the file imports every service icon directly from `../assets/img/...` and `../assets/svg/...`
  (about 40 imports, including `mariadb.svg` and `greenplum.webp`) into `SERVICE_ICON_LOADERS`. That file is the project's
  designated abstraction for service icons; the AGENTS.md sentence ("do not import SVG icons directly from `assets/`; use the
  designated abstraction") is about components, and `ServiceIconUtils.ts` is the abstraction. Our patch adds one import and one map
  entry in the same shape.
- **Demo**: `om-demo-only-patches` lists four UI patches (display names); the icon patch is not among them, so it is part of the
  upstream branch (the connector needs its icon).
- **Decision**: no code change. Reply with the evidence. If the human reviewers ask for another location, change it then.

## R8. Old P2 (d) and the two nits

- `iris/lineage.py` line about 37: `"""Create class instance"""` only repeats the method name. Reword to what it does
  ("Build the source from the workflow configuration, narrow the schema filter, and refuse a connection that is not IRIS's").
  The implementer greps all overlay classes (`rg '"""(Create class instance|Create|Get)'`) and rewords any other that only
  repeats the name; today only this one was found.
- Nit 1: `# noqa`/`pylint` comments without a reason in `iris/connection.py` (line about 244) and `iris/service_spec.py`: add a short
  reason where one is missing (`service_spec.py` already has one). Nit 2: `pytest.raises(Exception)` in
  `tests/integration/iris/test_tls_fixture.py` (line about 143): narrow to the exact exception type the cleanup case raises.
  Both are trivial: **included as one task (T019).**

## R9. Flow and decisions for the user

- **Order**: R2 first (ships alone), then R1, R3, R4, R5–R8, then export/check/rebuild. A phase may be the last one done.
- **Run numbering**: spec 011's run was 5; this spec's is **run 6**. Push with
  `git push --force-with-lease=feature/iris-connector:3ea18749<full id> <fork> <local>:feature/iris-connector`, so a push made
  meanwhile is never overwritten.
- **Decisions** (recommendation first): (1) a dedicated record for "profile query wins" (chosen) vs only the amendment;
  (2) leave `_vector_cache` unbounded with a record (chosen) vs a per-schema scope; (3) cap of 1000 for the two dedup sets;
  (4) no change for the icon; (5) one force-push for the whole round, since the bots re-run on each push.
- **Reply texts**: given in chat only, one paragraph per finding; none is stored in the repository.

## Implementation evidence (2026-12-19, uncommitted)

- T001/T002: PR open-metadata/OpenMetadata#40929 head `3ea1874`, OPEN; baseline 243 connector unit tests, names kept.
- R2 lineage (class `Test003QueryLineage` in `test_iris.py`): on the unchanged code the default run FAILED with `AttributeError: 'IrisLineageSource' object has no attribute 'sql_stmt'`; the other two passed. After the override: all pass. New gap GAP-026, docs row, v3 of the warning record.
- R1 listings: both new tests FAILED before (the error escaped the `with` block) and pass after `return list(...)`. The `report_access_gap` sites in `iris/metadata.py` are the ones of the R1 table; no new lazy site.
- R3 TLS: `test_the_pem_files_are_removed_when_the_engine_is_collected` FAILED before; the disposed-engine test passes before and after. Grep: no `atexit` or finalizer for the PEM files in `ssl_manager.py` or `secure_tempfile.py`; `cleanup_temp_files` is idempotent (a missing file counts as removed).
- R5 caps: `REPORT_CAP = 1000` and `first_report()`; of the three tests, the two that set `metadata.REPORT_CAP` FAILED before (no such name) and the below-cap test passed before and after. `UnknownTypes` is keyed by distinct unmapped type names (a few), so it needs no cap.
- R6 median: the hook now lives in `iris/compiles.py`; the patch is deleted and `make om-export` no longer produces it; `scripts/om_branch.py` and the contract table no longer list `median.py`. `test_iris_median.py` gains one import line (it registered the hook only through another test's import, so it failed alone). The new test in `test_iris_compiles.py` passes; without the hook the five median tests fail alone (seen before the import line was added).
- R7 icon: `ServiceIconUtils.ts` has 108 direct imports from `../assets/...`; our one import has the same shape. No change.
- R8: `create` docstring reworded; reasons added to the three bare suppressions; `pytest.raises(Exception)` narrowed to `RuntimeError` matching `COMMUNICATION LINK ERROR` (the driver's error for a closed port, checked with the installed driver).
- Totals: 254 passed (243 + 11), no existing id removed. `make om-export`, `make om-check` (no diff), `pytest fixtures` (72), `make docs-check` pass.
