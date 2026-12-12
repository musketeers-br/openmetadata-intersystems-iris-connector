"""Offline check (spec 009, FR-004, research R2): no tracked file leaks what a public repository must not carry.

Scans every tracked text file (`git ls-files`; not `.specify/`, not binary files, not this file) for:

- secret: JWT-shaped strings, private-key blocks, cloud-key prefixes;
- personal path: a home directory of a person's machine;
- status text: a front-page status line in `README.md`, `docs/` and `demo/`;
- correspondence: a narrow list of words that name a support channel or quote a message, call or meeting;
- attribution: the commit-trailer patterns of AI attribution.

A failure names the file, the line and the rule. A reviewed exception is an entry of EXCEPTIONS with a reason: adding
one is a review decision, not a convenience. The word lists are built from split strings so this file does not match
itself.
"""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SELF = Path(__file__).resolve().relative_to(ROOT).as_posix()
SKIPPED_PREFIXES = (".specify/",)
STATUS_SCOPE = ("README.md", "docs/", "demo/")

# (file, rule) -> reason. Reviewed. Keep it short.
EXCEPTIONS: dict[tuple[str, str], str] = {}

RULES: dict[str, re.Pattern[str]] = {
    "secret": re.compile(
        r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"  # a JWT
        r"|-----BEGIN [A-Z ]*PRIVATE" + r" KEY-----"
        r"|\bAKIA[0-9A-Z]{16}\b"
        r"|\bgh[pousr]_[A-Za-z0-9]{36,}\b"
        r"|\bxox[abp]-[A-Za-z0-9-]{10,}"
        r"|\bAIza[0-9A-Za-z_-]{35}\b"
    ),
    "personal path": re.compile(r"(?:/Users|/home)/(?!runner\b|<|\$|\{|\.\.\.)[A-Za-z0-9._-]+/"),
    "status text": re.compile(
        "work in " + "progress|this README is a " + "stub|coming " + "soon|under " + "construction", re.IGNORECASE
    ),
    "correspondence": re.compile(
        r"\b" + "WR" + r"C\b"
        r"|Worldwide Response"
        r"|support@\w+"
        r"|\b(?:they|he|she|support|the maintainers?) (?:replied|answered|confirmed|told us|wrote back)\b"
        r"|\b(?:in|after|during) (?:our|the) (?:call|meeting)\b"
        r"|\b(?:email|message|call|meeting) (?:from|with) (?:InterSystems|their support)\b",
        re.IGNORECASE,
    ),
    "attribution": re.compile(
        r"Co-Authored-By:\s*Claude"
        r"|Generated with \[?Claude"
        r"|noreply@" + r"anthropic\.com",
        re.IGNORECASE,
    ),
}
HOW_TO_FIX = (
    "Remove or reword the line. A reviewed exception goes in EXCEPTIONS in fixtures/iris/test_public_text.py "
    "as (file, rule) -> reason."
)


def tracked_text_files() -> list[tuple[str, str]]:
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    files = []
    for name in listed.stdout.decode().split("\0"):
        path = ROOT / name
        if not name or name == SELF or name.startswith(SKIPPED_PREFIXES) or not path.is_file() or path.is_symlink():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        try:
            files.append((name, data.decode("utf-8")))
        except UnicodeDecodeError:
            continue
    return files


def findings(name: str, text: str, exceptions=EXCEPTIONS) -> list[str]:
    """Every rule broken by one file, as 'file:line: rule: text'."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        for rule, pattern in RULES.items():
            if rule == "status text" and not name.startswith(STATUS_SCOPE):
                continue
            if pattern.search(line) and (name, rule) not in exceptions:
                found.append(f"{name}:{number}: {rule}: {line.strip()[:100]}")
    return found


def test_no_tracked_file_breaks_a_public_text_rule():
    files = tracked_text_files()
    assert files, "git ls-files returned no text files"
    found = [problem for name, text in files for problem in findings(name, text)]
    assert not found, "\n".join(found) + "\n" + HOW_TO_FIX


def test_every_exception_names_a_reason_and_a_rule():
    for (name, rule), reason in EXCEPTIONS.items():
        assert rule in RULES, f"{name}: unknown rule {rule!r}"
        assert reason.strip(), f"{name}: the exception for {rule!r} has no reason"
        assert (ROOT / name).is_file(), f"{name}: an exception names a file that is not in the repository"


@pytest.mark.parametrize(
    ("name", "line", "rule"),
    [
        ("docs/x.md", "see " + "/Users/" + "someone/work/file", "personal path"),
        ("docs/x.md", "see " + "/home/" + "someone/work/file", "personal path"),
        ("docs/x.md", "token eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJzdWIiOiJ4eHh4eHh4" + ".c2lnbmF0dXJlc2lnbmF0dXJl", "secret"),
        ("docs/x.md", "-----BEGIN RSA PRIVATE" + " KEY-----", "secret"),
        ("docs/x.md", "key AKIA" + "ABCDEFGHIJKLMNOP", "secret"),
        ("README.md", "This is a work in " + "progress.", "status text"),
        ("docs/x.md", "Open a " + "WR" + "C ticket.", "correspondence"),
        ("docs/x.md", "write to support" + "@example.com", "correspondence"),
        ("docs/x.md", "they " + "replied that it is fixed", "correspondence"),
        ("docs/x.md", "Co-Authored-" + "By: Claude <x>", "attribution"),
    ],
    ids=lambda v: v[:24] if isinstance(v, str) else None,
)
def test_each_rule_can_fail(name, line, rule):
    assert any(f": {rule}: " in problem for problem in findings(name, line)), line


@pytest.mark.parametrize(
    ("name", "line"),
    [
        ("docs/x.md", "/Users/runner/work is the CI path"),
        ("docs/x.md", "export HOME=/home/$USER/work"),
        ("docs/x.md", "the collaborator wrote a note"),
        ("overlay/x.py", "coming " + "soon"),
        ("docs/x.md", "A JWT looks like eyJ.xxx.yyy and is never committed."),
    ],
)
def test_ordinary_text_passes(name, line):
    assert findings(name, line) == []


def test_an_exception_silences_only_its_file_and_rule():
    line = "see " + "/Users/" + "someone/x"
    key = ("docs/x.md", "personal path")
    assert findings("docs/x.md", line, {key: "reason"}) == []
    assert findings("docs/y.md", line, {key: "reason"})
