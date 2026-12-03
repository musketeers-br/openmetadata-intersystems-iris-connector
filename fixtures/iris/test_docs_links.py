"""Offline check (spec 008, FR-014; spec 009, research R7): the public texts and GAP-REPORT.md agree.

Scanned: the connector docs, the README, the help panel, `docs/release/*.md` and `docs/upstream/README.md`.
Every GAP-NNN link must name an existing entry, and every GAP-REPORT entry must be linked from them or be in
HIDDEN_FROM_USERS with a reason. A line that says "limitation", "known issue", "not supported", "no effect" or
"workaround" must carry a gap link, or sit on the reviewed WORDING_ALLOWED list with a reason."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "GAP-REPORT.md"
DOCS = ROOT / "docs/connector/iris"
HELP_PANEL = ROOT / "overlay/openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md"

# Entries users never meet. Reviewed in task T014; GAP-006 left the list on 2026-12-03 (spec 009, T024: it has a docs row).
HIDDEN_FROM_USERS = {
    "GAP-004": "dialect state the connector presets (ADR-0015); invisible to users",
    "GAP-005": "dialect state the connector presets (ADR-0015); invisible to users",
    "GAP-020": "the connector compiles around it; no user-visible effect",
}


WORDING = re.compile(r"limitation|known issue|not supported|no effect|workaround", re.IGNORECASE)
GAP_LINK = re.compile(r"GAP-REPORT\.md#gap-\d{3}")
# (file relative to the repository, text the line contains) -> reason. Reviewed: adding one is a review decision.
WORDING_ALLOWED = {
    ("README.md", "## Limitations"): "section heading; each bullet below links its entry",
    ("docs/connector/iris/index.md", "## Known limitations"): "section heading; each row of the table below links its entry",
    (
        "overlay/openmetadata-ui/src/main/resources/ui/public/locales/en-US/Database/Iris.md",
        "ignores the URL query",
    ): "help panel text is shown in the UI, where a repository link does not resolve; the docs page links GAP-023",
    ("docs/upstream/README.md", "those workarounds."): "inside the quoted draft of a report; the entries are named in the report",
    ("docs/upstream/README.md", "expression not supported for stream fields"): "quotes an IRIS error text",
}


def scanned_files(root: Path = ROOT) -> list[Path]:
    files = [root / "README.md", root / HELP_PANEL.relative_to(ROOT), root / "docs/upstream/README.md"]
    files += sorted((root / "docs/release").glob("*.md")) + sorted((root / "docs/connector/iris").glob("*.md"))
    return [path for path in files if path.is_file()]


def wording_problems(pages: list[Path], root: Path, allowed: dict[tuple[str, str], str]) -> list[str]:
    out, used = [], set()
    for page in pages:
        name = page.relative_to(root).as_posix()
        for number, line in enumerate(page.read_text().splitlines(), 1):
            if not WORDING.search(line) or GAP_LINK.search(line):
                continue
            hit = [key for key in allowed if key[0] == name and key[1] in line]
            used.update(hit)
            if not hit:
                out.append(f"{name}:{number}: says a limitation without a gap link (add the link, or review WORDING_ALLOWED): {line.strip()[:90]}")
    out += [f"WORDING_ALLOWED has no reason for {key}" for key, why in sorted(allowed.items()) if not why.strip()]
    out += [f"WORDING_ALLOWED entry {key} matches no line any more" for key in sorted(set(allowed) - used)]
    return out


def entries(report: Path) -> set[str]:
    return set(re.findall(r"^### (GAP-\d{3}) ", report.read_text(), flags=re.M))


def linked(pages: list[Path]) -> set[str]:
    pattern = r"\(\S*GAP-REPORT\.md#(gap-\d{3})"
    return {g.upper() for page in pages for g in re.findall(pattern, page.read_text())}


def problems(report: Path, pages: list[Path], hidden: dict[str, str]) -> list[str]:
    known, used = entries(report), linked(pages)
    out = [f"docs link {g}, which is not in GAP-REPORT.md" for g in sorted(used - known)]
    out += [f"{g} is neither linked from the docs nor in HIDDEN_FROM_USERS" for g in sorted(known - used - hidden.keys())]
    out += [f"HIDDEN_FROM_USERS has no reason for {g}" for g, why in sorted(hidden.items()) if not why.strip()]
    out += [f"HIDDEN_FROM_USERS names {g}, which is not in GAP-REPORT.md" for g in sorted(hidden.keys() - known)]
    return out


def test_gap_report_and_docs_agree():
    assert problems(REPORT, scanned_files(), HIDDEN_FROM_USERS) == []


def test_a_limitation_names_its_gap_entry():
    assert wording_problems(scanned_files(), ROOT, WORDING_ALLOWED) == []


def test_the_check_names_each_kind_of_problem(tmp_path):
    report = tmp_path / "GAP-REPORT.md"
    report.write_text("### GAP-001 — a\n### GAP-002 — b\n### GAP-003 — c\n")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text("| x | y | [GAP-001](../../GAP-REPORT.md#gap-001-a) [GAP-009](../../GAP-REPORT.md#gap-009-z) |\n")
    assert problems(report, sorted(docs.glob("*.md")), {"GAP-003": " ", "GAP-007": "why"}) == [
        "docs link GAP-009, which is not in GAP-REPORT.md",
        "GAP-002 is neither linked from the docs nor in HIDDEN_FROM_USERS",
        "HIDDEN_FROM_USERS has no reason for GAP-003",
        "HIDDEN_FROM_USERS names GAP-007, which is not in GAP-REPORT.md",
    ]


def test_the_wording_rule_can_fail(tmp_path):
    page = tmp_path / "README.md"
    page.write_text(
        "Histograms are not supported.\n"
        "Stream columns are not supported ([GAP-017](GAP-REPORT.md#gap-017-x)).\n"
        "A known issue we accept.\n"
    )
    found = wording_problems([page], tmp_path, {("README.md", "known issue"): "reviewed", ("README.md", "gone"): "stale"})
    assert [p.split(":")[1] for p in found if p.startswith("README.md")] == ["1"]
    assert any("matches no line" in p for p in found)
    assert wording_problems([page], tmp_path, {("README.md", "not supported"): " "})[-1].startswith("WORDING_ALLOWED has no reason")
