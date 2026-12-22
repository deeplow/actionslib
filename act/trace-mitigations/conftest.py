import re

import pytest

# The files in data/ are inputs for the scanner, not tests to run.
collect_ignore = ["unit/data", "e2e/data"]


def data_folder(path, function):
    return path.parent / "data" / function.__name__


def pytest_generate_tests(metafunc):
    """Run a test with a "case" argument once for each case in its data folder."""
    if "case" not in metafunc.fixturenames:
        return
    folder = data_folder(metafunc.definition.path, metafunc.function)
    names = [re.split(r"\.(?:base|head|expected)\b", path.name)[0] for path in folder.glob("*")]
    if not names:
        # Otherwise pytest would only skip the test, such as after renaming it.
        raise pytest.UsageError(f"no cases in {folder}")
    metafunc.parametrize("case", sorted(set(names)))


@pytest.fixture
def data(request):
    """The test's own data folder: data/<test function>, next to the test file."""
    return data_folder(request.path, request.function)
