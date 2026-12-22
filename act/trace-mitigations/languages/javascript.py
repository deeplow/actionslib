"""Find tagged JS/TS tests: ``it``, ``test``, ``describe`` and ``suite`` calls."""

import re

from languages.comments import COMMENT_RE, FoundTest, scan_comment_tags
from languages.common import TAG, Language, Scan

_JS_TEST_RE = re.compile(
    r"^\s*(?P<fn>x?(?:it|test|describe)|suite)(?P<mods>(?:\s*\.\s*[A-Za-z]+)*)\s*\("
)
# Vitest modifiers that keep a test from counting. skipIf and runIf are
# conditional, and like pytest's skipif they always count as skipped.
_JS_EXCLUDING_MODS = ("skip", "todo", "fails", "skipIf", "runIf")
# Modifiers that take their own arguments before the title: it.each([...])("title")
_JS_CALL_MODS = ("each", "for", "skipIf", "runIf")
_JS_STRING_RE = re.compile(r"\s*(?P<q>['\"`])(?P<s>(?:\\.|(?!(?P=q)).)*)(?P=q)", re.S)


def _skip_balanced(text: str, start: int) -> int | None:
    """Return the index just past the ) that closes a ( already open at start."""
    depth = 1
    quote = None
    i = start
    while i < len(text):
        char = text[i]
        if quote:
            if char == "\\":
                i += 1
            elif char == quote:
                quote = None
        elif char in "'\"`":
            quote = char
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return None


def _js_title(text: str, mods: list[str]) -> str | None:
    """Return the test's title from the text just past ``it(`` (or ``it.each(``)."""
    pos = 0
    if any(mod in _JS_CALL_MODS for mod in mods):
        end = _skip_balanced(text, 0)
        match = re.compile(r"\s*\(").match(text, end) if end is not None else None
        if match is None:
            return None
        pos = match.end()
    match = _JS_STRING_RE.match(text, pos)
    return match["s"] if match else None


def _js_test_below(lines: list[str], tag_idx: int) -> FoundTest:
    i = tag_idx + 1
    while i < len(lines) and COMMENT_RE.match(lines[i]):
        i += 1
    call = _JS_TEST_RE.match(lines[i]) if i < len(lines) else None
    if call is None:
        return None, tag_idx, None
    mods = [m.strip() for m in call["mods"].split(".") if m.strip()]
    # Prettier may wrap the title onto the next line, and an it.each table can run
    # for dozens of lines before it.
    following = "\n".join([lines[i][call.end() :], *lines[i + 1 :]])
    name = _js_title(following, mods) or f"{call['fn']} at line {i + 1}"
    if call["fn"].startswith("x"):
        excluded_by = call["fn"]
    else:
        excluded_by = next((m for m in mods if m in _JS_EXCLUDING_MODS), None)
    return name, i, excluded_by


def scan_javascript(path: str, source: bytes) -> Scan:
    return scan_comment_tags(path, source, _js_test_below)


JAVASCRIPT = Language(
    globs=("*.js", "*.jsx", "*.mjs", "*.cjs", "*.ts", "*.tsx", "*.mts", "*.cts"),
    marker=f"{TAG}:",
    scan=scan_javascript,
)
