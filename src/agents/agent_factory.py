"""Factory for constructing specialised ANVAYA agents."""

from src.agents.base_agent import BaseAgent


class AgentFactory:
    @staticmethod
    def create(agent_name: str) -> BaseAgent:
        normalized = agent_name.strip().lower().replace("-", "_").replace(" ", "_")
        if normalized in {"documentation_analyst", "documentationanalyst", "analyst"}:
            from src.agents.documentation_analyst import DocumentationAnalystAgent
            return DocumentationAnalystAgent()
        if normalized in {"documentation_updater", "documentationupdater", "updater"}:
            from src.agents.documentation_updater import DocumentationUpdaterAgent
            return DocumentationUpdaterAgent()
        if normalized in {"test_reliability_analyst", "testreliabilityanalyst", "test_reliability"}:
            from src.agents.test_reliability_analyst import TestReliabilityAnalystAgent
            return TestReliabilityAnalystAgent()
        if normalized in {"fix_verification", "fix_verification_agent", "fixverification", "fix"}:
            from src.agents.fix_verification_agent import FixVerificationAgent
            return FixVerificationAgent()
        raise ValueError(f"Unknown agent: {agent_name}")
