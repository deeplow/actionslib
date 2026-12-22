"""What every language's scan uses."""

import dataclasses
import re
from collections import Counter
from collections.abc import Callable
from typing import NamedTuple

TAG = "mitigates"

ID_RE = re.compile(r"MITIG(QW)?(\d+)")


@dataclasses.dataclass(frozen=True)
class TaggedTest:
    mitigation: str
    path: str
    test: str
    line: int
    # The skip, xfail, ignore, or similar marker that keeps this test from counting.
    excluded_by: str | None = None

    @property
    def covered(self) -> bool:
        return self.excluded_by is None


@dataclasses.dataclass(frozen=True)
class Problem:
    path: str
    line: int
    message: str


@dataclasses.dataclass
class Scan:
    commit: str = ""
    tests: list[TaggedTest] = dataclasses.field(default_factory=list)
    errors: list[Problem] = dataclasses.field(default_factory=list)
    # Problems worth showing that don't block a pull request.
    warnings: list[Problem] = dataclasses.field(default_factory=list)

    def covered_counts(self) -> Counter[str]:
        return Counter(t.mitigation for t in self.tests if t.covered)


class Language(NamedTuple):
    """How to find a language's tagged tests."""

    globs: tuple[str, ...]
    # Only files that contain this text are scanned.
    marker: str
    # Scans a file, given its path and contents.
    scan: Callable[[str, bytes], Scan]
