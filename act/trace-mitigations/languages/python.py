"""Find ``@pytest.mark.mitigates("MITIG<n>")`` marks, using Python's own parser."""

import ast
from collections.abc import Iterable, Iterator

from languages.common import ID_RE, TAG, Language, Problem, Scan, TaggedTest

PYTEST_EXCLUDING_MARKS = ("skip", "skipif", "xfail")


def _pytest_marks(expr: ast.expr) -> Iterator[tuple[str, ast.Call | None]]:
    """Yield (name, call) for each ``pytest.mark.<name>`` in a decorator or pytestmark."""
    if isinstance(expr, (ast.List, ast.Tuple)):
        for element in expr.elts:
            yield from _pytest_marks(element)
        return
    call = expr if isinstance(expr, ast.Call) else None
    dotted = ast.unparse(call.func if call else expr)
    if dotted.startswith("pytest.mark."):
        yield dotted.removeprefix("pytest.mark."), call


def _read_marks(
    path: str, exprs: Iterable[ast.expr], errors: list[Problem]
) -> tuple[list[str], str | None]:
    """Return the mitigation IDs and the excluding mark (if any) in these marks.

    A mark that can't be parsed as a mitigation ID is reported as an error.
    """
    ids: list[str] = []
    excluded_by = None
    for expr in exprs:
        for name, call in _pytest_marks(expr):
            if name == TAG:
                args = call.args if call else []
                if not args:
                    line = (call or expr).lineno
                    errors.append(Problem(path, line, f"this {TAG} mark has no mitigation IDs"))
                for arg in args:
                    if (
                        isinstance(arg, ast.Constant)
                        and isinstance(arg.value, str)
                        and ID_RE.fullmatch(arg.value)
                    ):
                        ids.append(arg.value)
                    else:
                        errors.append(
                            Problem(
                                path,
                                arg.lineno,
                                f"not a mitigation ID (like MITIG1) in this {TAG} mark: "
                                f"{ast.unparse(arg)}",
                            )
                        )
            elif name in PYTEST_EXCLUDING_MARKS and excluded_by is None:
                excluded_by = name
    return ids, excluded_by


def _pytestmark(body: list[ast.stmt]) -> list[ast.expr]:
    return [
        stmt.value
        for stmt in body
        if isinstance(stmt, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in stmt.targets)
    ]


def _walk_python(
    path: str,
    body: list[ast.stmt],
    prefix: str,
    outer_ids: list[str],
    outer_excluded: str | None,
    result: Scan,
) -> None:
    # Marks on a module or class reach every test* function inside it, as they do
    # in pytest. A function's own marks apply to it whatever its name.
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            ids, excluded_by = _read_marks(path, node.decorator_list, result.errors)
            if node.name.startswith("test"):
                ids += outer_ids
            for mitigation in dict.fromkeys(ids):
                result.tests.append(
                    TaggedTest(
                        mitigation,
                        path,
                        prefix + node.name,
                        node.lineno,
                        excluded_by or outer_excluded,
                    )
                )
        elif isinstance(node, ast.ClassDef):
            ids, excluded_by = _read_marks(
                path, [*node.decorator_list, *_pytestmark(node.body)], result.errors
            )
            _walk_python(
                path,
                node.body,
                f"{prefix}{node.name}::",
                ids + outer_ids,
                excluded_by or outer_excluded,
                result,
            )


def scan_python(path: str, source: bytes) -> Scan:
    result = Scan()
    try:
        tree = ast.parse(source, filename=path)
    except (SyntaxError, ValueError) as e:
        line = getattr(e, "lineno", None) or 1
        result.errors.append(Problem(path, line, f"cannot parse this file: {e}"))
        return result
    ids, excluded_by = _read_marks(path, _pytestmark(tree.body), result.errors)
    _walk_python(path, tree.body, "", ids, excluded_by, result)
    return result


# Matching the mark rather than the bare word keeps prose in a file this Python can't
# parse from failing the scan.
PYTHON = Language(globs=("*.py",), marker=f"pytest.mark.{TAG}", scan=scan_python)
