import pytest

@pytest.mark.mitigates("MITIG52")
def test_swap_disabled(host):
    pass

@pytest.mark.mitigates("MITIG2")
def test_apparmor(host):
    pass
