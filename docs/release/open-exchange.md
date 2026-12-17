# Open Exchange listing

The checklist and the text for the InterSystems Open Exchange listing of the connector. All of it comes from
technical facts of this repository. **The submission form's own field names and limits are not copied here:** the
person who submits checks every field below against the form and adjusts this file first, so the listing and the
README never disagree.

## Checklist

| Item | Source | Ready |
|---|---|---|
| Name | below | [ ] |
| Short description (one line) | below | [ ] |
| Long description | below | [ ] |
| Supported IRIS and OpenMetadata versions | below | [ ] |
| Install steps, with the optional extra and its terms | below | [ ] |
| Licence | below | [ ] |
| Repository, docs and demo links | below | [ ] |
| Screen recording | [the demo walkthrough](https://youtu.be/rUEN6D7BZRc) | [ ] |
| Least-privilege grants | below | [ ] |
| Known gaps, by link | below | [ ] |
| Where to report a problem | below | [ ] |

## Listing text

**Name.** InterSystems IRIS connector for OpenMetadata

**Short description.** Catalog, profile and trace the lineage of InterSystems IRIS data in OpenMetadata.

**Long description.** The connector adds InterSystems IRIS as a database service in OpenMetadata. It ingests
schemas, tables, views (with definitions and view lineage), columns, keys and descriptions; maps every IRIS type,
including `VECTOR`; profiles tables and runs data-quality tests that IRIS SQL can evaluate; and reads dbt lineage
through OpenMetadata's own dbt ingestion. A login with `SELECT` on the schemas is enough, and a missing optional
grant is a warning, not a failure. The repository holds the connector as an overlay on a pinned OpenMetadata release
and a local demo that shows it end to end.

**Versions.** OpenMetadata 2.1.1. InterSystems IRIS 2026.1 (extended maintenance), 2026.3 (continuous delivery) and
the 2026.x preview.

**Install.** The connector uses InterSystems' official driver and dialect, which come with an optional extra:
`pip install "openmetadata-ingestion[iris]"`. These two packages are under the InterSystems External Repository
Terms of Use, which are not an open-source licence, and they are never vendored. Then add an IRIS service in
OpenMetadata (UI or YAML). Steps: [connector docs](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/docs/connector/iris/index.md).

**Licence.** The repository root is Apache-2.0. The part of the repository that follows OpenMetadata's ingestion code
is under the Collate Community License 1.0. The driver extra is under InterSystems' terms.

**Links.**

- Repository: https://github.com/musketeers-br/openmetadata-intersystems-iris-connector
- Connector docs: [docs/connector/iris/](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/docs/connector/iris/index.md)
- Demo (about 30 minutes): [demo/README.md](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/demo/README.md)

**Grants.** One login with `SELECT ON SCHEMA <schema>` for each schema to catalog; no role, no write privilege. Optional:
`SELECT` on `%Dictionary.CompiledProperty` (the `VECTOR` element type and dimension) and on
`%Dictionary.PropertyDefinition` (the dialect's full reflection). The table is in the
[connector docs](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/docs/connector/iris/index.md#grants).

**Known gaps.** Each has a reproduction in the [gap report](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md).

- Random sampling is not random ([GAP-014](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-014--no-random-function-in-iris-sql)).
- There is no histogram ([GAP-016](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-016--a-delimited-identifier-cannot-contain-)).
- Stream columns are not profiled ([GAP-017](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-017--aggregate-and-scalar-functions-are-not-supported-on-stream-columns)).
- The regular-expression tests abort ([GAP-019](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-019--no-regular-expression-predicate-in-iris-sql)).
- A table the login holds no privilege on is not listed ([GAP-003](https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/GAP-REPORT.md#gap-003--objects-invisible-to-a-login-cannot-be-detected-by-that-login)).

**Reporting a problem.** Open an issue in the repository's issue tracker.

## After the submission

Record here, with the date, what the review answers. If it asks for changes, update this file and the README
together.
