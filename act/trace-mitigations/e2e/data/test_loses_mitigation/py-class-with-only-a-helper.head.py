import pytest

@pytest.mark.mitigates("MITIG1")
class TestK:
    def helper(self):
        pass
