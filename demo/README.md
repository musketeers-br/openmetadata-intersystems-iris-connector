# IRIS connector demo

A local OpenMetadata with a sample IRIS, to see the connector end to end: the help panel, Test connection,
metadata ingestion, profiling, and dbt lineage. Plan on about 30 minutes from `make demo-up`.

**Every credential below is throwaway.** They belong to this local demo, are fixed in the repository, and
protect nothing. Never reuse them anywhere else, and never put a real password or token in the demo files.

## What you need

| | |
|---|---|
| Docker | Docker Desktop or Engine with **8 GB of memory** for Docker. The demo's containers use about 4 GB while running. |
| Disk | About 13 GB of images (shared with any other OpenMetadata or IRIS image you already have), plus about 150 MB of volumes. |
| Tools | `make`, `git` and [`uv`](https://docs.astral.sh/uv/) (it makes a small Python environment for the seed). |
| Free ports | `18585` and `18586` (OpenMetadata), `8080` (ingestion), `15432` (Postgres), `9200` and `9300` (Elasticsearch), `11972` and `15273` (IRIS). |
| Other stacks | A developer OpenMetadata stack may keep running: the demo is its own Compose project, `iris-demo`, with its own containers, volumes and network (`172.16.241.0/24`). Only the ports above must be free. |

Check the ports before you start:

```bash
lsof -nP -iTCP:18585 -iTCP:18586 -iTCP:8080 -iTCP:15432 -iTCP:9200 -iTCP:9300 -iTCP:11972 -iTCP:15273 -sTCP:LISTEN
```

Expected: no output. If a port is taken, stop what holds it (`docker ps` shows the container), then go on. On WSL with
Docker Desktop, `lsof` does not see the ports Docker publishes: check them with `ss -ltn` and `docker ps` instead.

### One-time: OpenMetadata's sources and the images

`make demo-up` reads OpenMetadata's Compose file from `.om/`, so a fresh clone needs it once, even when the images
are already on your machine:

```bash
make om-import     # fetches OpenMetadata at the pinned version into .om/ and applies the overlay
```

The demo runs the connector in OpenMetadata images built from this repository, so they must exist once:

```bash
docker image ls openmetadata-iris/openmetadata-server openmetadata-iris/openmetadata-ingestion
```

Expected: both with tag `2.1.1-iris`. If they are missing, build them from the repository root, after
`make om-import`. This is slow the first time (the build downloads Maven and UI dependencies and compiles the UI),
so do it before the timed run:

```bash
make om-image      # builds the two images
```

You should see the two images in `docker image ls` afterwards. The IRIS and Elasticsearch images are pulled by
`make demo-up` itself.

## Steps

Run every command from the repository root. Start the timer at step 1.

### 1. Start the stack

```bash
make demo-up
```

It starts five containers and waits until they are healthy. Expect about 3–4 minutes with the images on disk. A
warning that the attribute `version` is obsolete comes from OpenMetadata's Compose file and is harmless.

You should see: `iris-demo-iris`, `iris-demo-postgresql`, `iris-demo-elasticsearch` and
`iris-demo-openmetadata-server` reported `Healthy`, `iris-demo-ingestion` started, and
`iris-demo-execute-migrate-all` `Exited` (it is a one-shot migration, that is normal). `docker ps` lists the
five `iris-demo-*` containers as `Up`.

### 2. Load the sample data

```bash
make demo-seed
```

It creates the sample schemas (`Clinic`, `Billing`, `AI`, `Analytics`, …) and the read-only login the demo
uses. Expect a few seconds, many `PASS` lines and `FIXTURES OK v7`, then a last line
`demo only: omd_reader can read %Dictionary.CompiledProperty (VECTOR columns)`. That grant is the demo's own
(`demo/vector-grant.py`), so that step 6 shows the VECTOR columns with their type; the shared test fixtures leave
it out.

### 3. Sign in to OpenMetadata

Open <http://localhost:18585>. The demo's administrator is the OpenMetadata default:

- user `admin@open-metadata.org`
- password `admin` (throwaway)

You should see the OpenMetadata home page. It is empty: no services yet. The UI follows your browser's language;
the menu names below are the English ones (switch with the language selector at the top, for example `EN`).

### 4. Create the IRIS service, and see the help panel

1. Go to **Settings → Services → Databases → Add New Service**, type `iris` in the connector search, and click
   **InterSystems Iris**. The connection form opens.
2. Name the service `iris_demo` (**Service Name**). The workflow files in this demo use that name.
3. Fill the connection. Click each field and read the panel on the right; it explains the field:
   - **Username**: `omd_reader`
   - **Host and Port**: `iris:1972`. Use this, not `localhost`: Test connection and the agents run inside the
     Docker network, where `iris` is the IRIS container (the superserver port is 1972, not the web port).
   - **Namespace**: `USER` (already filled in)
   - **Password**: `Reader123` (throwaway)

   For Username, Host and Port, and Namespace, the panel opens on the connector's requirements (the grants the
   login needs); scroll the panel down to the field's own section. The header above them ("Reach your
   warehouse") is OpenMetadata's text for every connector, not the connector's
   ([GAP-025](../GAP-REPORT.md#gap-025--the-service-forms-help-panel-shows-warehouse-text-in-the-header-of-the-connection-group-for-every-connector)). Password, and the SSL fields under
   **Advanced Config**, open on their own section.
4. Click **Test Connection**.

   You should see **Establish Connection** pass, then 3 of the 4 capability checks pass (`GetSchemas`,
   `GetTables`, `GetViews`), with a yellow banner "Test connection partially successful". That is expected: the
   fourth check, `GetClassDictionary`, is optional and shows a warning, because the demo login has no grant on
   `%Dictionary.PropertyDefinition`; ingestion works without it. Click **Done**.
5. Click **Next: What to Ingest**. The default filters already exclude the system schemas (`%`,
   `INFORMATION_SCHEMA`, `Ens`). Click **Create & Deploy**.

OpenMetadata creates the service and tries to deploy an AutoPilot agent for it. In this demo the agent does not
deploy, and the service page says "AutoPilot agents encountered an exception". That message is expected: the
demo's ingestion image carries only the `iris` and `dbt` extras, and OpenMetadata's agent runner also needs the PII
extra. The demo does not use the agents: the next steps run the workflows from files, which is also faster to
repeat.

### 5. Get the ingestion-bot token

The workflow files authenticate as OpenMetadata's `ingestion-bot`. Its token is created by your own demo server:

1. In the UI, go to **Settings → Bots** and open **IngestionBot** (its page is `ingestion-bot`).
2. Copy the **token** (use the copy button).
3. Export it in the shell you run `make` from, without writing it in any file:

   ```bash
   read -rs OM_JWT && export OM_JWT
   ```

   Paste the token and press Enter. The workflow files read `${OM_JWT}`, and `make demo-ingest` passes the variable
   to the ingestion container. The token is valid only for this demo server and is gone with it at teardown.

### 6. Ingest the metadata

```bash
make demo-ingest WORKFLOW=metadata
```

You should see the Test connection steps pass (the optional `GetClassDictionary` may log a privilege `ERROR`
line: the demo login has no grant on `%Dictionary.PropertyDefinition`, and ingestion works without it), then a
summary with `Errors: 0` and `Success % 100`. In the UI, open
**Explore → Databases** (or the `iris_demo` service, database `USER`): the six schemas `AI`, `Analytics`,
`Billing`, `Clinic`, `Restricted` and `Types` and their tables are there, with columns and types. System schemas
(`%…`, `INFORMATION_SCHEMA`, `Ens…`) are not. Open `AI.Embedding`: its VECTOR columns show as `vector(double, 3)`,
`vector(int, 4)` and `vector(float, 2)`, cataloged as arrays of their element type (the grant from step 2).

### 7. Profile the data

```bash
make demo-ingest WORKFLOW=profiler
```

The run ends with exit 0 and `Workflow Success %: 98.85`. Its **Profiler** summary shows `Errors: 2`, with `ERROR`
and `WARNING` lines and a table of the failures: they are all for `Clinic.Encounter`'s `Notes`, a text (stream)
column that IRIS cannot aggregate (`SQLCODE -37`,
[GAP-017](../GAP-REPORT.md#gap-017--aggregate-and-scalar-functions-are-not-supported-on-stream-columns)). That
column is skipped and the run goes on. In the UI, open a table such as `Clinic.Patient` and its **Data
Observability** tab: **Table Profile** (row count 60) and **Column Profile** (null and distinct counts, and
quantiles for the numeric columns). The profiler here is limited to 5 threads, because IRIS Community stops giving
licences past 5 sessions.

### 8. Add dbt lineage

```bash
make demo-ingest WORKFLOW=dbt
```

This reads the sample dbt project's results that are committed in the repository
(`overlay/ingestion/tests/integration/iris/data/dbt/`); you do not run dbt. You should see `Errors: 0`.

In the UI, open the table `Analytics.patient_balance` and its **Lineage** tab. You should see edges from
`Clinic.Patient` and `Billing.Patient` into it; `Analytics.stg_active_patient` has its own edges from
`Clinic.Patient` and `Clinic.Encounter`. The models carry descriptions. The dbt tests show as test cases, all
`Success`: one on `patient_balance` and two on `stg_active_patient` (**Data Observability** tab, **Data
Quality**).

If the dbt run says "Unable to find the table", the metadata step (6) did not include the `Analytics` schema, or the
service has a different name than `iris_demo`.

## Optional: TLS on the superserver

The demo can make IRIS require TLS, so you can see the connection's SSL settings working. Run it alone, with no
workflow running (the script changes IRIS settings for the whole process).

```bash
make demo-tls
```

It writes a new self-signed CA to `demo/tls/out/ca.pem` (public certificate only, no key) and turns TLS on as
**required** on the demo IRIS. Plaintext connections are then refused.

1. In the `iris_demo` service connection, **Host Port** stays `iris:1972`.
2. Open the SSL settings, paste the **whole content of `demo/tls/out/ca.pem`** into **SSL CA**, and click
   **Test Connection**: every step passes.
3. Clear **SSL CA** and test again: it fails on the first step, `CheckAccess`, with the hint "The server may require
   TLS: fill in the SSL settings."
4. A CA from somewhere else fails on the same step.

Each `make demo-tls` makes a **new** CA: paste it again if you run it twice. When you are done:

```bash
make demo-tls-off
```

The IRIS settings go back to the image's defaults, and the service connects without TLS again.

The TLS keys and certificates never appear in the logs. You can check:

```bash
docker logs iris-demo-iris 2>&1 | grep -c -E 'BEGIN (CERTIFICATE|PRIVATE KEY)'
```

Expected: `0` (also for `iris-demo-openmetadata-server` and `iris-demo-ingestion`).

## Walkthrough video

<!-- VIDEO-LINK: 3–5 minutes, recorded after the timed dry run (T022, T023). Replace this line with the link. -->

Link: _not recorded yet_.

## Tear down

```bash
make demo-down
```

This removes the five containers, the Compose network and the volumes of the `iris-demo` project, and nothing
else: a developer stack is not touched. Check:

```bash
docker ps -a --filter name=iris-demo
docker volume ls --filter name=iris-demo
docker network ls --filter name=iris-demo
```

Expected: each lists nothing but its header. The token lived only in your shell: close it or run `unset OM_JWT`.

### What stays on disk

`make demo-down` removes the data, not the images (about 13 GB, kept so the next start is fast):

| Image | Size |
|---|---|
| `openmetadata-iris/openmetadata-ingestion:2.1.1-iris` | 5.6 GB |
| `containers.intersystems.com/intersystems/iris-community:2026.1` | 3.9 GB |
| `docker.elastic.co/elasticsearch/elasticsearch:9.3.0` | 1.6 GB |
| `openmetadata-iris/openmetadata-server:2.1.1-iris` | 1.1 GB |
| `docker.getcollate.io/openmetadata/postgresql:2.1.1` | 0.7 GB |

Also on disk: `demo/.venv` (the seed's small environment) and `demo/tls/out/`. To get the space back, remove the
images you no longer need with `docker image rm <image>`; nothing here runs `docker prune` for you.

## Troubleshooting

- **A port is taken**: see the check at the top. `make demo-up` reports which port it cannot bind.
- **Test connection fails on `CheckAccess` with a timeout**: the Host Port must be `iris:1972`, and the IRIS
  container healthy (`docker ps`). If you ran `make demo-tls` and did not paste the CA, the timeout is the
  expected TLS refusal: paste the CA, or run `make demo-tls-off`.
- **`make demo-seed` cannot connect**: IRIS is not ready yet; wait for the container to be `healthy` and retry.
- **A workflow answers 401**: `OM_JWT` is empty or holds a token from another server (for example, a developer
  stack on port 8585). Copy it again from `http://localhost:18585` and export it again.
