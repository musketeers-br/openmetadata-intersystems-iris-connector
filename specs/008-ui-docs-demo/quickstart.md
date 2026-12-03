# Quickstart: UI help, docs, TLS and demo

## Q1 — Checks (no server)

```bash
pytest fixtures/iris/test_help_panel.py fixtures/iris/test_docs_links.py -q
```

```bash
make docs-check
```

Expected: both pass. Removing a `$$section` from `Iris.md`, or a link from the docs, makes the matching test
fail with its name.

## Q2 — TLS unit tests

```bash
cd .om/ingestion && ../env/bin/python -m pytest tests/unit/topology/database/test_iris_tls.py -q
```

## Q3 — TLS (`latest-em`)

```bash
make test-cell TAG=latest-em LOGIN=reader
```

Expected: `test_tls.py` passes the right-CA, wrong-CA, wrong-host and client-certificate cases. TLS is
optional on the cell's IRIS, so the other tests still pass.

By hand, on the demo with TLS required:

```bash
make demo-up && make demo-seed && make demo-tls
```

In the UI, paste `demo/tls/out/ca.pem` into SSL CA and run Test connection: every step passes. Run the
metadata agent: it succeeds. Clear the CA: Test connection fails on the connect step, with the TLS hint.
Search the logs for `BEGIN CERTIFICATE` and `BEGIN PRIVATE KEY`: nothing. Record the run in research R4.

## Q4 — The demo, timed

On a machine without the developer stack running, follow `demo/README.md` from `make demo-up`. The timer
starts at that command. Expected: an ingested, profiled service with dbt lineage in about 30 minutes or less.
Then `make demo-down`, and `docker ps -a` and `docker volume ls` show nothing named `iris-demo`.

## Q5 — Help panel in the UI

With the images from `make om-image`, open Settings → Services → Databases → Add → IRIS. Focus each field:
its section shows.
