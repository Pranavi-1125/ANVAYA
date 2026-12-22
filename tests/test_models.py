import pytest

from src.core.models import AgentResult


def test_valid_agent_result():
    result = AgentResult.validate("Test Agent", {
        "agent": "Test Agent",
        "status": "warning",
        "findings": [{"type": "example"}],
        "recommendations": [],
        "actions_taken": [],
        "metadata": {},
    })
    assert result.status.value == "warning"
    assert len(result.findings) == 1


@pytest.mark.parametrize("payload", [None, [], {"status": "unknown"}, {"status": "success", "findings": "bad"}])
def test_invalid_agent_result(payload):
    with pytest.raises(ValueError):
        AgentResult.validate("Test Agent", payload)
