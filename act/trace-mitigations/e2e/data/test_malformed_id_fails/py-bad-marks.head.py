import pytest

@pytest.mark.mitigates
@pytest.mark.mitigates()
@pytest.mark.mitigates("MITG5", SOME_ID, "MITIG1")
def test_x():
    pass
