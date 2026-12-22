from src.agents.documentation_updater import DocumentationUpdaterAgent


def test_documentation_updater_dry_run_does_not_modify(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("# Project\n", encoding="utf-8")
    result = DocumentationUpdaterAgent().run({
        "repository_path": str(tmp_path),
        "mode": "DRY_RUN",
        "findings": [{
            "finding_category": "missing-doc",
            "description": "Add setup instructions.",
            "recommended_action": "Document setup.",
        }],
    })
    assert result["status"] == "success"
    assert "diff" in result["metadata"]
    assert readme.read_text(encoding="utf-8") == "# Project\n"


def test_documentation_updater_apply_requires_approval_and_creates_backup(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("# Project\n", encoding="utf-8")
    agent = DocumentationUpdaterAgent()
    context = {
        "repository_path": str(tmp_path),
        "mode": "APPLY",
        "approved": True,
        "findings": [{
            "finding_category": "missing-doc",
            "description": "Add setup instructions.",
            "recommended_action": "Document setup.",
        }],
    }
    result = agent.run(context)
    assert result["metadata"]["applied"] is True
    assert (tmp_path / "README.md.bak").read_text(encoding="utf-8") == "# Project\n"
    assert "Proposed Documentation Improvements" in readme.read_text(encoding="utf-8")


def test_documentation_updater_apply_without_approval_is_skipped(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("# Project\n", encoding="utf-8")
    result = DocumentationUpdaterAgent().run({
        "repository_path": str(tmp_path),
        "mode": "APPLY",
        "approved": False,
    })
    assert result["status"] == "skipped"
    assert result["metadata"]["applied"] is False
