import pytest

@pytest.mark.mitigates("MITIG56")
def test_mitig56():
    pass

@pytest.mark.mitigates("MITIG2")
def test_mitig2():
    pass

@pytest.mark.mitigates("MITIG53")
def test_mitig53():
    pass
