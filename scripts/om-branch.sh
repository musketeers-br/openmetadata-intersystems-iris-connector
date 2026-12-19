#!/usr/bin/env bash
# Build the upstream pull-request branch from overlay/ and patches/ on an OpenMetadata base, then check it.
# The interface is specs/009-release-upstream/contracts/om-branch.md: inputs, outputs, exit codes and checks.
# It never pushes and never opens a pull request. It never changes .om/ (it may copy .om's node_modules).
#
#   make om-branch [OM_BASE=<tag|branch|full commit>] [OM_BRANCH_DIR=.om-upstream] [OM_BRANCH_NAME=...]
#
# Exit codes: 0 built and checked; 1 a tool is missing; 2 an edit does not apply to the base; 3 the base cannot be
# fetched or resolved; 4 a check failed (the branch is kept); 5 uncommitted changes in overlay/, patches/ or
# patches-upstream/; 6 not enough free disk.
#
# It runs on bash 3.2, macOS's /bin/bash: no mapfile, no associative arrays, and an array that may be empty is
# expanded as ${a[@]+"${a[@]}"}, because bash before 4.4 calls "${a[@]}" of an empty array unbound under set -u.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

BASE_INPUT="${OM_BASE:-main}"
DIR="${OM_BRANCH_DIR:-.om-upstream}"
BRANCH="${OM_BRANCH_NAME:-feature/iris-connector}"
MIN_FREE_GB="${OM_BRANCH_MIN_FREE_GB:-5}"
REPO_URL="${OM_REPO_URL:-https://github.com/open-metadata/OpenMetadata.git}"
RAW_URL="${OM_RAW_URL:-https://raw.githubusercontent.com/open-metadata/OpenMetadata}"
MAVEN_IMAGE="${OM_MAVEN_IMAGE:-maven:3.9-eclipse-temurin-21}"
PIN_TAG="$(tr -d '[:space:]' < openmetadata.version)-release"
BUILD="om-branch-build"
UI="openmetadata-ui/src/main/resources/ui"
GEN_DIRS=("$UI/src/generated" "$UI/src/jsons" "$UI/public/jsons")
MESSAGE="Add the InterSystems IRIS database connector"
STARTED="$(date +%s)"

say() { printf 'om-branch: %s\n' "$*"; }
die() { local code="$1"; shift; printf 'om-branch: %s\n' "$*" >&2; exit "$code"; }
rel() { case "$1" in "$ROOT"/*) printf '%s' "${1#"$ROOT"/}" ;; "$ROOT") printf '.' ;; *) printf '%s' "$1" ;; esac; }
gb() { awk -v kb="$1" 'BEGIN { printf "%.1f", kb / 1048576 }'; }
size_kb() { du -sk "$1" 2>/dev/null | awk '{ print $1 }'; }
# lines NAME: read standard input into the array NAME, one element per line (mapfile -t, which bash 3.2 lacks).
lines() {
  local _line
  eval "$1=()"
  while IFS= read -r _line || [ -n "$_line" ]; do eval "$1+=(\"\$_line\")"; done
}

# --- inputs ------------------------------------------------------------------------------------------------------
for tool in git uv docker python3 curl tar awk; do
  command -v "$tool" >/dev/null 2>&1 || die 1 "a tool is missing: $tool"
done
docker info >/dev/null 2>&1 || die 1 "a tool is missing: docker is not running"
# scripts/om_branch.py reads uv.lock with tomllib (Python 3.11), and the checks' environment is built on this python3.
# macOS's own python3 is 3.9.
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null \
  || die 1 "a tool is missing: python3 3.11 or newer (found $(python3 --version 2>&1))"
[[ "$MIN_FREE_GB" =~ ^[0-9]+$ ]] || die 1 "OM_BRANCH_MIN_FREE_GB must be a whole number of GB, not '$MIN_FREE_GB'"
AUTHOR_NAME="$(git config user.name || true)"
AUTHOR_EMAIL="$(git config user.email || true)"
[ -n "$AUTHOR_NAME" ] && [ -n "$AUTHOR_EMAIL" ] || die 1 "git user.name and user.email must be set (they author the commit)"

DIRTY="$(git status --porcelain --untracked-files=all -- overlay patches patches-upstream)"
[ -z "$DIRTY" ] || die 5 "uncommitted changes in overlay/, patches/ or patches-upstream/ (the branch must match a commit):
$DIRTY"
REPO_COMMIT="$(git rev-parse HEAD)"

case "$DIR" in /*) ABS="$DIR" ;; *) ABS="$ROOT/$DIR" ;; esac
CHECKED="$ABS"
while [ ! -d "$CHECKED" ]; do CHECKED="$(dirname "$CHECKED")"; done
FREE_KB="$(df -Pk "$CHECKED" | awk 'NR == 2 { print $4 }')"
if [ "$FREE_KB" -lt $((MIN_FREE_GB * 1048576)) ]; then
  die 6 "not enough free disk for $(rel "$ABS"): $(gb "$FREE_KB") GB free on the filesystem of $(rel "$CHECKED"), ${MIN_FREE_GB} GB required (OM_BRANCH_MIN_FREE_GB)"
fi

# --- base --------------------------------------------------------------------------------------------------------
G() { git -C "$ABS" "$@"; }
mkdir -p "$ABS"
if [ ! -d "$ABS/.git" ]; then G init -q && G remote add origin "$REPO_URL"; fi
G remote set-url origin "$REPO_URL"
printf '%s\n' '/om-branch-report.md' '/.om-branch/' > "$ABS/.git/info/exclude"
LOGS="$ABS/.om-branch/logs"
mkdir -p "$LOGS" && rm -f "$LOGS"/*.log

if [[ "$BASE_INPUT" =~ ^[0-9a-f]{40}$ ]]; then
  WANT="$BASE_INPUT"
else
  WANT="$(G ls-remote origin "refs/heads/$BASE_INPUT" "refs/tags/$BASE_INPUT" 2>"$LOGS/resolve.log" | awk 'NR == 1 { print $2 }')"
  [ -n "$WANT" ] || die 3 "the base cannot be resolved: $BASE_INPUT"
fi
say "fetching the base $BASE_INPUT (shallow) ..."
G fetch -q --depth 1 --no-tags origin "$WANT" 2>"$LOGS/fetch.log" || die 3 "the base cannot be fetched: $BASE_INPUT"
BASE="$(G rev-parse 'FETCH_HEAD^{commit}')" || die 3 "the base cannot be resolved: $BASE_INPUT"
BASE_DATE="$(G log -1 --format=%cI "$BASE")"
say "base $BASE ($BASE_DATE)"

reset_to_base() { G checkout -q -f -B "$BUILD" "$BASE" && G clean -q -fd; }
reset_to_base || die 3 "the base cannot be checked out: $BASE_INPUT"

# Node from the base's .nvmrc, as OpenMetadata's CI uses it for the generated files.
NVMRC="$(tr -d '[:space:]v' < "$ABS/$UI/.nvmrc" 2>/dev/null || true)"
NODE_IMAGE="node:${NVMRC:-22}-bookworm"
if ! docker image inspect "$NODE_IMAGE" >/dev/null 2>&1 && ! docker pull -q "$NODE_IMAGE" >/dev/null 2>&1; then
  NODE_IMAGE="node:22-bookworm"
fi
# Reuse .om's node_modules only when the UI lock files are byte-equal.
if [ ! -d "$ABS/$UI/node_modules" ] && [ -d "$ROOT/.om/$UI/node_modules" ] \
  && cmp -s "$ROOT/.om/$UI/yarn.lock" "$ABS/$UI/yarn.lock"; then
  cp -a "$ROOT/.om/$UI/node_modules" "$ABS/$UI/node_modules"
fi
codegen() { OM_DIR="$ABS" OM_NODE_IMAGE="$NODE_IMAGE" "$ROOT/scripts/om-ui-codegen.sh" >"$LOGS/$1.log" 2>&1; }

# The tree of the base plus whatever the work tree holds in the generated directories, built in a scratch index.
gen_tree() {
  local index="$ABS/.om-branch/gen-index"
  rm -f "$index"
  GIT_INDEX_FILE="$index" git -C "$ABS" read-tree "$BASE" \
    && GIT_INDEX_FILE="$index" git -C "$ABS" add -A -- "${GEN_DIRS[@]}" \
    && GIT_INDEX_FILE="$index" git -C "$ABS" write-tree
}

# Check 3, first half: our tools regenerate the base's UI files. When the base's own committed files are stale (a
# change merged upstream without regenerating them), that is upstream's drift, not ours: it is reported as a NOTICE
# with every file, and the branch carries only the difference our schema makes (the branch's regeneration minus the
# base's own regeneration), so the diff holds none of the drift.
say "regenerating the UI files on the untouched base ($NODE_IMAGE) ..."
GEN_BASE="PASS"
BASE_REGEN=""
if codegen codegen-base; then
  STALE="$(G status --porcelain -- "${GEN_DIRS[@]}")"
  if [ -n "$STALE" ]; then
    BASE_REGEN="$(gen_tree)" || BASE_REGEN=""
    if [ -n "$BASE_REGEN" ]; then
      GEN_BASE="NOTICE: the base's own committed generated files are stale: regenerating on the untouched base changes $(printf '%s\n' "$STALE" | awk 'END { print NR }') file(s), none from this connector; they are left out of the branch (every file):
$STALE"
    else
      GEN_BASE="FAIL: the base's stale generated files could not be recorded"
    fi
  fi
else
  GEN_BASE="FAIL: the code generation failed on the base (log .om-branch/logs/codegen-base.log)"
fi
reset_to_base || die 3 "the base cannot be checked out again: $BASE_INPUT"

# --- edits -------------------------------------------------------------------------------------------------------
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
SOURCES=(overlay patches scripts/om-export-always scripts/om-demo-only-patches)
git cat-file -e "$REPO_COMMIT:patches-upstream" 2>/dev/null && SOURCES+=(patches-upstream)
git archive "$REPO_COMMIT" "${SOURCES[@]}" | tar -x -C "$TMP" || die 1 "cannot read overlay/ and patches/ from $REPO_COMMIT"
lines ALWAYS < <(grep -vE '^[[:space:]]*(#|$)' "$TMP/scripts/om-export-always")

fail_edit() {
  G checkout -q -f --detach "$BASE" && G branch -q -D "$BUILD" 2>/dev/null
  G clean -q -fd
  die 2 "an edit does not apply to the base: $1 (patch $2)"
}

EXPECTED="$ABS/.om-branch/expected-paths.txt"
: > "$EXPECTED"
NOTES=()
while IFS= read -r -d '' file; do
  path="${file#./}"
  if printf '%s\n' ${ALWAYS[@]+"${ALWAYS[@]}"} | grep -qxF "$path"; then
    # A reference copy (scripts/om-export-always), never an edit of the upstream file.
    cmp -s "$TMP/overlay/$path" "$ABS/$path" && NOTES+=("\`$path\`: not copied (reference copy); same as the base's") \
      || NOTES+=("\`$path\`: not copied (reference copy); **differs from the base's**")
    continue
  fi
  G cat-file -e "$BASE:$path" 2>/dev/null && NOTES+=("\`$path\`: an overlay file that already exists at the base")
  mkdir -p "$ABS/$(dirname "$path")" && cp "$TMP/overlay/$path" "$ABS/$path"
  printf '%s\n' "$path" >> "$EXPECTED"
done < <(cd "$TMP/overlay" && find . -type f -print0 | sort -z)

PATCHED=()
APPLIED=()
for patch in "$TMP"/patches/*.patch; do
  name="$(basename "$patch")"
  target="$(sed -n 's#^diff --git a/\(.*\) b/.*#\1#p' "$patch" | head -1)"
  [ -n "$target" ] || fail_edit "(unknown file)" "$name"
  if grep -qxF "$name" "$TMP/scripts/om-demo-only-patches"; then
    APPLIED+=("\`$name\`: not applied; it is demo only (\`scripts/om-demo-only-patches\`)")
    continue
  fi
  if [ "$target" = "ingestion/uv.lock" ]; then
    APPLIED+=("\`$name\`: not applied; \`ingestion/uv.lock\` is regenerated with \`uv lock\`")
    continue
  fi
  if [ -f "$TMP/patches-upstream/$name" ]; then
    G apply --whitespace=nowarn "$TMP/patches-upstream/$name" 2>>"$LOGS/apply.log" || fail_edit "$target" "patches-upstream/$name"
    APPLIED+=("\`$name\`: the reviewed copy in \`patches-upstream/\`")
  elif G apply --check --whitespace=nowarn "$patch" 2>/dev/null; then
    G apply --whitespace=nowarn "$patch" || fail_edit "$target" "$name"
    APPLIED+=("\`$name\`: applied as is")
  else
    # Three-way merge against the pinned version's file, so context that moved upstream does not break the edit.
    pre="$(sed -n 's/^index \([0-9a-f]*\)\.\..*/\1/p' "$patch" | head -1)"
    full="$(curl -fsSL "$RAW_URL/$PIN_TAG/$target" 2>>"$LOGS/apply.log" | G hash-object -w --stdin)"
    [ -n "$pre" ] && [[ "$full" == "$pre"* ]] || fail_edit "$target" "$name"
    G apply --3way --whitespace=nowarn "$patch" >>"$LOGS/apply.log" 2>&1 || fail_edit "$target" "$name"
    APPLIED+=("\`$name\`: applied with a three-way merge")
  fi
  PATCHED+=("$target")
  printf '%s\n' "$target" >> "$EXPECTED"
done
printf '%s\n' "ingestion/uv.lock" >> "$EXPECTED"

# OpenMetadata's Python tooling (scripts/python_tools.py) wants its pinned uv. Without one on PATH it builds one with
# `python3 -m venv`, which needs ensurepip (python3-venv on Debian and Ubuntu). The pinned uv is installed once in the
# work directory and handed over through OM_UV_EXECUTABLE, so neither the host Python nor the user's own uv matters.
UV_PIN="$(sed -n 's/^required-version *= *"==\([^"]*\)" *$/\1/p' "$ABS/ingestion/pyproject.toml" | head -1)"
UV_BIN="$(command -v uv)"
if [ -n "$UV_PIN" ] && [ "$(uv --version | awk '{ print $2 }')" != "$UV_PIN" ]; then
  UV_HOME="$ABS/.om-branch/uv-$UV_PIN"
  [ -x "$UV_HOME/bin/uv" ] || { uv venv -q "$UV_HOME" && uv pip install -q --python "$UV_HOME/bin/python" "uv==$UV_PIN"; } \
    >"$LOGS/uv-pin.log" 2>&1 || die 1 "cannot install the pinned uv $UV_PIN (log .om-branch/logs/uv-pin.log)"
  UV_BIN="$UV_HOME/bin/uv"
fi
export OM_UV_EXECUTABLE="$UV_BIN"
# OpenMetadata generates its Python models with the ANTLR CLI (`antlr4` on PATH, the version its Makefile pins); this
# repository's wrapper runs the pinned jar in Docker, as `make om-import` does.
export PATH="$ROOT/scripts:$PATH"
say "regenerating ingestion/uv.lock with uv ${UV_PIN:-(unpinned)} ..."
(cd "$ABS/ingestion" && "$UV_BIN" lock -q) >"$LOGS/uv-lock.log" 2>&1 \
  || fail_edit "ingestion/uv.lock" "ingestion__uv.lock.patch (uv lock failed; log .om-branch/logs/uv-lock.log)"

say "regenerating the UI files with the connector's schema ..."
codegen codegen-branch || die 4 "check 3 (generated files) failed: the code generation failed with our edits; the work tree is left on $BUILD in $(rel "$ABS"); log .om-branch/logs/codegen-branch.log"
if [ -n "$BASE_REGEN" ]; then
  # Keep from the branch's regeneration only what it changes relative to the base's own regeneration.
  BRANCH_REGEN="$(gen_tree)" || die 4 "check 3 (generated files) failed: the branch's generated files cannot be recorded"
  MERGE_OUT="$(git -C "$ABS" merge-tree --write-tree --merge-base="$BASE_REGEN" "$BASE" "$BRANCH_REGEN" 2>"$LOGS/gen-merge.log")" \
    || die 4 "check 3 (generated files) failed: the base's stale generated files overlap the connector's changes and cannot be separated; log .om-branch/logs/gen-merge.log"
  MERGED="$(printf '%s\n' "$MERGE_OUT" | head -1)"
  G checkout -q -f "$BASE" -- "${GEN_DIRS[@]}" && G clean -q -fd -- "${GEN_DIRS[@]}" \
    && G checkout -q "$MERGED" -- "${GEN_DIRS[@]}" \
    || die 4 "check 3 (generated files) failed: the merged generated files cannot be written"
  while IFS= read -r gone; do [ -z "$gone" ] || G rm -q -f -- "$gone"; done < <(G diff --name-only --diff-filter=D "$BASE" "$MERGED" -- "${GEN_DIRS[@]}")
fi

# --- commit ------------------------------------------------------------------------------------------------------
lines COMMIT_PATHS < "$EXPECTED"
G add -A -- "${COMMIT_PATHS[@]}" "${GEN_DIRS[@]}" || die 4 "check 1 (contents) failed: cannot stage the branch's files"
LEFT="$(G status --porcelain --untracked-files=all | grep -v '^[MADR] ' || true)"
G -c user.name="$AUTHOR_NAME" -c user.email="$AUTHOR_EMAIL" commit -q -m "$MESSAGE" \
  || die 4 "check 1 (contents) failed: the commit could not be made"
COMMIT="$(G rev-parse HEAD)"
TREE="$(G rev-parse 'HEAD^{tree}')"
say "commit ${COMMIT:0:12}, tree $TREE"

# --- checks ------------------------------------------------------------------------------------------------------
# Indexed by check number (1 to 7).
RESULT=()
DETAIL=()
record() { RESULT[$1]="$2"; DETAIL[$1]="$3"; }
helper() { python3 "$ROOT/scripts/om_branch.py" "$@"; }

out="$(helper contents "$ABS" "$BASE" "$EXPECTED" 2>&1)"; rc=$?
[ -z "$LEFT" ] || { rc=1; out="$out
- left in the work tree, not committed:
$(printf '%s\n' "$LEFT" | sed 's/^/  /')"; }
record 1 "$([ $rc = 0 ] && echo PASS || echo FAIL)" "$(printf '%s\n' "$out" | tail -n +2)"

say "check 2: formats (Python, Java, UI) ..."
py_rc=0; java_rc=0; ui_rc=0
(cd "$ABS/ingestion" && make py_format_check) >"$LOGS/py-format.log" 2>&1 || py_rc=1
PY_NOTE=""
# `make py_format_check` is `ruff check`, then the logging-debt guard (check_ruff_suppressions.py), then `ruff format
# --check`, and it stops at the first failure. The guard can be red on the base itself (its baseline goes stale as main
# moves). When ruff check passed and the only failure is the guard, the guard is judged against the untouched base: the
# branch must add no finding (findings compared by file and message, not by line), and `ruff format --check` then runs on
# the Python files the branch adds or changes, which the stopped session never reached.
if [ "$py_rc" = 1 ] && grep -q "All checks passed!" "$LOGS/py-format.log" \
  && grep -q "^ingestion/.*: G004 " "$LOGS/py-format.log"; then
  STYLE_BIN="$ABS/ingestion/.nox/style/bin"
  BASE_WT="$ABS/.om-branch/base-worktree"
  G worktree remove --force "$BASE_WT" >/dev/null 2>&1; rm -rf "$BASE_WT"
  norm() { sed -n 's/^\(ingestion\/[^:]*\):[0-9]*: \(.*\)$/\1: \2/p' | sort; }
  if G worktree add -q --detach "$BASE_WT" "$BASE" >>"$LOGS/py-guard.log" 2>&1 \
    && (cd "$BASE_WT/ingestion" && "$STYLE_BIN/python" scripts/check_ruff_suppressions.py --check) >"$LOGS/py-guard-base.log" 2>&1; [ -s "$LOGS/py-guard-base.log" ]; then
    norm <"$LOGS/py-guard-base.log" >"$LOGS/py-guard-base.txt"
    norm <"$LOGS/py-format.log" >"$LOGS/py-guard-branch.txt"
    comm -13 "$LOGS/py-guard-base.txt" "$LOGS/py-guard-branch.txt" >"$LOGS/py-guard-new.txt"
    PY_FILES="$(G diff --name-only --diff-filter=AM "$BASE" HEAD -- 'ingestion/*.py')"
    fmt_rc=0
    if [ -n "$PY_FILES" ]; then
      (cd "$ABS" && printf '%s\n' "$PY_FILES" | xargs "$STYLE_BIN/ruff" format --check --config ingestion/pyproject.toml) >"$LOGS/py-format-files.log" 2>&1 || fmt_rc=1
    fi
    if [ ! -s "$LOGS/py-guard-new.txt" ] && [ "$fmt_rc" = 0 ]; then
      py_rc=0
      PY_NOTE=" (the logging-debt guard is red on the base too: $(wc -l <"$LOGS/py-guard-base.txt" | tr -d ' ') findings on the base, $(wc -l <"$LOGS/py-guard-branch.txt" | tr -d ' ') on the branch, none added by the branch; \`ruff format --check\` on the branch's Python files passes)"
    else
      PY_NOTE=" (the guard finds $(wc -l <"$LOGS/py-guard-new.txt" | tr -d ' ') finding(s) the base does not have, or \`ruff format --check\` fails: logs \`py-guard-new.txt\`, \`py-format-files.log\`)"
    fi
    G worktree remove --force "$BASE_WT" >/dev/null 2>&1; rm -rf "$BASE_WT"
  fi
fi
docker run --rm -v "$ABS:/om" -v om-iris-m2:/root/.m2 -w /om "$MAVEN_IMAGE" bash -c '
  git config --global --add safe.directory /om
  mvn -B -ntp spotless:check -pl openmetadata-service; rc=$?
  owner="$(stat -c %u:%g /om)"
  [ "${owner%:*}" = 0 ] || find /om -path /om/openmetadata-ui -prune -o ! -user "${owner%:*}" -exec chown -h "$owner" {} + 2>/dev/null
  exit $rc' >"$LOGS/java-format.log" 2>&1 || java_rc=1
UI_FILES=()
for target in ${PATCHED[@]+"${PATCHED[@]}"}; do
  case "$target" in "$UI"/*.ts | "$UI"/*.tsx) UI_FILES+=("${target#"$UI"/}") ;; esac
done
docker run --rm -e HOST_IDS="$(id -u):$(id -g)" -v "$ABS:/om" -w "/om/$UI" "$NODE_IMAGE" bash -c '
  rc=0
  command -v yarn >/dev/null || npm install -g --silent yarn@1.22.22
  yarn lint:base "$@" || rc=1
  yarn pretty:base --check "$@" || rc=1
  yarn license-header-check || rc=1
  find . -path ./node_modules -prune -o -user 0 -exec chown -h "$HOST_IDS" {} + 2>/dev/null
  exit $rc' ui-checks ${UI_FILES[@]+"${UI_FILES[@]}"} >"$LOGS/ui-format.log" 2>&1 || ui_rc=1
status() { [ "$1" = 0 ] && echo PASS || echo FAIL; }
record 2 "$([ $((py_rc + java_rc + ui_rc)) = 0 ] && echo PASS || echo FAIL)" \
  "- Python (\`make py_format_check\`): $(status $py_rc)$PY_NOTE (log \`.om-branch/logs/py-format.log\`)
- Java (\`spotless:check\`, openmetadata-service): $(status $java_rc) (log \`.om-branch/logs/java-format.log\`)
- UI (\`lint:base\`, \`pretty:base --check\` on ${#UI_FILES[@]} file(s), \`license-header-check\`): $(status $ui_rc) (log \`.om-branch/logs/ui-format.log\`)"

out="$(helper driver "$ABS" "$BASE" 2>&1)"; rc=$?
record 4 "$(status $rc)" "$(printf '%s\n' "$out" | tail -n +2)"
out="$(helper headers "$ABS" "$BASE" 2>&1)"; rc=$?
record 5 "$(status $rc)" "$(printf '%s\n' "$out" | tail -n +2)"

# Checks 3 (second half), 6 and 7 need the Python models and an environment. The models come from OpenMetadata's own
# generator. The environment is synced from the branch's uv.lock with what the connector needs: the test and typing
# groups and the iris extra. OpenMetadata's test-classification profile also takes the `all` extra, whose native
# drivers build only with the system libraries its CI runners carry, and several GB of disk.
PYV="$(python3 -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')"
ENV_DIR="$ABS/.om-branch/env"
say "generating the Python models with OpenMetadata's generator ..."
(cd "$ABS" && make generate ARGS=--python-only) >"$LOGS/generate.log" 2>&1; gen_rc=$?
say "installing the connector's environment from the branch's uv.lock (the first run downloads it) ..."
env_rc=1
# A second attempt rides over a registry blip, as OpenMetadata's CI does for its UI install.
for attempt in 1 2; do
  [ $gen_rc = 0 ] || break
  (cd "$ABS/ingestion" && UV_PROJECT_ENVIRONMENT="$ENV_DIR" "$UV_BIN" sync --locked --python "$(command -v python3)" \
    --group test --group typing --extra iris) >"$LOGS/environment.log" 2>&1 && { env_rc=0; break; }
done
# The first error line of a failed step, for the report, with the work directory and the home folder written as
# `.` and `~` (the report holds relative paths only).
first_error() { grep -m1 -iE 'error|failed' "$1" | sed "s#$ABS#.#g; s#$HOME#~#g" | cut -c1-200; }
if [ $gen_rc != 0 ]; then
  ENV_NOTE="not run: the model generation failed: \`$(first_error "$LOGS/generate.log")\` (log \`.om-branch/logs/generate.log\`)"
else
  ENV_NOTE="not run: the environment install failed twice: \`$(first_error "$LOGS/environment.log")\` (log \`.om-branch/logs/environment.log\`)"
fi

# Check 3, second half: the generated UI files are committed, and the Python models (generated, not tracked) match
# the branch's schemas, by OpenMetadata's own freshness check.
gen_left="$(G status --porcelain -- "${GEN_DIRS[@]}")"
GEN_PY="$ABS/ingestion/.nox/generation/bin/python"
models_rc=1
if [ $env_rc = 0 ] && [ -x "$GEN_PY" ]; then
  { (cd "$ABS" && "$GEN_PY" scripts/check_generated_models.py --check) \
    && "$ENV_DIR/bin/python" -c 'from metadata.generated.schema.entity.services.connections.database.irisConnection import IrisConnection'
  } >"$LOGS/models-check.log" 2>&1 && models_rc=0
  models_line="$(status $models_rc) (log \`.om-branch/logs/models-check.log\`)"
else
  models_line="FAIL, $ENV_NOTE"
fi
gen_detail="- the untouched base regenerates to its committed UI files: ${GEN_BASE%%:*}"
[ "$GEN_BASE" = PASS ] || gen_detail="$gen_detail
$(printf '%s\n' "${GEN_BASE#*: }" | sed 's/^/  /')"
[ "${GEN_BASE%%:*}" != NOTICE ] || gen_detail="$gen_detail
  (a notice, not a failure: the drift belongs to the base)"
gen_detail="$gen_detail
- the branch's generated UI files are the regeneration of its schemas (less the base's own drift), committed: $([ -z "$gen_left" ] && echo PASS || echo FAIL)
- the Python models match the branch's schemas (\`scripts/check_generated_models.py --check\`) and include the IRIS connection: $models_line"
record 3 "$([ "${GEN_BASE%%:*}" != FAIL ] && [ -z "$gen_left" ] && [ $models_rc = 0 ] && echo PASS || echo FAIL)" "$gen_detail"

ENV_TEXT="the environment synced from the branch's \`uv.lock\` (groups \`test\` and \`typing\`, extra \`iris\`, Python $PYV)"
say "check 6: the connector's unit tests ..."
if [ $env_rc = 0 ]; then
  (cd "$ABS/ingestion" && "$ENV_DIR/bin/python" -m pytest -c pyproject.toml -o testpaths=tests/unit/ -p no:cacheprovider \
    -n 4 --dist loadfile --timeout=300 --timeout-method=signal tests/unit/topology/database/test_iris*.py) \
    >"$LOGS/unit-tests.log" 2>&1; rc=$?
  summary="$(grep -E '^=+ .*(passed|failed|error)' "$LOGS/unit-tests.log" | tail -1 | tr -d '=' | sed 's/^ *//; s/ *$//')"
  summary="${summary:-no summary} (log \`.om-branch/logs/unit-tests.log\`)"
else
  rc=1; summary="$ENV_NOTE"
fi
record 6 "$(status $rc)" "- pytest with OpenMetadata's settings on \`tests/unit/topology/database/test_iris*.py\`, in $ENV_TEXT: $summary"

say "check 7: basedpyright on the connector's sources ..."
lines PY_SOURCES < <(G diff --name-only --diff-filter=AM "$BASE" HEAD -- 'ingestion/src/*.py' | sed 's#^ingestion/##')
if [ ${#PY_SOURCES[@]} = 0 ]; then
  rc=0; summary="no Python source file added or changed"
elif [ $env_rc = 0 ]; then
  (cd "$ABS/ingestion" && "$ENV_DIR/bin/basedpyright" -p pyproject.toml --pythonpath "$ENV_DIR/bin/python" \
    --baselinefile .basedpyright/baseline.json --baselinemode=discard "${PY_SOURCES[@]}") >"$LOGS/static-check.log" 2>&1; rc=$?
  summary="$(grep -E '[0-9]+ errors?' "$LOGS/static-check.log" | tail -1)"
  summary="${summary:-no summary} (log \`.om-branch/logs/static-check.log\`)"
else
  rc=1; summary="$ENV_NOTE"
fi
record 7 "$(status $rc)" "- basedpyright $("$ENV_DIR/bin/basedpyright" --version 2>/dev/null | awk 'NR == 1 { print $2 }') with OpenMetadata's configuration and baseline (a new error fails), on the ${#PY_SOURCES[@]} Python source file(s) the branch adds or changes, in $ENV_TEXT: $summary"

# --- branch and report -------------------------------------------------------------------------------------------
G branch -q -f "$BRANCH" "$COMMIT" && G checkout -q "$BRANCH" && G branch -q -D "$BUILD"
NAMES=([1]="Diff paths equal the contents table" [2]="Formats: Python, Java, UI"
  [3]="Generated files are current" [4]="The driver enters only through the iris plugin entry; no core dependency changed"
  [5]="Licence headers on added Python files" [6]="The connector's unit tests pass"
  [7]="Static check (basedpyright) on the connector's sources")
FAILED=()
for id in 1 2 3 4 5 6 7; do [ "${RESULT[$id]}" = PASS ] || FAILED+=("$id"); done
lines ADDED < <(G diff --no-renames --name-only --diff-filter=A "$BASE" HEAD)
lines EDITED < <(G diff --no-renames --name-only --diff-filter=MD "$BASE" HEAD)
not_generated() { grep -vE "^$UI/(src/generated|src/jsons|public/jsons)/" || true; }
REPORT="$ABS/om-branch-report.md"
{
  echo "# om-branch report"
  echo
  echo "| | |"
  echo "|---|---|"
  echo "| Base | \`$BASE\`$([ "$BASE_INPUT" = "$BASE" ] || echo " ($BASE_INPUT)"), committed $BASE_DATE |"
  echo "| This repository | \`$REPO_COMMIT\` |"
  echo "| Branch | \`$BRANCH\`, commit \`$COMMIT\` |"
  echo "| Tree | \`$TREE\` |"
  echo "| Result | $([ ${#FAILED[@]} = 0 ] && echo "every check passed" || echo "failed: check(s) ${FAILED[*]}") |"
  echo "| Node image | \`$NODE_IMAGE\` |"
  echo "| Duration | $(( ($(date +%s) - STARTED) / 60 )) min |"
  echo
  echo "## Files"
  echo
  echo "${#ADDED[@]} added, ${#EDITED[@]} edited or deleted, of which $(printf '%s\n' ${ADDED[@]+"${ADDED[@]}"} ${EDITED[@]+"${EDITED[@]}"} | grep -cE "^$UI/(src/generated|src/jsons|public/jsons)/") are generated UI files."
  echo
  echo "Added (generated UI files left out):"
  echo
  printf '%s\n' ${ADDED[@]+"${ADDED[@]}"} | not_generated | sed 's/.*/- `&`/'
  echo
  echo "Edited (generated UI files left out):"
  echo
  printf '%s\n' ${EDITED[@]+"${EDITED[@]}"} | not_generated | sed 's/.*/- `&`/'
  echo
  echo "## Edits"
  echo
  [ ${#APPLIED[@]} = 0 ] || printf -- '- %s\n' "${APPLIED[@]}"
  [ ${#NOTES[@]} = 0 ] || printf -- '- %s\n' "${NOTES[@]}"
  echo
  echo "## Checks"
  echo
  for id in 1 2 3 4 5 6 7; do
    echo "### $id. ${NAMES[$id]}: ${RESULT[$id]}"
    echo
    printf '%s\n' "${DETAIL[$id]}"
    echo
  done
  echo "## Sizes"
  echo
  echo "| | GB |"
  echo "|---|---|"
  echo "| Work directory | $(gb "$(size_kb "$ABS")") |"
  echo "| Git objects | $(gb "$(size_kb "$ABS/.git")") |"
  echo "| UI \`node_modules\` | $(gb "$(size_kb "$ABS/$UI/node_modules")") |"
  echo "| Python environment (checks 3, 6, 7) | $(gb "$(size_kb "$ENV_DIR")") |"
  echo "| OpenMetadata's tool environments (\`ingestion/.nox\`) | $(gb "$(size_kb "$ABS/ingestion/.nox")") |"
  echo "| Free on the filesystem | $(gb "$(df -Pk "$ABS" | awk 'NR == 2 { print $4 }')") |"
} > "$REPORT"

if [ ${#FAILED[@]} != 0 ]; then
  for id in "${FAILED[@]}"; do
    printf 'om-branch: check %s failed: %s\n%s\n' "$id" "${NAMES[$id]}" "${DETAIL[$id]}" >&2
  done
  die 4 "the branch $BRANCH is kept for inspection in $(rel "$ABS"); report: $(rel "$REPORT")"
fi
say "branch $BRANCH built and checked in $(rel "$ABS"); report: $(rel "$REPORT")"
