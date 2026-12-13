# Contract: offline checks

All run under `pytest fixtures` (every CI cell, no IRIS needed, under 5 s together). Each failure names the file,
the line and the rule, and says how to fix it or where the reviewed exception list lives.

## `fixtures/iris/test_public_text.py` (new)

Scans every tracked text file (`git ls-files`), excluding `.specify/`, binary files and the test file itself.

| Rule | Fails on | Exceptions |
|---|---|---|
| secret | JWT-shaped strings, private-key blocks, cloud-key prefixes | the demo's fixed throwaway credentials, listed per file with a reason |
| personal path | a home-directory path of a person's machine (macOS or Linux) | none |
| status text | "work in progress", "this README is a stub", "coming soon" in `README.md`, `docs/`, `demo/` | none |
| correspondence or channel | a narrow word list kept in the test file (built from split strings): the support-channel name, support mailbox patterns, phrases that quote or summarize a message, call or meeting. No generic words. This file and the other spec artifacts name the rule by category, never by the phrases | none |
| attribution | the commit-trailer patterns of AI attribution | none |

## `fixtures/iris/test_licences.py` (new)

| Rule | Fails on |
|---|---|
| root licence | `LICENSE` is not Apache-2.0 |
| ingestion licence | `overlay/ingestion/LICENSE` differs from the Collate Community License 1.0 text |
| headers | a Python file under `overlay/ingestion/` without OpenMetadata's header |
| driver | any tracked driver or dialect source, or a vendored wheel |
| extra | the driver named in a packaging patch outside the `iris` extra |

## `fixtures/iris/test_docs_links.py` (extended)

| Rule | Change |
|---|---|
| scope | adds `README.md`, the help panel, `docs/release/*.md`, `docs/upstream/README.md` to the scanned files |
| existence | every `GAP-NNN` link names an entry that exists (unchanged) |
| coverage | every entry not on the hidden list has a docs row (unchanged); GAP-006 is decided |
| wording (new) | a line with "limitation", "known issue", "not supported", "no effect" or "workaround" has a gap link, or is on the reviewed allow-list with a reason |

## Exception lists

One reviewed list per check, in the test file, each entry with `(file, rule, reason)`. Adding an entry is a review
decision, not a convenience.
