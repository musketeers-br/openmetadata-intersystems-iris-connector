# Contract: VECTOR warnings

Replaces the warnings contract's `IRIS-VECTOR-GRANT` text and keeps `IRIS-VECTOR-PARAMS`. Revision 2
(2026-12-02) names `%Dictionary.CompiledProperty` again: revision 1 named `PropertyDefinition`
(SPIKE-03), which does not list inherited properties (GAP-002).

| Code | Key | Reason | Emitted |
|---|---|---|---|
| `IRIS-VECTOR-GRANT` | `<service>.<Namespace>` | `IRIS-VECTOR-GRANT: if this Namespace has VECTOR columns, GRANT SELECT ON %Dictionary.CompiledProperty TO <username> to catalog their element type and dimension — <first line of the error>` | once per run, on the first `varchar` column read, only when the dictionary query failed |
| `IRIS-VECTOR-PARAMS` | `<service>.<Namespace>.<Schema>.<Table>.<Column>` | `IRIS-VECTOR-PARAMS: could not parse VECTOR parameters '<raw>'; cataloged as VARCHAR` (no `DATATYPE`, or a `LEN` that is not a positive integer), or `IRIS-VECTOR-PARAMS: VECTOR element type '<type>' is not mapped; cataloged as ARRAY of UNKNOWN` | once per column per run |

A missing or empty `LEN` is a VECTOR declared without a length: no warning (revision 2).

## Rules

- **Username:** `<username>` is the connection's login (`IrisConnection.username`). No password, no
  URL.
- **Failed query:** the query runs once per run (the ADR-0015 preset is not consulted, since it probes
  `PropertyDefinition`). Whatever the reason it fails (a missing privilege gives
  `[SQLCODE: <-99>:<Privilege violation>]`), the hint names the grant, and the first line of the error
  is appended after ` — `. It is never an `IRIS-ACCESS` warning per table.
- **Parameters in the message:** the raw parameters are dictionary metadata, not row data, so they
  may appear in the message.
- **Conditional text:** a login without the grant cannot tell whether the Namespace has VECTOR
  columns, so the hint says "if" (review decision, 2026-11-26).
- **Tests:** they assert on the code prefix and the key.
