"""
Offline check of how `scripts/om-branch.sh` separates a stale base from the connector's generated changes: the branch
keeps the base's committed files plus only what the connector's schemas change, whatever the base's own regeneration
differs by. Uses a scratch git repository; no Docker, no network.
"""

import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "om-branch.sh"


def _git(repo: Path, *args: str, index: Path | None = None) -> str:
    env = {**os.environ, "GIT_INDEX_FILE": str(index)} if index else os.environ
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True, env=env)
    return result.stdout.strip()


def _tree(repo: Path, base: str, index: Path) -> str:
    index.unlink(missing_ok=True)
    _git(repo, "read-tree", base, index=index)
    _git(repo, "add", "-A", "--", "gen", index=index)
    return _git(repo, "write-tree", index=index)


def test_the_drift_of_the_base_stays_out_of_the_branch(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "a@example.test")
    _git(repo, "config", "user.name", "n")
    (repo / "gen").mkdir()
    (repo / "gen" / "x.ts").write_text("".join(f"a{n}\n" for n in range(1, 9)))
    (repo / "gen" / "y.ts").write_text("k\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    base = _git(repo, "rev-parse", "HEAD")
    index = tmp_path / "index"

    (repo / "gen" / "x.ts").write_text("a1 DRIFT\n" + "".join(f"a{n}\n" for n in range(2, 9)))
    (repo / "gen" / "y.ts").write_text("k2\n")
    (repo / "gen" / "stale.ts").write_text("n\n")
    base_regen = _tree(repo, base, index)
    _git(repo, "checkout", "-q", "-f", base)
    _git(repo, "clean", "-qfd")

    (repo / "gen" / "x.ts").write_text("a1 DRIFT\n" + "".join(f"a{n}\n" for n in range(2, 8)) + "a8 IRIS\n")
    (repo / "gen" / "y.ts").write_text("k2\n")
    (repo / "gen" / "stale.ts").write_text("n\n")
    (repo / "gen" / "iris.ts").write_text("i\n")
    branch_regen = _tree(repo, base, index)

    merged = _git(repo, "merge-tree", "--write-tree", f"--merge-base={base_regen}", base, branch_regen).splitlines()[0]
    _git(repo, "checkout", "-q", "-f", base, "--", "gen")
    _git(repo, "clean", "-qfd", "--", "gen")
    _git(repo, "checkout", "-q", merged, "--", "gen")

    assert (repo / "gen" / "x.ts").read_text().splitlines()[0] == "a1"
    assert (repo / "gen" / "x.ts").read_text().splitlines()[-1] == "a8 IRIS"
    assert (repo / "gen" / "y.ts").read_text() == "k\n"
    assert not (repo / "gen" / "stale.ts").exists()
    assert (repo / "gen" / "iris.ts").exists()


def test_the_script_uses_that_merge_and_reports_the_drift_as_a_notice():
    text = SCRIPT.read_text()
    assert "merge-tree --write-tree --merge-base=" in text
    assert "NOTICE" in text and "every file" in text
