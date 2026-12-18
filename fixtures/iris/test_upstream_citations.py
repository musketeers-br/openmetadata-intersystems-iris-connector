"""Offline check (spec 010, research R4): nothing the upstream branch adds cites this repository's own records.

The branch is built from `overlay/` (new OpenMetadata files) and `patches/` (edits to existing ones). A reviewer of the
OpenMetadata pull request cannot open this repository's decision records, specs, research notes or gap ids, so none may
appear in what the branch adds:

1. no forbidden token in any file of `overlay/` (except the copied `ingestion/LICENSE`) or in the lines a patch adds;
2. every `ADR:<date>-<slug>` citation there resolves to a record in `overlay/docs/decisions/`;
3. every record has OpenMetadata's header fields and sections, and names a guard that exists (a test file or `reviewer`);
4. the public gap report may be named only as a URL, only inside a record.

A failure names the file, the line and the token."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# name -> pattern. Case-sensitive, scanned line by line.
FORBIDDEN = {
    "decision number of this repository": re.compile(r"ADR-\d{4}"),
    "spec number": re.compile(r"\b[Ss]pec \d{3}\b|specs/\d{3}"),
    "gap id": re.compile(r"GAP-\d{3}"),
    "research or requirement id": re.compile(r"research R\d+|\b(?:FR|SC)-\d+|SPIKE-\d+"),
    "planning repository or process": re.compile(r"is" + "-omd|constitution|Spec Kit"),
}
CITATION = re.compile(r"ADR:(\d{4}-\d{2}-\d{2}-[a-z0-9-]+)")
GAP_REPORT = re.compile(r"GAP-REPORT")
GAP_URL_PREFIX = "https://github.com/musketeers-br/openmetadata-intersystems-iris-connector/blob/main/"
RECORD_FIELDS = ("Status", "Revisions", "Deciders", "Guard", "Related")
RECORD_SECTIONS = ("## Context", "## Decision", "## Consequences")
NOT_SCANNED = {"ingestion/LICENSE"}


def overlay_files(overlay: Path) -> list[Path]:
    return sorted(path for path in overlay.rglob("*") if path.is_file() and path.relative_to(overlay).as_posix() not in NOT_SCANNED)


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return []


def added_lines(patch: Path) -> list[tuple[int, str]]:
    """The lines a patch adds, with their line number in the patch file."""
    lines = read_lines(patch)
    return [(number, line[1:]) for number, line in enumerate(lines, start=1) if line.startswith("+") and not line.startswith("+++")]


def token_problems(label: str, lines: list[tuple[int, str]]) -> list[str]:
    problems = []
    for number, text in lines:
        for name, pattern in FORBIDDEN.items():
            for match in pattern.finditer(text):
                problems.append(f"{label}:{number}: {name} `{match.group(0)}`")
    return problems


def citation_problems(label: str, lines: list[tuple[int, str]], records: set[str]) -> list[str]:
    problems = []
    for number, text in lines:
        for match in CITATION.finditer(text):
            if match.group(1) not in records:
                problems.append(f"{label}:{number}: `ADR:{match.group(1)}` has no record in overlay/docs/decisions/")
    return problems


def gap_report_problems(label: str, lines: list[tuple[int, str]], in_record: bool) -> list[str]:
    problems = []
    for number, text in lines:
        for match in GAP_REPORT.finditer(text):
            if not in_record:
                problems.append(f"{label}:{number}: the gap report may be named only inside a decision record")
            elif not text[: match.start()].endswith(GAP_URL_PREFIX):
                problems.append(f"{label}:{number}: the gap report may be named only as a URL ({GAP_URL_PREFIX}GAP-REPORT.md...)")
    return problems


def record_problems(record: Path, overlay: Path) -> list[str]:
    label = record.relative_to(overlay).as_posix()
    text = record.read_text(encoding="utf-8")
    problems = []
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md", record.name):
        problems.append(f"{label}: the name must be YYYY-MM-DD-slug.md")
    if not text.startswith("# "):
        problems.append(f"{label}:1: a record starts with its decision as a heading")
    for field in RECORD_FIELDS:
        if not re.search(rf"^- \*\*{field}:\*\*", text, re.MULTILINE):
            problems.append(f"{label}: missing the field {field}")
    for section in RECORD_SECTIONS:
        if section not in text:
            problems.append(f"{label}: missing the section {section}")
    guard = re.search(r"^- \*\*Guard:\*\*(.*?)(?=^- \*\*|^## )", text, re.MULTILINE | re.DOTALL)
    if guard:
        named = re.findall(r"`([\w./-]+\.py)`", guard.group(1))
        if not named and "`reviewer`" not in guard.group(1):
            problems.append(f"{label}: the Guard names no test file and not `reviewer`")
        tests = {path.name for path in (overlay / "ingestion").rglob("*.py")}
        for name in named:
            if Path(name).name not in tests:
                problems.append(f"{label}: the Guard names `{name}`, which is not in the overlay")
    return problems


def all_problems(root: Path = ROOT) -> list[str]:
    overlay, patches = root / "overlay", root / "patches"
    decisions = overlay / "docs/decisions"
    records = {path.stem for path in decisions.glob("*.md")} if decisions.is_dir() else set()
    problems: list[str] = []
    for path in overlay_files(overlay):
        label = path.relative_to(root).as_posix()
        lines = list(enumerate(read_lines(path), start=1))
        in_record = path.parent == decisions
        problems += token_problems(label, lines)
        problems += citation_problems(label, lines, records)
        problems += gap_report_problems(label, lines, in_record)
        if in_record and path.suffix == ".md":
            problems += record_problems(path, overlay)
    for patch in sorted(patches.glob("*.patch")):
        label = patch.relative_to(root).as_posix()
        lines = added_lines(patch)
        problems += token_problems(label, lines)
        problems += citation_problems(label, lines, records)
        problems += gap_report_problems(label, lines, in_record=False)
    return problems


def test_nothing_the_branch_adds_cites_this_repository():
    problems = all_problems()
    assert not problems, "the upstream branch would cite things its reviewers cannot open:\n" + "\n".join(problems)


def _tree(tmp_path: Path) -> Path:
    (tmp_path / "overlay/docs/decisions").mkdir(parents=True)
    (tmp_path / "overlay/ingestion/tests").mkdir(parents=True)
    (tmp_path / "overlay/ingestion/tests/test_a.py").write_text("# fine\n")
    (tmp_path / "patches").mkdir()
    return tmp_path


RECORD = """# A rule

- **Status:** Accepted
- **Revisions:** v1 2026-12-17 (initial)
- **Deciders:** x
- **Guard:** `test_a.py`
- **Related:** none

## Context
c
## Decision
d
## Consequences
e
"""


def test_the_check_accepts_a_clean_tree(tmp_path):
    root = _tree(tmp_path)
    (root / "overlay/docs/decisions/2026-12-17-a-rule.md").write_text(RECORD)
    (root / "overlay/ingestion/tests/test_a.py").write_text("# see ADR:2026-12-17-a-rule\n")
    assert all_problems(root) == []


def test_the_check_names_file_line_and_token(tmp_path):
    root = _tree(tmp_path)
    (root / "overlay/ingestion/tests/test_a.py").write_text("x = 1\n# spec 006\n# GAP-021 and ADR-0009\n")
    problems = all_problems(root)
    assert any("test_a.py:2: spec number `spec 006`" in problem for problem in problems)
    assert any("test_a.py:3: gap id `GAP-021`" in problem for problem in problems)
    assert any("test_a.py:3: decision number of this repository `ADR-0009`" in problem for problem in problems)


def test_the_check_finds_an_unresolved_citation_in_a_patch(tmp_path):
    root = _tree(tmp_path)
    (root / "patches/a.patch").write_text("--- a/x\n+++ b/x\n@@\n-# ADR:2026-01-01-old\n+# ADR:2026-12-17-missing\n")
    problems = all_problems(root)
    assert problems == ["patches/a.patch:5: `ADR:2026-12-17-missing` has no record in overlay/docs/decisions/"]


def test_the_check_wants_a_complete_record_with_a_real_guard(tmp_path):
    root = _tree(tmp_path)
    (root / "overlay/docs/decisions/2026-12-17-a-rule.md").write_text(RECORD.replace("`test_a.py`", "`test_gone.py`").replace("## Consequences\ne\n", ""))
    problems = all_problems(root)
    assert any("the Guard names `test_gone.py`" in problem for problem in problems)
    assert any("missing the section ## Consequences" in problem for problem in problems)


def test_the_gap_report_is_named_only_as_a_url_inside_a_record(tmp_path):
    root = _tree(tmp_path)
    ok = f"{RECORD}\nSee {GAP_URL_PREFIX}GAP-REPORT.md#gap-004--x\n"
    (root / "overlay/docs/decisions/2026-12-17-a-rule.md").write_text(ok)
    assert all_problems(root) == []
    (root / "overlay/docs/decisions/2026-12-17-a-rule.md").write_text(f"{RECORD}\nSee GAP-REPORT.md#gap-004\n")
    assert any("only as a URL" in problem for problem in all_problems(root))
    (root / "overlay/docs/decisions/2026-12-17-a-rule.md").write_text(RECORD)
    (root / "overlay/ingestion/tests/test_a.py").write_text("# see GAP-REPORT.md\n")
    assert any("only inside a decision record" in problem for problem in all_problems(root))
