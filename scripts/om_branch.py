#!/usr/bin/env python3
"""Checks that `make om-branch` runs on its own result (specs/009-release-upstream/contracts/om-branch.md).

    om_branch.py contents <work dir> <base> <expected paths file>   check 1: diff paths equal the contents table
    om_branch.py driver <work dir> <base>                            check 4: the driver enters only through the iris
                                                                     plugin entry; no core dependency changed
    om_branch.py headers <work dir> <base>                           check 5: licence headers on added Python files

Each prints a short result (first line PASS or FAIL) for the report and exits 0 when the check passes, 1 otherwise.
Standard library only, so it runs before any environment exists.
"""

import re
import subprocess
import sys
import tomllib
from pathlib import Path

UI = "openmetadata-ui/src/main/resources/ui/"
SPEC = "openmetadata-spec/src/main/resources/json/schema/"
SERVICE = "openmetadata-service/src/main/"

# The contents table of the contract, in its order. Each group lists path patterns; every pattern must match at
# least one changed path ("nothing missing"), and every changed path must match a pattern ("nothing extra").
TABLE: list[tuple[str, list[str]]] = [
    ("Connector", [r"ingestion/src/metadata/ingestion/source/database/iris/.+"]),
    ("Tests", [r"ingestion/tests/unit/topology/database/test_iris[^/]*\.py", r"ingestion/tests/integration/iris/.+"]),
    ("Schema", [SPEC + r"entity/services/connections/database/irisConnection\.json",
                SPEC + r"entity/services/databaseService\.json"]),
    ("Test connection", [SERVICE + r"resources/json/data/testConnections/database/iris\.json"]),
    ("Server masking", [SERVICE + r"java/org/openmetadata/service/secrets/converter/ClassConverterFactory\.java"]),
    ("Decision records", [r"docs/decisions/\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md"]),
    ("Packaging", [r"ingestion/setup\.py", r"ingestion/uv\.lock"]),
    ("UI registration", [UI + r"src/utils/DatabaseServicePureUtils\.ts", UI + r"src/utils/EntityUtils\.interface\.ts",
                         UI + r"src/utils/ServiceIconUtils\.ts", UI + r"src/assets/img/service-icon-iris\.svg",
                         UI + r"src/assets/img/service-icon-iris\.LICENSE\.md",
                         UI + r"src/constants/ServiceType\.constant\.ts", UI + r"src/utils/DataAssetServiceUtils\.tsx"]),
    ("UI generated files", [UI + r"(src/generated|src/jsons|public/jsons)/.+"]),
    ("Help panel", [UI + r"public/locales/en-US/Database/Iris\.md"]),
    ("Profiler", [r"ingestion/src/metadata/profiler/orm/registry\.py",
                  r"ingestion/src/metadata/profiler/processor/processor\.py",
                  r"ingestion/src/metadata/profiler/source/database/base/profiler_source\.py",
                  r"ingestion/src/metadata/profiler/source/profiler_source_interface\.py"]),
    ("Data quality", [r"ingestion/src/metadata/data_quality/processor/test_case_runner\.py",
                      r"ingestion/src/metadata/data_quality/runner/base_test_suite_source\.py"]),
]
GENERATED = re.compile(UI + r"(src/generated|src/jsons|public/jsons)/")
DRIVER = ("intersystems-irispython", "sqlalchemy-intersystems-iris")
# Drivers under their vendors' own terms that OpenMetadata already ships (ADR-0003 cites them as precedent); the
# report says which extras install them, next to ours, for the pull request's description.
PRECEDENTS = ("hdbcli", "teradatasql")
HEADER = "Licensed under the Collate Community License"


def git(work: str, *args: str) -> str:
    return subprocess.run(["git", "-C", work, *args], check=True, capture_output=True, text=True).stdout


def changed(work: str, base: str) -> list[tuple[str, str]]:
    out = git(work, "diff", "--no-renames", "--name-status", base, "HEAD")
    return [tuple(line.split("\t", 1)) for line in out.splitlines() if line]


def contents(work: str, base: str, expected_file: str) -> bool:
    paths = [path for _, path in changed(work, base)]
    expected = {line.strip() for line in Path(expected_file).read_text().splitlines() if line.strip()}
    lines, ok = [], True
    extra = [p for p in paths if not any(re.fullmatch(pat, p) for _, pats in TABLE for pat in pats)]
    missing = [(group, pat) for group, pats in TABLE for pat in pats if not any(re.fullmatch(pat, p) for p in paths)]
    # Every changed path must come from our inputs (overlay, patches, the lock) or the regenerated UI folders.
    stray = sorted(p for p in paths if p not in expected and not GENERATED.match(p))
    absent = sorted(expected - set(paths))
    if extra or missing or stray or absent:
        ok = False
    lines.append("PASS" if ok else "FAIL")
    for group, pats in TABLE:
        count = sum(1 for p in paths if any(re.fullmatch(pat, p) for pat in pats))
        lines.append(f"- {group}: {count} file(s)")
    for p in extra:
        lines.append(f"- extra (outside the table): `{p}`")
    for group, pat in missing:
        lines.append(f"- missing in {group}: no path matches `{pat}`")
    for p in stray:
        lines.append(f"- changed but not from the inputs: `{p}`")
    for p in absent:
        lines.append(f"- expected from the inputs but unchanged: `{p}`")
    print("\n".join(lines))
    return ok


def _packages(lock: dict) -> dict[str, set[str]]:
    versions: dict[str, set[str]] = {}
    for package in lock.get("package", []):
        versions.setdefault(package["name"], set()).add(str(package.get("version", "")))
    return versions


def _extras_installing(lock: dict, wanted: tuple[str, ...]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for package in lock.get("package", []):
        if package["name"] != "openmetadata-ingestion":
            continue
        for extra, deps in package.get("optional-dependencies", {}).items():
            names = sorted({d["name"] for d in deps if d["name"] in wanted})
            if names:
                found[extra] = names
    return found


def _names(extras: dict[str, list[str]]) -> str:
    return ", ".join(f"`{e}`" for e in sorted(extras)) or "none"


def driver(work: str, base: str) -> bool:
    lines, problems = [], []
    # setup.py: only added lines, and the driver named only inside the iris plugin entry.
    diff = git(work, "diff", "-U0", base, "HEAD", "--", "ingestion/setup.py")
    removed = [line for line in diff.splitlines() if line.startswith("-") and not line.startswith("---")]
    added = [line[1:].strip() for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")]
    if removed:
        problems.append(f"setup.py: {len(removed)} line(s) removed")
    for line in added:
        if not (re.search(r"iris|intersystems", line, re.I) or line in ("},", "}", "")):
            problems.append(f"setup.py: unexpected added line `{line}`")
    head_setup = (Path(work) / "ingestion/setup.py").read_text()
    block = re.search(r'^\s*"iris": \{\n(.*?)^\s*\},', head_setup, re.S | re.M)
    for name in DRIVER:
        count = head_setup.count(name)
        inside = block.group(1).count(name) if block else 0
        if count != inside:
            problems.append(f"setup.py: `{name}` appears outside the iris extra")
    # uv.lock: only the two driver packages added, no version of another package changed.
    old = tomllib.loads(git(work, "show", f"{base}:ingestion/uv.lock"))
    new = tomllib.loads((Path(work) / "ingestion/uv.lock").read_text())
    old_v, new_v = _packages(old), _packages(new)
    added_pkgs = sorted(set(new_v) - set(old_v))
    removed_pkgs = sorted(set(old_v) - set(new_v))
    changed_pkgs = sorted(n for n in set(old_v) & set(new_v) if old_v[n] != new_v[n])
    lines.append(f"- uv.lock packages added: {', '.join(f'{n} {sorted(new_v[n])[0]}' for n in added_pkgs) or 'none'}")
    if set(added_pkgs) - set(DRIVER):
        problems.append(f"uv.lock: packages added besides the driver: {', '.join(sorted(set(added_pkgs) - set(DRIVER)))}")
    if removed_pkgs:
        problems.append(f"uv.lock: packages removed: {', '.join(removed_pkgs)}")
    if changed_pkgs:
        problems.append(f"uv.lock: versions changed: {', '.join(changed_pkgs)}")
    # Where the driver lands is reported, not judged: setup.py builds its broad extras (`all`, `all-dev-env`, `slim`)
    # from every plugin not on its exclusion lists, and the maintainers decide (ADR-0003).
    extras = _extras_installing(new, DRIVER)
    if extras.get("iris") != sorted(DRIVER):
        problems.append("the iris extra does not install " + " and ".join(f"`{n}`" for n in DRIVER))
    lines.append("- extras that install the driver: " + _names(extras))
    for name in PRECEDENTS:
        lines.append(f"- for comparison, extras that install `{name}`: " + _names(_extras_installing(new, (name,))))
    ok = not problems
    print("\n".join(["PASS" if ok else "FAIL", *lines, *(f"- {p}" for p in problems)]))
    return ok


def headers(work: str, base: str) -> bool:
    added = [p for status, p in changed(work, base) if status == "A" and p.endswith(".py")]
    missing = [p for p in added if HEADER not in "".join((Path(work) / p).read_text().splitlines(True)[:20])]
    print("\n".join(["PASS" if not missing else "FAIL", f"- added Python files: {len(added)}",
                     *(f"- no OpenMetadata header: `{p}`" for p in missing)]))
    return not missing


def main(argv: list[str]) -> int:
    commands = {"contents": (contents, 3), "driver": (driver, 2), "headers": (headers, 2)}
    if len(argv) < 2 or argv[1] not in commands or len(argv) - 2 != commands[argv[1]][1]:
        print(__doc__, file=sys.stderr)
        return 2
    function, _ = commands[argv[1]]
    return 0 if function(*argv[2:]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
