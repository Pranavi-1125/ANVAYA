from dataclasses import dataclass, field


@dataclass
class WorkflowTask:
    name: str
    stage: str
    depends_on: tuple[str, ...] = ()
    parallel_group: str | None = None


@dataclass
class Workflow:
    tasks: list[WorkflowTask] = field(default_factory=list)

    def task_names(self) -> list[str]:
        return [task.name for task in self.tasks]

    def validate_dependencies(self) -> None:
        names = set(self.task_names())
        for task in self.tasks:
            unknown = set(task.depends_on) - names
            if unknown:
                raise ValueError(f"Task {task.name} has unknown dependencies: {sorted(unknown)}")


def default_workflow() -> Workflow:
    return Workflow([
        WorkflowTask("repository_initialisation", "repository_initialisation"),
        WorkflowTask("github_repository_inspection", "github_repository_inspection",
                     ("repository_initialisation",)),
        WorkflowTask("Documentation Analyst", "documentation_analysis",
                     ("github_repository_inspection",), "analysis"),
        WorkflowTask("Test Reliability Analyst", "test_reliability_analysis",
                     ("github_repository_inspection",), "analysis"),
        WorkflowTask("Documentation Updater", "documentation_update",
                     ("Documentation Analyst",)),
        WorkflowTask("tirion_patch_generation", "tirion_patch_generation",
                     ("Documentation Updater",)),
        WorkflowTask("Fix and Verification Agent", "fix_and_verification",
                     ("Test Reliability Analyst", "Documentation Updater", "tirion_patch_generation")),
        WorkflowTask("sonarqube_quality_analysis", "sonarqube_quality_analysis",
                     ("Fix and Verification Agent",)),
        WorkflowTask("result_collection", "result_collection",
                     ("sonarqube_quality_analysis",)),
        WorkflowTask("report_generation", "report_generation",
                     ("result_collection",)),
    ])
