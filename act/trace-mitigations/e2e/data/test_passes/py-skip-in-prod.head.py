import pytest

@pytest.mark.skip_in_prod
@pytest.mark.mitigates("MITIG1")
def test_x():
    pass
