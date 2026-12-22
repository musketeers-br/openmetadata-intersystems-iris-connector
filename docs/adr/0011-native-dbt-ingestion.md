# ADR-0011 — dbt via OpenMetadata's native dbt ingestion

- **Status:** Accepted; the dbt-iris FQN output is confirmed by SPIKE-05 in spec 007 (2026-11-28) · **Date:** 2026-11-24 · **Deciders:** Henry Pereira, Henrique Dias
- **Spine:** AD-11 · **Binds:** FR-18 · **Constitution:** I

## Context

OpenMetadata's dbt ingestion reads `manifest.json`, `catalog.json` and `run_results.json` and matches models to existing tables by FQN. `dbt-iris` 1.9.2 is community-maintained and was last released in February 2025. It may lag `dbt-core` and may pull the community dialect (`sqlalchemy-iris`).

## Decision

- **No dbt code** in `iris/`.
- **Compatibility comes from the FQNs.** [ADR-0004](0004-namespace-is-database.md) makes them match: the dbt-iris fixture project must produce `database = <Namespace>` and `schema = <Schema>`.
- **Isolated environment.** The fixture dbt project lives in the dev repo's `fixtures/dbt/` and runs in its **own** virtualenv, so it never shares an environment with the connector ([ADR-0002](0002-official-driver-only.md)).
- **dbt-iris defects** (version conflicts, wrong database name in artifacts) go to the Gap Report. If needed, the artifacts used by the test are committed as fixtures, so CI does not depend on dbt-iris installing.

## Consequences

- Spec 007 is mostly fixtures, configuration, tests and docs. Connector code changes only if FQN matching reveals a mapping bug, and that fix belongs to ADR-0004 / ADR-0005.
- dbt-iris builds `view` models as tables (GAP-021), and it vendors an unversioned copy of the driver instead of depending on it (GAP-022).
- Table-level lineage is the target. Column-level lineage is whatever OpenMetadata derives from the artifacts.

## Validation

Spec 007:
- the sample project's models match existing assets as `<service>.USER.<Schema>.<Table>`;
- lineage edges exist;
- dbt descriptions appear on the assets.

## Amendment (2026-12-20, spec 014)

The decision stands: native dbt ingestion, no dbt code in the connector, an isolated environment. The tested version is now
**dbt-iris 2.1.0** (dbt-core 1.10 or later, Python 3.10 or later); 1.9.x is no longer tested, and the Context line that dbt-iris
"may pull the community dialect" is kept as history: 2.1.0 pulls only the official driver. The two Consequences about 1.9.2 are
resolved in dbt-iris 2.x for the tracks run: GAP-021 (a `view` model is now a view, so catalog v8 creates `stg_active_patient` as
a view) and GAP-022 (the driver is a declared dependency, not a vendored copy). The environment stays separate, for dbt-core's own
pins rather than for a file collision.
