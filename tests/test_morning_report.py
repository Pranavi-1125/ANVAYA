from src.reporting.report_generator import ReportGenerator


def test_morning_report_contains_required_sections(tmp_path):
    summary = {
        "execution_id": "morning",
        "started_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:01:00+00:00",
        "status": "completed",
        "current_stage": "completed",
        "metadata": {"repository": "owner/repo"},
        "agents": [],
        "findings": [],
        "actions": [],
        "omega": {"status": "disabled"},
        "tirion": {"status": "disabled"},
    }
    report = ReportGenerator(tmp_path).generate(summary, {"status": "unavailable"}, morning=True)
    markdown = (tmp_path / report["markdown_path"].rsplit("/", 1)[-1]).read_text(
        encoding="utf-8"
    ) if "/" in report["markdown_path"] else (tmp_path / report["markdown_path"].rsplit("\\", 1)[-1]).read_text(
        encoding="utf-8"
    )
    assert "Morning Report" in markdown
    assert "Outstanding human approvals" in markdown
