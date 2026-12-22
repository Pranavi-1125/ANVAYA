import pytest

from src.agents.base_agent import BaseAgent
from src.core.ai_provider import OpenAICompatibleProvider


class StubAgent(BaseAgent):
    def run(self, context):
        self.validate_context(context)
        return self.success(metadata={"ok": True})


def test_base_agent_standard_response():
    result = StubAgent("StubAgent").run({})
    assert result["agent"] == "StubAgent"
    assert result["status"] == "success"
    assert result["findings"] == []
    assert result["recommendations"] == []
    assert result["actions_taken"] == []
    assert result["metadata"] == {"ok": True}


def test_base_agent_rejects_non_dict_context():
    with pytest.raises(TypeError):
        StubAgent("Stub").validate_context([])


def test_ai_provider_requires_explicit_api_key(monkeypatch):
    monkeypatch.delenv("ANVAYA_AI_API_KEY", raising=False)
    provider = OpenAICompatibleProvider(api_key="")
    with pytest.raises(RuntimeError, match="ANVAYA_AI_API_KEY"):
        provider.complete("Hello")
