"""Unit tests for trace_mitigations.py. The end-to-end tests are in e2e/."""

import json

import trace_mitigations as tm


def test_skipped_tests(data, case):
    """Skipped tests never reach the scanner's output, so check them on the scan itself.

    There's no base, and expected.json has the skipped test.
    """
    [file] = data.glob(f"{case}.head.*")
    if file.suffix == ".py":
        result = tm.scan_python(file.name, file.read_bytes())
    else:
        result = tm.scan_comment_tags(file.name, file.read_text())
    expected = json.loads((data / f"{case}.expected.json").read_text())
    [test] = result.tests
    assert test.mitigation == "MITIG1"
    assert {"name": test.test, "line": test.line, "excluded_by": test.excluded_by} == expected


def fake_scan(*specs):
    """Return a scan with a test for each (mitigation, excluded_by)."""
    return tm.Scan(
        tests=[tm.TaggedTest(m, "t.py", f"test_{i}", i, x) for i, (m, x) in enumerate(specs)]
    )


def test_compare():
    base = fake_scan(
        ("MITIG1", None),
        ("MITIG2", None),
        ("MITIG2", None),
        ("MITIG3", None),
        ("MITIGQW1", None),
        ("MITIG9", "skip"),
    )
    head = fake_scan(("MITIG2", None), ("MITIG3", "skip"), ("MITIG5", None), ("MITIG9", "skip"))
    assert tm.compare(base, head, {"MITIGQW1"}) == ["MITIG1", "MITIG3"]
