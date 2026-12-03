#!/usr/bin/env bash
# Keep the type table of docs/connector/iris/index.md equal to render_markdown_table() (ADR-0006).
# Usage: scripts/docs-types.sh render|check   (render rewrites the table; check exits 1 when it differs)
# Needs .om/env (make om-import). Spec 008, research R6.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PAGE="$ROOT/docs/connector/iris/index.md"
PY="$ROOT/.om/env/bin/python"
MODE="${1:-}"
[[ "$MODE" == render || "$MODE" == check ]] || { echo "usage: docs-types.sh render|check" >&2; exit 2; }
[ -x "$PY" ] || { echo "docs-types: no .om/env: run make om-import first" >&2; exit 2; }

"$PY" -W ignore - "$MODE" "$PAGE" <<'PY'
import sys
from pathlib import Path

from metadata.ingestion.source.database.iris.types import render_markdown_table

mode, page = sys.argv[1], Path(sys.argv[2])
start, end = "<!-- iris-types:start -->", "<!-- iris-types:end -->"
text = page.read_text()
if start not in text or end not in text:
    sys.exit(f"docs-types: the markers {start} and {end} are missing in {page}")
head, rest = text.split(start, 1)
_, tail = rest.split(end, 1)
new = f"{head}{start}\n{render_markdown_table()}\n{end}{tail}"
if mode == "render":
    page.write_text(new)
    print("docs-types: table rendered")
elif new != text:
    sys.exit("docs-types: the type table is out of date; run make docs-types")
else:
    print("docs-types: table up to date")
PY
