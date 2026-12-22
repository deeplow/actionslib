import pytest

@pytest.mark.mitigates("MITIG1")
@pytest.mark.skipif(IS_CI, reason="Skipping on CI")
def test_x():
    pass
