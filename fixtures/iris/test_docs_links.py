"""Offline check (spec 008, FR-014, research R7): the connector docs and GAP-REPORT.md agree.

Every GAP-NNN the docs link must exist, and every GAP-REPORT entry must be linked from the docs or be in
HIDDEN_FROM_USERS with a reason."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "GAP-REPORT.md"
DOCS = ROOT / "docs/connector/iris"

# Entries users never meet. Reviewed in task T014; GAP-006 is debatable (see its reason).
HIDDEN_FROM_USERS = {
    "GAP-004": "dialect state the connector presets (ADR-0015); invisible to users",
    "GAP-005": "dialect state the connector presets (ADR-0015); invisible to users",
    "GAP-006": "stray print in the dialect: the metadata is unaffected, but the ingestion logs show one stdout line per reflected column",
    "GAP-020": "the connector compiles around it; no user-visible effect",
}


def entries(report: Path) -> set[str]:
    return set(re.findall(r"^### (GAP-\d{3}) ", report.read_text(), flags=re.M))


def linked(docs: Path) -> set[str]:
    pattern = r"\(\S*GAP-REPORT\.md#(gap-\d{3})"
    return {g.upper() for page in docs.glob("*.md") for g in re.findall(pattern, page.read_text())}


def problems(report: Path, docs: Path, hidden: dict[str, str]) -> list[str]:
    known, used = entries(report), linked(docs)
    out = [f"docs link {g}, which is not in GAP-REPORT.md" for g in sorted(used - known)]
    out += [f"{g} is neither linked from the docs nor in HIDDEN_FROM_USERS" for g in sorted(known - used - hidden.keys())]
    out += [f"HIDDEN_FROM_USERS has no reason for {g}" for g, why in sorted(hidden.items()) if not why.strip()]
    out += [f"HIDDEN_FROM_USERS names {g}, which is not in GAP-REPORT.md" for g in sorted(hidden.keys() - known)]
    return out


def test_gap_report_and_docs_agree():
    assert problems(REPORT, DOCS, HIDDEN_FROM_USERS) == []


def test_the_check_names_each_kind_of_problem(tmp_path):
    report = tmp_path / "GAP-REPORT.md"
    report.write_text("### GAP-001 — a\n### GAP-002 — b\n### GAP-003 — c\n")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text("| x | y | [GAP-001](../../GAP-REPORT.md#gap-001-a) [GAP-009](../../GAP-REPORT.md#gap-009-z) |\n")
    assert problems(report, docs, {"GAP-003": " ", "GAP-007": "why"}) == [
        "docs link GAP-009, which is not in GAP-REPORT.md",
        "GAP-002 is neither linked from the docs nor in HIDDEN_FROM_USERS",
        "HIDDEN_FROM_USERS has no reason for GAP-003",
        "HIDDEN_FROM_USERS names GAP-007, which is not in GAP-REPORT.md",
    ]
