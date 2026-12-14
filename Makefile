# Overlay workflow for the IRIS connector (ADR-0014). Targets stay small; logic is in scripts/.
.PHONY: om-import om-export om-check om-image om-ui-codegen docs-types docs-check demo-up demo-seed demo-ingest demo-tls demo-tls-off demo-down

om-import:
	@scripts/om-import.sh

om-export:
	@scripts/om-export.sh

om-check:
	@scripts/om-check.sh

om-image:
	@scripts/om-image.sh

om-ui-codegen:
	@scripts/om-ui-codegen.sh

# --- 008: connector docs ---
docs-types:
	@scripts/docs-types.sh render

docs-check:
	@scripts/docs-types.sh check

# --- 001: test harness ---
# One local cell: make test-cell TAG=latest-cd LOGIN=reader_dict [PORT=11972]. Host port 1972 stays free.
TAG ?= latest-em
LOGIN ?= reader
PORT ?= 11972
FIXTURES_PYTHON ?= $(if $(wildcard .om/env/bin/python),.om/env/bin/python,python3)
.PHONY: om-test-deps iris-up iris-seed iris-down test-cell dbt-artifacts

# make om-import already ends with this; run it by hand only after syncing .om/env some other way.
om-test-deps:
	@scripts/om-test-deps.sh

iris-up:
	@PYTHON=$(FIXTURES_PYTHON) fixtures/iris/start-iris.sh $(TAG) $(PORT) omd-test-iris-$(TAG)

iris-seed:
	@IRIS_HOST=127.0.0.1 IRIS_PORT=$(PORT) $(FIXTURES_PYTHON) fixtures/iris/seed.py

iris-down:
	@docker rm -f omd-test-iris-$(TAG) >/dev/null && echo "removed omd-test-iris-$(TAG)"

test-cell: om-test-deps iris-up iris-seed
	@cd .om/ingestion && IRIS_HOST=127.0.0.1 IRIS_PORT=$(PORT) IRIS_TAG=$(TAG) IRIS_LOGIN=$(LOGIN) \
		../env/bin/python -m pytest tests/integration/iris -m iris -rs

# Spec 007: build the sample dbt project against the fixture IRIS (after make iris-up iris-seed), then make om-export.
dbt-artifacts:
	@IRIS_HOST=127.0.0.1 IRIS_PORT=$(PORT) FIXTURES_PYTHON=$(FIXTURES_PYTHON) fixtures/dbt/build-artifacts.sh

# --- 008: demo (demo/README.md). Project iris-demo, so it never touches a developer stack. ---
IRIS_DEMO_ROOT := $(CURDIR)
DEMO_COMPOSE = IRIS_DEMO_ROOT=$(IRIS_DEMO_ROOT) docker compose -p iris-demo \
	-f .om/docker/docker-compose-quickstart/docker-compose-postgres.yml -f demo/compose.override.yml
DEMO_PORT ?= 11972
WORKFLOW ?= metadata

demo-up:
	@$(DEMO_COMPOSE) up -d --wait --wait-timeout 900

# The seed runs from the host in a plain venv (the connector's own environment is not needed).
# Then a demo-only grant (demo/vector-grant.py): omd_reader may read the compiled class dictionary, for VECTOR columns.
demo-seed:
	@docker exec iris-demo-iris iris session IRIS -U %SYS '##class(Security.Users).UnExpireUserPasswords("*")' >/dev/null
	@[ -x demo/.venv/bin/python ] || { uv venv -q demo/.venv && uv pip install -q --python demo/.venv/bin/python -r fixtures/iris/requirements.txt; }
	@IRIS_HOST=127.0.0.1 IRIS_PORT=$(DEMO_PORT) demo/.venv/bin/python fixtures/iris/seed.py
	@IRIS_HOST=127.0.0.1 IRIS_PORT=$(DEMO_PORT) demo/.venv/bin/python demo/vector-grant.py

# make demo-ingest WORKFLOW=metadata|profiler|dbt: runs demo/workflows/<name>.yaml in the ingestion container.
# The profiler runs with `metadata profile`; metadata and dbt run with `metadata ingest`.
# The workflow files read the token from OM_JWT, which `exec -e` passes on from your shell (demo/README.md, step 5).
demo-ingest:
	@[ -n "$$OM_JWT" ] || { echo "OM_JWT is not set: export the ingestion-bot token first (demo/README.md, step 5)" >&2; exit 1; }
	@$(DEMO_COMPOSE) exec -e OM_JWT ingestion metadata $(if $(filter profiler,$(WORKFLOW)),profile,ingest) -c /demo/workflows/$(WORKFLOW).yaml

# Turn TLS required on the demo IRIS (CA at demo/tls/out/ca.pem), or put it back. Run alone: see demo/tls/enable-tls.py.
demo-tls demo-tls-off:
	@[ -x demo/.venv/bin/python ] || { uv venv -q demo/.venv && uv pip install -q --python demo/.venv/bin/python -r fixtures/iris/requirements.txt; }
	@demo/.venv/bin/python -c 'import cryptography' 2>/dev/null || uv pip install -q --python demo/.venv/bin/python cryptography
	@IRIS_HOST=127.0.0.1 IRIS_PORT=$(DEMO_PORT) demo/.venv/bin/python demo/tls/enable-tls.py $(if $(findstring off,$@),off,on)

demo-down:
	@$(DEMO_COMPOSE) down -v

# --- 009: the upstream pull-request branch (specs/009-release-upstream/contracts/om-branch.md) ---
# make om-branch [OM_BASE=<tag|branch|full commit>] [OM_BRANCH_DIR=.om-upstream] [OM_BRANCH_NAME=feature/iris-connector]
# Builds and checks a local branch in OM_BRANCH_DIR from overlay/ and patches/; never pushes.
.PHONY: om-branch
om-branch:
	@scripts/om-branch.sh
