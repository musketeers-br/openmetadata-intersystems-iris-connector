#!/usr/bin/env bash
# Build the sample dbt project against a fixture IRIS and commit-ready artifacts. Spec 007, research R4/R5; dbt-iris 2.1.0 (spec 014).
# Needs: a fixture IRIS (make iris-up iris-seed), uv. Writes nothing unless every step succeeds.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$ROOT/fixtures/dbt"
OUT="$ROOT/.om/ingestion/tests/integration/iris/data/dbt"
PY="${FIXTURES_PYTHON:-$([ -x "$ROOT/.om/env/bin/python" ] && echo "$ROOT/.om/env/bin/python" || echo python3)}"
export IRIS_HOST="${IRIS_HOST:-127.0.0.1}" IRIS_PORT="${IRIS_PORT:-11972}"

# Guard: dbt only runs against an instance loaded at the catalog this project expects.
last="$("$PY" "$ROOT/fixtures/iris/seed.py" | tail -n 1)"
case "$last" in
  "FIXTURES OK v8"*) ;;
  *) echo "dbt-artifacts: the fixture loader did not end with 'FIXTURES OK v8': $last" >&2; exit 1 ;;
esac

# The venv is rebuilt when its dbt-iris is not the version of requirements.txt (a venv of an older pin must not be reused).
want="$(sed -n 's/^dbt-iris==//p' "$HERE/requirements.txt")"
have="$("$HERE/.venv/bin/python" -c 'import importlib.metadata as m; print(m.version("dbt-iris"))' 2>/dev/null || true)"
if [ ! -x "$HERE/.venv/bin/dbt" ] || [ "$have" != "$want" ]; then
  rm -rf "$HERE/.venv"
  uv venv --python 3.11 -q "$HERE/.venv"
  uv pip install -q --python "$HERE/.venv/bin/python" -r "$HERE/requirements.txt"
fi
export DBT_PROFILES_DIR="$HERE" DBT_SEND_ANONYMOUS_USAGE_STATS=false NO_COLOR=1
DBT=("$HERE/.venv/bin/dbt")
"${DBT[@]}" build --project-dir "$HERE"
SAVED="$(mktemp)"
trap 'rm -f "$SAVED"' EXIT
cp "$HERE/target/run_results.json" "$SAVED"
"${DBT[@]}" docs generate --project-dir "$HERE"

mkdir -p "$OUT"
"$PY" - "$ROOT" "$HERE" "$OUT" "$SAVED" <<'PY'
import pathlib
import sys

root, here, out, saved = sys.argv[1:]
files = {"manifest.json": f"{here}/target/manifest.json", "catalog.json": f"{here}/target/catalog.json", "run_results.json": saved}
for name, src in files.items():
    # Paths under fixtures/dbt become relative to it; any other repository path loses its root.
    text = pathlib.Path(src).read_text().replace(here + "/", "").replace(here, ".").replace(root + "/", "")
    pathlib.Path(out, name).write_text(text)
PY
echo "dbt-artifacts: wrote manifest.json, catalog.json, run_results.json to $OUT"
