import pytest

from src.core.pipeline import Workflow, WorkflowTask


def test_unknown_dependency_is_rejected():
    workflow = Workflow([WorkflowTask("A", "a", ("missing",))])
    with pytest.raises(ValueError):
        workflow.validate_dependencies()
