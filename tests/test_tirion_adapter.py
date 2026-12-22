from src.integrations.tirion_adapter import TirionAdapter


def test_tirion_is_disabled_by_default():
    adapter = TirionAdapter(enabled=False)
    assert adapter.status()["status"] == "disabled"


def test_missing_tirion_is_unavailable():
    adapter = TirionAdapter(enabled=True, executable="tirion-not-installed")
    status = adapter.status()
    assert status["status"] == "unavailable"
