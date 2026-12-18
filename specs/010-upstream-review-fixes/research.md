# Research: Upstream review fixes

Decisions for spec 010. Nothing here cites private correspondence. Open items are marked **Open** with a
recommendation; none blocks the start.

## R1. Where the records go and how they get there

- **Decision**: new files `docs/decisions/<date>-<slug>.md` in OpenMetadata's tree, written in `.om/` and exported
  to `overlay/docs/decisions/`. `make om-branch` already copies every overlay file and derives check 1's expected
  paths from `overlay/`, so no script change is needed; only the contract's contents table gains a row.
- **Format**: OpenMetadata's `docs/decisions/README.md` (read in the development tree): file name
  `YYYY-MM-DD-short-kebab-slug.md`, never renamed, header fields `Status`, `Revisions`, `Deciders`, `Guard`, `Related`,
  then `Context`, `Decision`, `Consequences`; cited as `ADR:<date>-<slug>`. The README says a PR that makes such a
  choice adds the record in the same PR because the repository squash-merges.
- **Date**: one shared date, the day the records are written (2026-12-17 as planned). The date never moves.
- **Alternatives**: one big record (rejected: the format is one decision per file); putting the rules in a code
  comment only (rejected: the reviewer asked for records, and several rules are contracts for callers).

## R2. The driver record and the `setup.py` citation

- **Decision**: record 1 of [data-model.md](data-model.md). The `iris` entry of `ingestion/setup.py` gets a
  one-line comment `# ADR:<date>-<slug>` next to it, added through the existing `ingestion__setup.py.patch`.
- **Facts to verify before writing** (do not copy the reviewer's list): which extras install the driver and the
  dialect in the branch's lock file. `make om-branch`'s driver check (check 4) already prints them (run 3 report);
  the record lists exactly those aggregates (the reviewer names `all`, `all-dev-env` and `slim`).
- **Why `slim` is named**: it ships in images, so a non-open-source driver being there is a deliberate choice the
  next contributor must see.
- **Alternative**: a comment in `setup.py` with the rule (rejected: the record is the durable form; the comment only
  points to it).

## R3. Rewriting the citations: code only

- **Decision**: rewrite, in place, every comment, docstring and cited string in the files the branch adds
  (connector 8 files, tests 24 files including `data/seed.py`, `data/expected.py` and the profiler harness).
  Rule per citation:
  1. it explains a rule that has a record (data-model table) → `ADR:<date>-<slug>`;
  2. it explains something local → say it in words, one line;
  3. it only says where the work was planned (`spec 006`, `research R2`, `FR-013a`) → delete the reference and keep
     the sentence.
- **Special cases**:
  - `test_iris_access_guard.py:29`, `test_iris.py:289`: strings shown in test output; reword.
  - `data/seed.py` version notes (`spec 001` … `spec 007`): rewrite as a plain list of what each seed block adds.
  - `types.py:61`: a note rendered into the connector docs' type table; reword and run `make docs-types`.
  - the comment "Query-log lineage is spec 010" in `test_metadata_core.py`: say "query-log lineage is not part of
    this connector version"; the number now belongs to this spec.
- **Alternatives**: leave the tests alone (rejected: the branch adds them, and the review said "and others; grep the
  whole overlay"); do a find-and-replace of ids (rejected: it would leave sentences that make no sense).

## R4. Keeping it fixed, and proving it changed no behavior

- **Check**: `fixtures/iris/test_upstream_citations.py`, offline, in `pytest fixtures` (every CI cell):
  1. no forbidden token (data-model table) in `overlay/` except `ingestion/LICENSE`;
  2. every `ADR:<date>-<slug>` in `overlay/` files and in the added lines of `patches/*.patch` resolves to
     `overlay/docs/decisions/<date>-<slug>.md`;
  3. every record has the format fields and names a guard that exists (a test file or `reviewer`);
  4. the public gap report may be named only by URL, only inside `overlay/docs/decisions/`.
  Failure messages name the file, line and token.
- **Proof of no behavior change** (run once, result recorded here): a throwaway script in the scratch area, not
  committed, compares the syntax tree of each Python file of `overlay/` at the previous commit and now, after
  dropping docstrings and replacing every string constant that matches a forbidden token by a placeholder. Zero
  differences expected. Together with the unit tests (same 236 tests, same names, all green) this shows the
  rewrite is code-only. Docstring edits are the only AST differences allowed, and the script says which.
- **Alternatives**: a committed AST test (rejected: it would compare against git history in CI for no lasting
  value); trust the unit tests alone (rejected: comments and strings can hide a typo that tests do not touch).

## R5. The converter and its guard

- **Decision**: delete `overlay/openmetadata-service/.../IrisConnectionClassConverter.java`; in `.om/`, edit
  `ClassConverterFactory.java` to add the nested entry for `IrisConnection` (`authType` → `basicAuth`,
  `sslConfig` → `ValidateSSLClientConfig`) in `NESTED_CONFIG_CONVERTERS`, remove the `IrisConnection` line from the
  converter map, keep the `IrisConnection` import; `make om-export` rewrites the patch. The development base (2.1.1)
  already has the nested map, `NestedConfigClassConverter` and `NestedSecretConverterCoverageTest`; `make om-branch`
  applies the patch on `main` with a three-way merge (run 3 did the same for the old line).
- **Guard**: `NestedSecretConverterCoverageTest` (2 tests) in the Maven container, e.g.
  `mvn -pl openmetadata-service test -Dtest=NestedSecretConverterCoverageTest` with the existing image and its
  named volume. It walks every connection schema, so it also catches an uncovered IRIS property by itself.
- **Negative control** (FR-010): in `.om/`, temporarily remove the IRIS nested entry (and only that), run the test,
  expect a failure message that names `IrisConnection.authType` and `IrisConnection.sslConfig`, restore the file,
  run again and expect a pass. Record both outputs here. The control edit is never exported: `git -C .om diff`
  before `make om-export` must show only the intended change.
- **Optional extra evidence** (only if the demo stack happens to be up): create an IRIS and a Postgres service
  through the API and confirm both return `*********` for the password, as in T042 of spec 000. Not required.
- **Alternative**: keep the class (rejected: it is the duplicate the reviewer pointed at, and the base says only
  converters that need more logic get their own class).

## R6. Rebuild, contract, documents and the reply

- **Contract** (`specs/009-release-upstream/contracts/om-branch.md`): the "Server masking" row becomes "the nested
  entry for `IrisConnection` in `ClassConverterFactory.java`"; a new row "Decision records:
  `docs/decisions/<date>-*.md` (the six records of spec 010)"; the "never in the branch" list says `docs/adr/` of
  this repository is excluded, while OpenMetadata's own `docs/decisions/` is where the records go.
- **Documents**: `docs/release/pr-description.md` (the driver rule in prose now points to the record; the converter
  line) and `docs/release/pre-open-checklist.md` (item 3 table, "Server masking" row; item 1 closes with R7).
- **Run**: `make om-branch` on the committed state, exit 0, report saved as `docs/release/om-branch/report-4.md`
  (base, commit, tree, files, checks). The base may have moved; a conflict (exit 2) is handled as in spec 009.
- **Reply text** `docs/release/review-reply-1.md`, short, per finding: what changed, where (record names, files),
  how it was checked (unit tests, the coverage test and its negative control, `make om-branch` exit 0). No reference
  to anything private.
- **After** (user): force-push the rebuilt commit to `feature/iris-connector` on the fork (a force push, because
  the branch is a single rebuilt commit), post the reply on the pull request, and check that the bot's findings
  close on the next pass.

## R7. Self-review against `REVIEW.md`

- **Decision**: after the rebuild, read `REVIEW.md` of the base the branch was built on, go through the branch's
  diff, and write a table here: rule, applies (yes/no), verdict (green/red/n.a.), fix or reason. Fix reds in the
  overlay and rebuild once more if needed. The pre-open checklist's item 1 (guides re-read) is closed with this.
- **Scope guard**: findings that would change behavior are not fixed in this spec; each gets an issue and a line in
  the reply instead.

## R8. Schedule and risks

| Step | Who | When |
|---|---|---|
| Records, citations, converter, check, tests | implementer | the first hours |
| `make om-branch` run 4, documents, reply text | implementer | same day |
| Self-review table and fixes | implementer | same day, after the run |
| Force-push, reply, watch the bot | user | after the implementer's report |

Risks:
- the Maven test needs `openmetadata-spec` generated classes: they exist in the development tree from earlier builds;
  if not, the container run builds them (slower, still within the budget);
- an uncovered IRIS property found by the coverage test would be a real masking gap: fix it in the same change;
- `main` moved: a conflict in `ClassConverterFactory.java` is resolved with a reviewed copy in `patches-upstream/`
  as already allowed by the contract;
- disk: the second tree (about 3 GB) and the Maven volume; `make om-branch` stops below 4 GB free.

## Implementation evidence (2026-12-17, uncommitted tree)

- R2 facts: the `iris` entry is also in the `all`, `all-dev-env` and `slim` extras (setup.py excludes `db2` etc. from the aggregates, not `iris`); recorded in the driver-rule record.
- R4 citation rewrite: code-only. Unit tests `236 passed`, same 236 test ids as the baseline. Python syntax-tree comparison (HEAD overlay vs `.om`, docstrings dropped, forbidden-token strings masked): 41 files, 3 with differences, exactly the reworded strings (`types.py` type-table note, `seed.py` VERSION_HISTORY, `test_iris.py` assertion message). `fixtures/iris/test_upstream_citations.py` passes on the tree.
- R5 masking: `NestedSecretConverterCoverageTest` with the nested `IrisConnection` entry: 1 test run in the filtered class, 0 failures, BUILD SUCCESS (`mvn package -pl openmetadata-service -am -Dtest=NestedSecretConverterCoverageTest`). Negative control (entry removed): FAILURE, "[IrisConnection.authType, IrisConnection.sslConfig]" named; entry restored, `git diff` of openmetadata-service shows only the 8 added lines.
- R6: PR open-metadata/OpenMetadata#40929 was still OPEN, draft, head `38451bf` at the start.

### R7 result: self-review of the branch's final diff (2026-12-18)

Branch `feature/iris-connector` `f4d688c` (tree `d5bf648`) on OpenMetadata `main` at `c4a1c86`; `REVIEW.md` read from that
tree. The diff has 86 files (10,044 added, 80 removed); 20 are generated UI files. Read for each rule of the file, by
the sections that can apply to a connector.

| Rule (REVIEW.md) | Applies | Verdict | Fix or reason |
|---|---|---|---|
| Decision records: omission (a durable rule with no record) | yes | green | six records state the driver rule, the schema filter, the Namespace, the warnings, the dialect state and the type table |
| Decision records: contradiction (a line undoes an Accepted record) | yes | green | the records are new; no existing record is cited or undone |
| Decision records: format and `ADR:<date>-<slug>` citations | yes | green | every citation resolves to a file of the diff (`test_upstream_citations.py` in the development repository) |
| A comment, ADR or description claim the code does not keep | yes | green | each record's Guard names a test that exists; the description's converter line matches the diff |
| Comments are not a fix (words such as "not supported yet", "for now", "TODO", "best effort") | yes | green | none in the added Python, Java or records |
| Comment narration (PR numbers, thread ids, line-number citations) | yes | green | only the issue link `#21743` in the records' Related field, which is a real reference |
| Fix lint instead of suppressing it (a suppression carries `-- reason`) | yes | nit | 3 suppressions have no reason text: the `pylint: disable` on the late import in `connection.py` and two `type: ignore[override]` in `metadata.py`. Adding the reason is comment-only; deferred to the next rebuild, since after a first review only red findings are posted |
| A test that cannot fail (`assertThrows(Exception)` shape) | yes | nit | `pytest.raises(Exception)` in `test_tls_fixture.py:143` is a cleanup step that only needs the connect to fail; it carries its reason. No change |
| Authorization, masking and trust (secrets behind a `oneOf`) | yes | green | nested `IrisConnection` entry in `ClassConverterFactory`; `NestedSecretConverterCoverageTest` passes on this tree and fails, naming `IrisConnection.authType` and `IrisConnection.sslConfig`, with the entry removed |
| Which change needs which test (connector boundary, bug fix) | yes | green | 236 unit tests and the integration suites cover the connector; check 6 of the run passes |
| Reuse instead of forking | yes | green | the converter class that duplicated a nested entry is gone; the connector reuses `NestedConfigClassConverter`'s pattern, the sampler and the dialect hooks |
| Delete what does nothing | yes | green | no ignored props, flags or components without an importer in the diff |
| Ingestion: scope, lineage that does not guess, fallbacks that invent no data | yes | green | the connector reads one Namespace as the database; lineage is not part of this version and no edge is invented; unknown types are cataloged as UNKNOWN with a warning |
| One concern per PR; behavior changes disclosed in the description | yes | green | one new connector; the description's "No existing type changes" matches the diff |
| Authorization (RDF, search, MCP, bulk import), Writes and data integrity, Concurrency and caches, Search, Migrations, UI design system | no | n.a. | the diff adds no endpoint, query, migration, cache, search mapping or UI component logic; the UI files are registration entries and regenerated files |
| Collate builds against `main` | no | n.a. | no shared signature changes |

No red finding. The two nits are not fixed here: they change comments only and would need another rebuild, and the
`REVIEW.md` cap says only red findings are posted after the first review.

### Run 4 numbers (2026-12-18)

`make om-branch` on `dade58d`: base `main` at `c4a1c86` (moved from `5769fe5`), exit 0, every check passed, branch commit `f4d688c`, tree `d5bf648`. `NestedSecretConverterCoverageTest` on that output: 2 tests, 0 failures (the first Maven runs failed to compile only because stale generated spec classes from the older base were still in the checkout's `target/`; a rebuild from a removed `openmetadata-spec/target` compiled and passed).
