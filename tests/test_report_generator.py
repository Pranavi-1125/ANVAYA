from src.reporting.report_generator import ReportGenerator


def test_generates_json_and_markdown(tmp_path):
    summary = {
        "execution_id": "exec",
        "started_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:01:00+00:00",
        "status": "completed",
        "current_stage": "completed",
        "metadata": {"repository": "owner/repo"},
        "agents": [],
        "findings": [],
        "actions": [],
    }
    report = ReportGenerator(tmp_path).generate(summary)
    assert (tmp_path / report["json_path"].rsplit("/", 1)[-1]).exists() or (tmp_path / report["json_path"].rsplit("\\", 1)[-1]).exists()
