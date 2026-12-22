import pytest

@pytest.mark.mitigates("MITIG1")
def test_mitig1():
    pass

@pytest.mark.mitigates("MITIGQW12")
def test_mitigqw12():
    pass

@pytest.mark.mitigates("MITIG2")
def test_mitig2():
    pass
