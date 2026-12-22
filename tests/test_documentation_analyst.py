from src.agents.documentation_analyst import DocumentationAnalystAgent


def test_documentation_analyst_finds_missing_docstring_and_broken_link(tmp_path):
    (tmp_path / "README.md").write_text(
        "[missing](docs/missing.md)\n\nUse `MissingAPI` here.\n",
        encoding="utf-8",
    )
    (tmp_path / "example.py").write_text(
        "def public_function():\n"
        "    return 1\n",
        encoding="utf-8",
    )

    result = DocumentationAnalystAgent().run({"repository_path": str(tmp_path)})

    assert result["status"] == "warning"
    categories = {finding["finding_category"] for finding in result["findings"]}
    assert "missing-public-docstring" in categories
    assert "broken-relative-link" in categories
    assert "potentially-outdated-documentation" in categories
    for finding in result["findings"]:
        assert {"finding_id", "file_path", "finding_category", "severity",
                "description", "evidence", "recommended_action", "confidence"} <= finding.keys()
