import pytest

@pytest.mark.mitigates("MITIG1", "not-an-id")
def test_x():
    pass
