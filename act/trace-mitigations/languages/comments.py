"""Find ``// mitigates: MITIG<n>`` comments, for languages that use them.

The standard library can't parse these languages, so the scan works line by line: only
comments, more tags, and (in Rust) attributes may sit between a tag and its test.
"""

import re
from collections.abc import Callable

from languages.common import ID_RE, TAG, Problem, Scan, TaggedTest

COMMENT_RE = re.compile(r"^\s*(?://|/\*|\*)")
_COMMENT_TAG_RE = re.compile(rf"^\s*(?://+!?|/\*+!?|\*)\s*{TAG}:(?P<ids>.*?)(?:\*/)?\s*$")

# the test's name, its line index, and the skip or similar marker that excludes it, if any.
FoundTest = tuple[str | None, int, str | None]


def scan_comment_tags(
    path: str, source: bytes, test_below: Callable[[list[str], int], FoundTest]
) -> Scan:
    """Find the tags in a file, using test_below(lines, tag_idx) to find the test each one tags."""
    lines = source.decode("utf-8", errors="replace").splitlines()
    result = Scan()
    for i, line in enumerate(lines):

        # Find a tag
        tag = _COMMENT_TAG_RE.match(line)
        if not tag:
            continue

        # Sanity check the tag
        values = [value for value in re.split(r"[\s,]+", tag["ids"]) if value]
        ids = [value for value in values if ID_RE.fullmatch(value)]
        if not values:
            result.errors.append(Problem(path, i + 1, f"this {TAG}: tag has no mitigation IDs"))
        if len(ids) < len(values):
            bad = ", ".join(value for value in values if value not in ids)
            result.errors.append(
                Problem(path, i + 1, f"not a mitigation ID (like MITIG1) in this {TAG}: tag: {bad}")
            )

        # Find the test it tags
        name, index, excluded_by = test_below(lines, i)
        if name is None:
            # The tag still counts, but add a warning about not finding a test
            name = f"tag at line {i + 1}"
            result.warnings.append(
                Problem(
                    path,
                    i + 1,
                    f"no recognized test directly below this {TAG}: tag (a #[test]-style "
                    f'fn, or an it, test, describe, or suite call), so it counts as "{name}"',
                )
            )

        for mitigation in ids:
            result.tests.append(TaggedTest(mitigation, path, name, index + 1, excluded_by))

    # Drop repeats, such as the same ID tagged twice above one test.
    result.tests = list(dict.fromkeys(result.tests))
    return result
