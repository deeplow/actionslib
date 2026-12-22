import pytest

pytestmark = pytest.mark.xfail

@pytest.mark.mitigates("MITIG1")
def test_x():
    pass
