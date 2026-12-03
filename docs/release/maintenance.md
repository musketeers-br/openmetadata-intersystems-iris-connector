# Keeping the upstream pull request alive

A pull request that nobody tends is closed. This is the routine for the connector's pull request against
OpenMetadata's main repository, from the day it is opened until maintainers merge or close it.

**Owner:** the user. **Backup:** Henrique Dias.

## Cadence

| When | What |
|---|---|
| Every 7 days | Open the pull request: read new comments and the state of its checks. |
| Within 2 days of a CI or review notification | Answer, or make the change that was asked for. |
| Before 14 days of silence | Post an update, or a nudge (template below). |
| 37 days of silence | The stale limit of OpenMetadata's bot. This is the hard stop: the routine above never lets it come near. |

## Every requested change goes through the overlay

1. Make the change in the overlay (`overlay/`, `patches/`), with its test. Never edit the upstream branch by hand.
2. Run `pytest fixtures`, `make docs-check` and, for OpenMetadata files, `make om-export`.
3. Rebuild the branch with `make om-branch` and read its report. The produced tree must match the contents table
   of the branch contract ([om-branch.md](../../specs/009-release-upstream/contracts/om-branch.md)).
4. Push the rebuilt branch to the pull request, and answer the reviewer with what changed.

Keeping one source means the repository and the pull request cannot drift apart.

## What is not accepted without the user

A reviewer may ask for a change that works around a gap in IRIS, its driver or the dialect, or that goes
against the repository's constitution (for example vendoring the driver). Do not accept it. Raise it with the
user: the answer may be a gap entry, an explanation, or a different change.

## Nudge template

> Hello, this pull request adds an InterSystems IRIS connector (metadata, profiler and data quality, dbt lineage).
> It is rebased on the current `main` and its checks pass. Is there anything blocking a review, or something we can
> change to make it easier? We can answer within two days.

Post it as a plain comment, once, and not before 7 days since the last activity on the pull request.
