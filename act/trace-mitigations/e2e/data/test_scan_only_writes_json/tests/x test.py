import pytest

@pytest.mark.mitigates("MITIG52")
@pytest.mark.skip
def test_later():
    pass

@pytest.mark.mitigates("MITIG53")
def test_grsecurity():
    pass

@pytest.mark.mitigates("MITIGQW1")
def test_rpm_signed():
    pass
