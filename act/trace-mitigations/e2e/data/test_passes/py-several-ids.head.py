import pytest

@pytest.mark.parametrize("x", [1, 2])
@pytest.mark.mitigates("MITIG1", "MITIGQW12")
@pytest.mark.mitigates("MITIG2")
def test_x(x):
    pass
