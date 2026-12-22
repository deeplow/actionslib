"""End-to-end tests: run the scanner on small git repos.

Most repos are built from the files in data/<test function>/. Each case is a file before
and after a change: <case>.base.<ext> and <case>.head.<ext>. A case that needs several
files has folders instead: <case>.base/ and <case>.head/.
To see what a case checks: diff -r <case>.base* <case>.head*

A test with a "case" argument runs once for each case in its folder, so to add a case, add
its files. A test with a single case leaves out the case name: base.<ext> and head.<ext>.

<case>.expected.json has the name and line of each covered test at head, by mitigation.
Write it by hand, and only for cases about names, lines, or which IDs are read.
"""

import json
import shutil


def annotations(result, level):
    return [line for line in result.stdout.splitlines() if line.startswith(f"::{level} ")]


def assert_lost_mitig1(result):
    assert annotations(result, "error") == [
        "::error title=Mitigation lost its last test::"
        "MITIG1 had covered tests at base and has none at head"
    ]
    assert result.returncode == 1


def test_passes(scan, case):
    result = scan(case)
    assert annotations(result, "error") == []
    assert annotations(result, "warning") == []
    assert result.returncode == 0


def test_loses_mitigation(scan, case):
    assert_lost_mitig1(scan(case))


def test_fewer_tests_is_reported_but_allowed(scan, case):
    result = scan(case)
    assert_lost_mitig1(result)
    assert "**Result: failed.**" in result.stdout
    assert "| MITIG1 | 1 | 0 | **lost its last test** |" in result.stdout
    assert "| MITIG2 | 2 | 1 | fewer tests |" in result.stdout


def test_exception_allows_loss(scan):
    result = scan()
    assert annotations(result, "error") == []
    assert "| MITIG1 | 1 | 0 | lost its last test, allowed by exception |" in result.stdout
    assert "| MITIGQW1 | 1 | 0 | lost its last test, allowed by exception |" in result.stdout
    assert result.returncode == 0


def test_malformed_exceptions_fail(scan):
    result = scan()
    where = "::error file=.github/mitigation-exceptions.txt"
    assert annotations(result, "error") == [
        f"{where},line=1::MITIG7 needs a reason after the colon",
        f"{where},line=2::expected 'MITIG<n>: reason' or 'MITIGQW<n>: reason'",
        f"{where},line=3::expected 'MITIG<n>: reason' or 'MITIGQW<n>: reason'",
    ]
    assert result.returncode == 1


def test_unrecognized_test_counts_with_a_warning(scan, case):
    result = scan(case)
    [warning] = annotations(result, "warning")
    assert "line=1::no recognized test directly below this mitigates: tag" in warning
    assert 'so it counts as "tag at line 1"' in warning
    assert annotations(result, "error") == []
    assert result.returncode == 0


def test_unrecognized_test_names_file_and_line(scan):
    result = scan()
    [warning] = annotations(result, "warning")
    assert warning.startswith("::warning file=app/src/proxy.test.ts,line=3::")
    assert "**Result: passed.**" in result.stdout
    assert result.returncode == 0


def test_unrecognized_but_ignored_test_warns(scan):
    [warning] = annotations(scan(), "warning")
    assert "line=1::no recognized test directly below this mitigates: tag" in warning


def test_malformed_id_fails(scan, data, case):
    """expected-errors.json has the line and message of each error."""
    result = scan(case)
    expected = json.loads((data / f"{case}.expected-errors.json").read_text())
    found = [error.split(",", 1)[1] for error in annotations(result, "error")]
    assert found == [f"line={line}::{message}" for line, message in expected]
    assert result.returncode == 1


def test_unparsable_head_fails(scan):
    result = scan()
    [error] = annotations(result, "error")
    assert "cannot parse this file" in error
    assert result.returncode == 1


def test_unparsable_head_names_file_and_line(scan):
    result = scan()
    [error] = annotations(result, "error")
    assert error.startswith("::error file=securedrop/tests/test_apparmor.py,line=4::")
    assert "**Result: error.**" in result.stdout
    assert result.returncode == 1


def test_unparsable_base_only_warns(scan):
    result = scan()
    [warning] = annotations(result, "warning")
    assert "at base: cannot parse this file" in warning
    assert result.returncode == 0


def test_base_compared_to_merge_commit(repo, git, run_scanner):
    """A tag added on main after the branch point is not "lost" by the pull request, as long
    as head is the merge commit rather than the tip of the pull request's branch."""
    git("commit", "-q", "--allow-empty", "-m", "branch point")
    git("checkout", "-q", "-b", "feature")
    git("commit", "-q", "--allow-empty", "-m", "change on feature")
    git("checkout", "-q", "main")
    (repo / "test_new.py").write_text('@pytest.mark.mitigates("MITIG1")\ndef test_new(): pass\n')
    git("add", "-A")
    git("commit", "-q", "-m", "tag on main")
    git("merge", "-q", "--no-ff", "--no-edit", "feature")
    result = run_scanner("--base", "HEAD^1")
    assert annotations(result, "error") == []
    assert result.returncode == 0


def test_scan_only_writes_json(data, repo, git, run_scanner, tmp_path):
    shutil.copytree(data, repo, dirs_exist_ok=True)
    git("add", "-A")
    git("commit", "-qm", "head")
    commit = git("rev-parse", "HEAD")
    json_output, summary = tmp_path / "scan.json", tmp_path / "summary.md"
    result = run_scanner(
        *("--repo-name", "freedomofpress/securedrop"),
        *("--json-output", json_output),
        *("--summary-file", summary),
    )
    assert result.returncode == 0
    assert "**Result: scanned.**" in summary.read_text()

    scan = json.loads(json_output.read_text())
    assert scan["commit"] == commit
    assert list(scan["mitigations"]) == ["MITIG2", "MITIG52", "MITIG53", "MITIGQW1"]
    # Exact dicts, since ratm's TestRef rejects any key it doesn't expect. The skipped
    # test_later is left out of MITIG52.
    url = f"https://github.com/freedomofpress/securedrop/blob/{commit}/"
    assert scan["mitigations"]["MITIG52"] == [
        {
            "repo": "freedomofpress/securedrop",
            "path": "molecule/testinfra/app/test_swap.py",
            "name": "test_swap_disabled",
            "line": 4,
            "url": url + "molecule/testinfra/app/test_swap.py#L4",
        }
    ]
    assert scan["mitigations"]["MITIG53"][0]["url"] == url + "tests/x%20test.py#L9"
