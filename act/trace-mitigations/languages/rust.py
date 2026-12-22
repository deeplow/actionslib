"""Find tagged Rust tests: a ``fn`` with ``#[test]`` or a similar attribute."""

import re

from languages.comments import COMMENT_RE, FoundTest, scan_comment_tags
from languages.common import TAG, Language, Scan

_RUST_FN_RE = re.compile(
    r"^\s*(?:pub(?:\s*\([^)]*\))?\s+)?(?:(?:const|async|unsafe)\s+)*fn\s+(?P<name>\w+)"
)
# #[test], #[tokio::test], and so on.
_RUST_TEST_RE = re.compile(r"^#\s*\[\s*(?:\w+\s*::\s*)*test\b")
_RUST_IGNORE_RE = re.compile(r"^#\s*\[\s*(?:ignore\b|cfg_attr\s*\(.*\bignore\b)")


def _read_rust_attribute(lines: list[str], start: int) -> tuple[str, int]:
    """Return an attribute that may span lines, and the index of the line after it."""
    parts = []
    depth = 0
    i = start
    while i < len(lines):
        parts.append(lines[i].strip())
        depth += lines[i].count("[") - lines[i].count("]")
        i += 1
        if depth <= 0:
            break
    return " ".join(parts), i


def _rust_test_below(lines: list[str], tag_idx: int) -> FoundTest:
    attributes = []
    # Attributes may also come before the tag, as in #[test] then the tag.
    # Only one-line attributes are read in this direction.
    i = tag_idx - 1
    while i >= 0 and (lines[i].lstrip().startswith("#[") or COMMENT_RE.match(lines[i])):
        if lines[i].lstrip().startswith("#["):
            attributes.append(lines[i].strip())
        i -= 1
    i = tag_idx + 1
    while i < len(lines):
        if lines[i].lstrip().startswith("#"):
            attribute, i = _read_rust_attribute(lines, i)
            attributes.append(attribute)
        elif COMMENT_RE.match(lines[i]):
            i += 1
        else:
            break
    # #[ignore] excludes the tag even above a test the scan doesn't recognize.
    excluded_by = "ignore" if any(_RUST_IGNORE_RE.match(a) for a in attributes) else None
    fn = _RUST_FN_RE.match(lines[i]) if i < len(lines) else None
    if fn is None or not any(_RUST_TEST_RE.match(a) for a in attributes):
        return None, tag_idx, excluded_by
    return fn["name"], i, excluded_by


def scan_rust(path: str, source: bytes) -> Scan:
    return scan_comment_tags(path, source, _rust_test_below)


RUST = Language(globs=("*.rs",), marker=f"{TAG}:", scan=scan_rust)
