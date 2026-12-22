import pytest

@pytest.mark.mitigates("MITIG1")
@pytest.mark.skip(reason="broken")
def test_x():
    pass
