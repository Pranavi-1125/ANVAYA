import pytest

from src.agents.agent_factory import AgentFactory
from src.agents.documentation_analyst import DocumentationAnalystAgent
from src.agents.documentation_updater import DocumentationUpdaterAgent
from src.agents.fix_verification_agent import FixVerificationAgent
from src.agents.test_reliability_analyst import TestReliabilityAnalystAgent


@pytest.mark.parametrize(
    ("name", "type_name"),
    [
        ("documentation-analyst", DocumentationAnalystAgent),
        ("documentation_updater", DocumentationUpdaterAgent),
        ("test_reliability", TestReliabilityAnalystAgent),
        ("fix", FixVerificationAgent),
    ],
)
def test_agent_factory(name, type_name):
    assert isinstance(AgentFactory.create(name), type_name)


def test_agent_factory_rejects_unknown_name():
    with pytest.raises(ValueError, match="Unknown agent"):
        AgentFactory.create("unknown")
