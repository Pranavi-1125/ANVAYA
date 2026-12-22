import pytest

from src.integrations.sonar_client import SonarClient, SonarUnavailable


def test_missing_configuration_is_unavailable():
    with pytest.raises(SonarUnavailable):
        SonarClient().quality_gate()
