from src.agents.fix_verification_agent import FixVerificationAgent


def test_fix_agent_generates_report_without_modifying_source(tmp_path):
    source = tmp_path / "module.py"
    source.write_text("def public_api():\n    return True\n", encoding="utf-8")
    result = FixVerificationAgent().run({
        "repository_path": str(tmp_path),
        "approved": False,
        "findings": [{
            "finding_id": "DOC-1",
            "file_path": "module.py",
            "finding_category": "missing-docstring",
            "severity": "medium",
            "description": "Missing public docstring",
            "evidence": "No docstring",
            "recommended_action": "Add a docstring",
            "confidence": 0.9,
        }],
    })
    assert result["status"] == "warning"
    assert "verification" in result["metadata"]
    assert result["metadata"]["verification"]["tests"] == "not_run"
    assert source.read_text(encoding="utf-8") == "def public_api():\n    return True\n"


def test_fix_agent_returns_failed_response_for_missing_repo():
    result = FixVerificationAgent().run({"repository_path": "does-not-exist"})
    assert result["status"] == "failed"
    assert "error" in result
