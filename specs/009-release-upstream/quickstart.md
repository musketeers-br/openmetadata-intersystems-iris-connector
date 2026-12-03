# Quickstart: validating the release work

Prerequisites: a checkout of this branch, `.om/env` or any Python 3.11 with pytest, `git`. The checks are offline.

## Q1. The checks pass (US1, US4)

```bash
.om/env/bin/python -m pytest fixtures/iris/test_public_text.py fixtures/iris/test_licences.py fixtures/iris/test_docs_links.py -q
```

Expected: all pass. To see a failure message, add a line with a placeholder personal path to a scratch copy of the
README and rerun; the message names the file, the line and the rule. Revert the scratch change.

## Q2. A cold reader (US1)

Someone who has not seen the project reads `README.md` only and answers: what it is, the supported OpenMetadata
version, the licences, the install command, the demo command, where the limitations are. Expected: all six, under
10 minutes (SC-001).

## Q3. The branch contract (US2)

Henrique's dry run, on current OpenMetadata main:

```bash
make om-branch OM_BASE=main
make om-branch OM_BASE=main   # second run
```

Expected: exit 0 both times, equal tree ids in the two reports, diff paths equal to the contents table of
[contracts/om-branch.md](contracts/om-branch.md); then the failure cases of its acceptance checklist.

## Q4. The pre-open checklist (US3)

Walk `docs/release/pre-open-checklist.md` on 2026-12-11. Expected: every item has an evidence link, or the item
names its owner and date.

## Q5. Gap coverage (US4)

Run Q1, then read the README, the help panel and `docs/release/pr-description.md` for any limitation worded
without a link. Expected: none; GAP-006 shows its decision; GAP-019 shows the re-check result and date.

## Q6. Demo token (US6)

```bash
grep -rn "jwtToken" demo/workflows
```

Expected: every match reads the token from the environment, with no pasted value; the demo README has the export
step.
