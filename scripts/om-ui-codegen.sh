#!/usr/bin/env bash
# Regenerate the UI files OpenMetadata commits for a connection schema, inside a Node container
# (no local yarn or Node): public/jsons/connectionSchemas, src/jsons/ingestionSchemas (parse-schema)
# and src/generated TypeScript (json2ts). Run it after changing a schema in .om/, then 'make om-export'.
# OM_DIR selects another OpenMetadata tree (make om-branch uses its own); the default is .om.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
NODE_IMAGE="${OM_NODE_IMAGE:-node:22-bookworm}"
UI="openmetadata-ui/src/main/resources/ui"
OM_DIR="${OM_DIR:-.om}"
case "$OM_DIR" in /*) OM_ABS="$OM_DIR" ;; *) OM_ABS="$ROOT/$OM_DIR" ;; esac

fail() { echo "om-ui-codegen: $*" >&2; exit 1; }
[ -d "$OM_ABS/.git" ] || fail "$OM_DIR not found; run 'make om-import' first"
docker info >/dev/null 2>&1 || fail "docker is not running"

# node_modules is installed once per lock file: the stamp holds the yarn.lock it was installed from. A tree that
# has node_modules but no stamp keeps it (and gets the stamp), as before. The image's Yarn 1 hands over to the
# Yarn a tree pins in .yarnrc.yml (yarnPath); a pinned Yarn 2+ gets the install flags of OpenMetadata's CI.
docker run --rm -e HOST_IDS="$(id -u):$(id -g)" -v "$OM_ABS:/om" -w /om "$NODE_IMAGE" bash -c '
  set -euo pipefail
  apt-get -qq update && apt-get -qq install -y --no-install-recommends jq >/dev/null
  # Node 25 and later images ship neither Yarn nor corepack; Yarn 1 is enough, it hands over to the pinned Yarn.
  command -v yarn >/dev/null || npm install -g --silent yarn@1.22.22
  UI=openmetadata-ui/src/main/resources/ui
  STAMP="$UI/node_modules/.om-yarn-lock"
  if [ ! -d "$UI/node_modules" ] || { [ -f "$STAMP" ] && ! cmp -s "$UI/yarn.lock" "$STAMP"; }; then
    if [ "$(cd "$UI" && yarn --version | cut -d. -f1)" -ge 2 ]; then
      (cd "$UI" && yarn install --immutable --mode=skip-build)
    else
      (cd "$UI" && yarn install --frozen-lockfile --silent --ignore-scripts)
    fi
  fi
  cp "$UI/yarn.lock" "$STAMP"
  (cd "$UI" && node parseSchemas)
  PATH="/om/$UI/node_modules/.bin:$PATH" ./$UI/json2ts-generate-all.sh -l true
  # apt needs root inside the container; hand the files back to the host user (Linux)
  chown -R "$HOST_IDS" "$UI"
'
echo "om-ui-codegen: done; review 'git -C $OM_DIR status' and run 'make om-export'"
