"""Offline check (spec 009, FR-003, research R3): the licence rules of the repository, in CI.

- The repository root is Apache-2.0 (`LICENSE`).
- `overlay/ingestion/LICENSE` is the Collate Community License 1.0 text of the OpenMetadata ingestion tree,
  pinned by its SHA-256 (the reference file is not in the repository, and CI has no OpenMetadata checkout).
- Every Python file under `overlay/ingestion/` starts with OpenMetadata's header.
- No driver or dialect source and no vendored wheel is tracked (ADR-0003: the driver is an optional extra).
- Packaging patches name the driver only in the `iris` extra, and only `setup.py` and `uv.lock` patches name it.

A failure names the file and the rule. Offline: reads tracked files only.
"""

import hashlib
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
INGESTION = "overlay/ingestion/"
# SHA-256 of the Collate Community License 1.0 file of OpenMetadata's ingestion tree (checked 2026-12-03 against
# `.om/ingestion/LICENSE` at 2.1.1). If OpenMetadata publishes a new text, review it, then update this digest.
COLLATE_LICENCE_SHA256 = "4377d72568e7f20e53a42efa6e92b40b58a2c8d7d85b3cc087dd90c1b9befb85"
HEADER_LINES = 12
HEADER = "Licensed under the Collate Community License, Version 1.0"
DRIVER_NAMES = re.compile(r"intersystems[-_]?iris(?:python)?|irispython|sqlalchemy[-_]intersystems", re.IGNORECASE)
DRIVER_PATH = re.compile(
    r"(?:^|/)(?:intersystems[-_\w]*|irisnative|sqlalchemy[-_]intersystems[-_\w]*)(?:/|$)"
    r"|\.(?:whl|egg|so|dylib|pyd)$",
    re.IGNORECASE,
)
PATCHES_THAT_MAY_NAME_THE_DRIVER = (
    "patches/ingestion__setup.py.patch",
    "patches/ingestion__uv.lock.patch",
)


def tracked() -> list[str]:
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    return [name for name in listed.stdout.decode().split("\0") if name and (ROOT / name).is_file()]


def missing_headers(files: dict[str, str]) -> list[str]:
    return [
        f"{name}: no OpenMetadata licence header in its first {HEADER_LINES} lines"
        for name, text in sorted(files.items())
        if HEADER not in "\n".join(text.splitlines()[:HEADER_LINES])
    ]


def driver_files(names: list[str]) -> list[str]:
    return [f"{name}: driver or dialect source or a vendored wheel is tracked" for name in names if DRIVER_PATH.search(name)]


def driver_in_patch(name: str, text: str) -> list[str]:
    """The lines of one packaging patch that name the driver outside the `iris` extra."""
    if name not in PATCHES_THAT_MAY_NAME_THE_DRIVER:
        return [f"{name}:{n}: names the driver; only setup.py and uv.lock patches may" for n, line in enumerate(text.splitlines(), 1) if line.startswith("+") and DRIVER_NAMES.search(line)]
    if not name.endswith("setup.py.patch"):
        return []
    found, in_iris = [], False
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("+"):
            continue
        body = line[1:].strip()
        if body.startswith('"iris":'):
            in_iris = True
        elif in_iris and body.startswith("}"):
            in_iris = False
        elif DRIVER_NAMES.search(body) and not in_iris:
            found.append(f"{name}:{number}: names the driver outside the `iris` extra: {body}")
    return found


def test_the_root_licence_is_apache_2():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in text and "Version 2.0, January 2004" in text, "LICENSE is not the Apache-2.0 text"


def test_the_ingestion_licence_is_the_collate_community_licence():
    text = (ROOT / INGESTION / "LICENSE").read_bytes()
    digest = hashlib.sha256(text).hexdigest()
    assert digest == COLLATE_LICENCE_SHA256, (
        f"{INGESTION}LICENSE differs from the pinned Collate Community License 1.0 text (sha256 {digest}); "
        "if OpenMetadata changed it, review the new text and update COLLATE_LICENCE_SHA256"
    )


def test_every_python_file_of_the_ingestion_overlay_has_the_header():
    files = {
        name: (ROOT / name).read_text(encoding="utf-8")
        for name in tracked()
        if name.startswith(INGESTION) and name.endswith(".py")
    }
    assert files, f"no Python files under {INGESTION}"
    problems = missing_headers(files)
    assert not problems, "\n".join(problems)


def test_no_driver_source_or_wheel_is_tracked():
    problems = driver_files(tracked())
    assert not problems, "\n".join(problems)


def test_the_driver_is_named_in_the_iris_extra_only():
    problems = []
    for name in tracked():
        if name.startswith("patches/") and name.endswith(".patch"):
            problems += driver_in_patch(name, (ROOT / name).read_text(encoding="utf-8"))
    assert not problems, "\n".join(problems)
    setup = (ROOT / "patches/ingestion__setup.py.patch").read_text(encoding="utf-8")
    assert '+    "iris": {' in setup, "the setup.py patch no longer adds the `iris` extra"


# The checks above can fail: each rule, run on a scratch input.
HEADED = f"#  Copyright 2025 OpenMetadata\n#  {HEADER} (the \"License\");\n"


def test_a_missing_header_is_named():
    assert missing_headers({"a.py": HEADED, "b.py": "import os\n"}) == [
        f"b.py: no OpenMetadata licence header in its first {HEADER_LINES} lines"
    ]


@pytest.mark.parametrize(
    "name",
    ["vendor/intersystems_irispython-5.4.1-py3-none-any.whl", "lib/intersystems_iris/dbapi.py", "x/_irisnative.so", "sqlalchemy-intersystems-iris/base.py"],
)
def test_a_driver_or_wheel_is_named(name):
    assert driver_files([name]), name


def test_the_connector_folder_is_not_a_driver():
    assert driver_files(["overlay/ingestion/src/metadata/ingestion/source/database/iris/connection.py", "docs/connector/iris/index.md"]) == []


def test_the_driver_outside_the_iris_extra_is_named():
    patch = '+    "kafka": {\n+        "intersystems-irispython==5.4.1",\n+    },\n+    "iris": {\n+        "sqlalchemy-intersystems-iris==1.0.2",\n+    },\n'
    problems = driver_in_patch("patches/ingestion__setup.py.patch", patch)
    assert len(problems) == 1 and ":2:" in problems[0], problems
    assert driver_in_patch("patches/other.patch", '+    "x": "intersystems-irispython"\n')
