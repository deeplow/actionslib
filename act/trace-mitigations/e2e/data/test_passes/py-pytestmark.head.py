import pytest

pytestmark = [pytest.mark.mitigates("MITIG56"), pytest.mark.slow]

@pytest.mark.mitigates("MITIG2")
class TestK:
    pytestmark = pytest.mark.mitigates("MITIG53")

    class TestNested:
        def test_k(self):
            pass
