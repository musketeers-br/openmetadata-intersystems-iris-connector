# Data Model: Release and upstream

No stored data. These are the files and records the spec defines.

## Release documents (`docs/release/`)

| File | Holds | Checked by |
|---|---|---|
| `pre-open-checklist.md` | The ten items of research R4, each with an evidence link and a tick | public-text, gap |
| `pr-description.md` | The upstream pull request text (R5) | public-text, gap |
| `maintenance.md` | Watch routine, cadence, nudge template (R6) | public-text |
| `open-exchange.md` | Listing checklist and listing text (R8) | public-text, gap |

## Pre-open checklist item

| Field | Rule |
|---|---|
| id | 1 to 10 |
| statement | one sentence, testable |
| evidence | a link (file, CI run, report, recording); empty means not done |
| owner | planner, implementer, Henrique, or user |
| date | the day it must be ticked (checkpoint 2026-12-11) |

## Gap entry (existing format, unchanged)

Component, IRIS tracks, found in spec, reproduction, expected, actual, connector behavior, user workaround,
upstream status. This spec adds two facts to existing entries: GAP-019's re-check result (commit and date of
OpenMetadata main) and GAP-006's decision (hidden with a reason, or a docs row).

## Branch report (`om-branch-report.md`)

Base commit and date; this repository's commit; tree id; file list (added, edited); patches applied; checks and
results; sizes. Not committed to either repository; attached to the pre-open checklist as evidence.

## Check exception entry

`(file, rule, reason)`, reviewed in the pull request that adds it.

## State transitions

Pull request: `drafted → checklist complete (checkpoint) → announced → opened → in review → merged | closed`.
`opened → in review` repeats with each requested change: overlay edit, `make om-branch`, push. Open Exchange
listing: `drafted → submitted → approved | changes requested → submitted`.
