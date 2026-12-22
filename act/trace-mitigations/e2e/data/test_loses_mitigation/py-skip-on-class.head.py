import pytest

@pytest.mark.skip
class TestA:
    @pytest.mark.mitigates("MITIG1")
    def test_a(self):
        pass
