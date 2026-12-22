import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "trace_mitigations.py"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """The path of the repo that the git and run_scanner fixtures work on."""
    # Keep the user's git config and the CI job summary out of it.
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.invalid")
    path = tmp_path / "repo"
    path.mkdir()
    return path


@pytest.fixture
def git(repo):
    """Return a function that runs git in the repo, which starts out empty."""

    def _git(*args):
        return subprocess.run(
            ["git", "-C", repo, *args], check=True, stdout=subprocess.PIPE, text=True
        ).stdout.strip()

    _git("init", "-q", "-b", "main")
    return _git


@pytest.fixture
def run_scanner(repo):
    """Return a function that runs the scanner on the repo."""

    def _run(*args):
        return subprocess.run(
            [sys.executable, SCRIPT, "--path", repo, *args], capture_output=True, text=True
        )

    return _run


@pytest.fixture
def scan(data, repo, git, run_scanner, tmp_path):
    """Return a function that commits a case's base and head, then scans the repo.

    If the case has an expected.json, it also checks the names and lines of the covered tests.
    """

    def _scan(case=None):
        prefix = f"{case}." if case else ""
        for side in ("base", "head"):
            git("rm", "-rq", "--ignore-unmatch", ".")
            [source] = data.glob(f"{prefix}{side}*")
            if source.is_dir():
                shutil.copytree(source, repo, dirs_exist_ok=True)
            else:
                shutil.copy(source, repo / f"source{source.suffix}")
            git("add", "-A")
            git("commit", "-qm", side)
        json_output = tmp_path / "scan.json"
        result = run_scanner("--base", "HEAD~1", "--json-output", json_output)

        expected = data / f"{prefix}expected.json"
        if expected.exists():
            mitigations = json.loads(json_output.read_text())["mitigations"]
            found = {m: [[t["name"], t["line"]] for t in tests] for m, tests in mitigations.items()}
            assert found == json.loads(expected.read_text())
        return result

    return _scan
