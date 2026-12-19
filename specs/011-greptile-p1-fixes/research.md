# Research: Greptile P1 fixes

Decisions for spec 011. Nothing here cites private correspondence. Open items are marked **Open** with a recommendation.

## R1. The VECTOR cache: publish only when complete, with one read

- **Symptom**: with `threads` above 1, a table with a VECTOR column can be cataloged as VARCHAR even though the login has the
  grant, depending on which worker gets there first.
- **Root cause** (`overlay/.../iris/metadata.py`, `_vector_columns`, about lines 234–253 on the 010 branch): the method returns
  `self._vector_cache` when `"_vector_cache" in self.__dict__`, and otherwise sets `self._vector_cache = {}` **before** it
  runs the dictionary query, then replaces it with the real map. A second worker that arrives during the query passes the
  check, returns the empty dict, and `enrich_vector_columns` (about lines 203–232) finds no VECTOR column for its table.
- **Options**:
  1. Local variable, one assignment at the end, no lock: removes the empty publication, but two workers can both read the
     dictionary and, on a failing read, both record the `IRIS-VECTOR-GRANT` hint; the hint is meant to be once per run.
  2. **Lock, double-checked fast path, local variable, one assignment when complete (chosen)**: one read, one hint, no
     waiting once the cache is published.
  3. Read the dictionary eagerly at the start of the run: rejected, it breaks the rule (and an existing test) that nothing is
     read until a VARCHAR column is met.
- **Decision**: option 2. The lock is per source object and is created the way the neighboring state already is,
  `vars(self).setdefault("_vector_lock", threading.Lock())` (atomic, no `__init__` change, and the tests that build the source
  without calling `__init__` keep working). Inside `with lock:` re-check the cache, build the map in a local variable, publish
  it with one assignment, and on `SQLAlchemyError` publish the empty map after recording the one hint. A non-database error
  propagates, and the `with` block releases the lock. The fast path reads `"_vector_cache" in self.__dict__` without the lock.
- **Tests** (3, in `test_iris_vector.py`, reusing `_source`, `_Connection`, `_grants`; no sleeps, bounded waits only):
  1. `a second worker waits for the dictionary read and gets the rows` (**fails before the fix**): the fake connection's
     `execute` signals that it is reading and waits for a release event; worker A starts and is held there; worker B starts
     and calls `_vector_columns()`. The source's lock is replaced before the run by a small recording wrapper that sets a
     "contended" event when B finds it taken; B's thread also sets the same event when it returns. The test waits for that
     event (so it knows B either blocked or returned), then releases A, joins both, and asserts B's result equals the rows and
     the connection saw exactly one `execute`. Before the fix B returns the empty dict, so the assertion fails; after it B waited.
  2. `no cache is visible while the read is in progress` (**fails before the fix**): inside the fake `execute`, assert
     `"_vector_cache" not in vars(source)`; once it returns, assert it holds the rows.
  3. `a failing read under two workers gives one attempt and one hint` (guards unchanged behavior; passes before and after):
     the same interleaving with an `execute` that raises a database error; one attempt, one `IRIS-VECTOR-GRANT` warning, both
     results empty.
- **Alternative for the interleaving**: re-enter `_vector_columns()` from inside the fake `execute` (no threads): rejected for
  the chosen design, because a non-reentrant lock would deadlock; it would suit option 1 only.

## R2. The sampler: a sample query is exempt from the percentage rule

- **Symptom**: a table with a custom profile query is skipped (and one `IRIS-PROFILER-UNSUPPORTED` warning is recorded) when a
  percentage below 100 is inherited from its schema, database or pipeline, although the query decides the rows.
- **Root cause** (`overlay/.../iris/sampler.py`, `IrisSampler.__init__` and `_check_percentage`, about lines 66–101): the
  constructor calls `_check_percentage()` unconditionally after `super().__init__`, which already sets `self.sample_query`
  from the table's configuration. In OpenMetadata's base classes a sample query has priority: `SQASampler.get_dataset` returns
  `_rdn_sample_from_user_query()` when `sample_query` is set, and `SamplerInterface.applies_sampling` is `True` for it; the
  percentage branch (`get_sample_query`) is never reached. The same constructor already exempts the randomized warning with
  `and not self.sample_query`, so the percentage rule is the inconsistent one.
- **Decision**: `_check_percentage` returns at once when `self.sample_query` is truthy (the base's own truthiness: an empty
  string is no query), with a one-line comment that says why in plain words: the base reads the rows from the query and never
  applies a percentage. No citation of this repository's records (the check of spec 010).
- **Tests** (3, in `test_iris_sampler.py`; the `_sampler` helper gets a `sample_query=None` argument passed to
  `DatabaseSamplerConfig`):
  1. `a profile query is sampled through the query even with a percentage below 100` (**fails before the fix**): construction
     succeeds, no `IRIS-PROFILER-UNSUPPORTED` warning, and `get_dataset()` is routed to the base's user-query method (patch it
     to return a sentinel, so the test needs no IRIS and no session).
  2. `without a profile query the percentage still skips the table` (guards unchanged behavior): an absent and an empty
     `sample_query` both raise `IrisSamplingSkippedError` with one warning per run.
  3. `a profile query with a row-count sample changes nothing` (guards unchanged behavior): no skip, no warning.
- **Left as is**: `_check_readable` still runs with a query: it reads the cataloged columns of the entity (no rows) and the
  query normally selects from that table. If a query selects from other objects the check is stricter than needed but not
  wrong; the reviewer did not raise it, so it is a candidate for later, not part of this spec.

## R3. The cache bound (P2 a) stays separate

Doing P1 #1 does not make a bound natural: the fix changes **when** the cache is published, not **how much** it holds. A bound
needs a different read scope (per schema, with an eviction rule), which changes the contract that the dictionary is read once
per run and the tests that state it, and it touches `_access_gaps_reported` and `_vector_params_reported`, which are per-run
warning de-duplication sets bounded by the number of problem objects rather than by the catalog. The lock added here guards
only publication, and a later per-schema cache can reuse it. Recommendation: a separate small spec for P2 (a) (with the
median move (b) and the docstring (d) if the user wants them in the same pass), so this spec stays a pure behavior fix.

## R4. The record, the docs, and the reply

- **Record**: `overlay/docs/decisions/2026-12-17-iris-access-gaps-and-unsupported-features-are-warnings-never-failures.md`
  gets `Revisions: v1 2026-12-17 (initial) · v2 <day it lands> (a custom profile query is exempt from the percentage skip)`, the
  new tests added to `Guard`, and an `## Amendment` section (v2) with the rule in two sentences. The record is never
  renamed and its v1 text is not rewritten (OpenMetadata's format).
- **Docs** (repository only, not in the upstream branch): the Sampling paragraph of `docs/connector/iris/index.md` and the
  connector-behavior line of the no-random-function gap entry say "unless the table's profile query supplies the rows", keeping the
  gap link the wording rule of spec 009 requires.
- **Reply** `docs/release/review-reply-2.md`: for each P1 finding, the cause in one sentence, the fix, the tests (names, and that
  three fail before the fix), and the `make om-branch` run 5 result; plain, no private references.

## R5. Flow, order, and what the user decides

- **Order**: failing tests first (R1 tests 1–2, R2 test 1 red), then the two fixes, then the record and docs, then
  `make om-export`, `make om-check`, `pytest fixtures`, `make docs-check`; the user commits; `make om-branch` run 5; reply
  text; the user force-pushes.
- **Run numbering**: run 4 belongs to spec 010; this spec's run is 5 and is built on a commit that contains 010's changes.
- **Decisions for the user** (with recommendations):
  1. One force-push for 010 and 011 together, or two. Recommendation: two, pushing 010 as soon as its run is ready (it answers
     a review that already asks for changes) and 011 after; each push re-runs the bots, and one combined push would delay the
     answer to the first review for the sake of fewer notifications.
  2. Whether the reply mentions the P2 findings. Recommendation: one line saying they are tracked for a follow-up, only if the
     user commits to doing them; otherwise leave them unmentioned.
  3. Whether the P2 items go into one follow-up spec (012). Recommendation: yes, small, after the P1 fixes are pushed.
- **Optional extra evidence**: with an IRIS container up (`make iris-up`, the existing image, removed afterwards), run a profile
  of one table with a profile query and a percentage below 100 through the integration test harness. Not required; skip without a
  container.

## Implementation evidence (2026-12-18, uncommitted)

- T001: spec 010's run 4 finished (branch commit `f4d688c`); #52 of this repository still open; PR open-metadata/OpenMetadata#40929 still OPEN at head `38451bf` (not yet force-pushed with run 4).
- T002 baseline: `make om-check` no diff; 236 connector unit tests passed; the collected ids were kept.
- R1 (cache), against the unchanged code: `test_a_second_worker_waits_for_the_dictionary_read_and_gets_the_rows` FAILED, `test_no_cache_is_visible_while_the_read_is_in_progress` FAILED, `test_a_failing_read_under_two_workers_gives_one_attempt_and_one_hint` passed. After the fix (lock, local variable, one assignment): all three pass. The tests use events with bounded waits (5 s) and no sleeps.
- R2 (sampler), against the unchanged code: `test_a_profile_query_is_sampled_through_the_query_even_with_a_percentage_below_100` FAILED; `test_without_a_profile_query_the_percentage_still_skips_the_table` (absent and empty query) and `test_a_profile_query_with_a_row_count_sample_changes_nothing` passed. After the fix: all pass.
- Totals: 243 passed (236 unchanged ids, none removed, + 3 cache tests + 4 sampler cases; the "without a profile query" test is parametrized over an absent and an empty query, so the total is 243, not the 242 expected).
- Record amended (v2), the Sampling paragraph and the GAP-014 connector-behavior line say a profile query is exempt. `make om-export`, `make om-check` (no diff), `make docs-check` pass; `pytest fixtures`: 71 pass, 1 fails (`test_no_tracked_file_names_the_planning_repository`, on the committed `fixtures/iris/test_upstream_citations.py:25`, fixed by spec 010's pending one-line change, not touched here).
