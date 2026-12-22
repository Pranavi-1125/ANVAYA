from src.agents.test_reliability_analyst import TestReliabilityAnalystAgent


def test_reliability_agent_discovers_real_passing_test(tmp_path):
    test_file = tmp_path / "test_example.py"
    test_file.write_text("def test_stable():\n    assert True\n", encoding="utf-8")
    result = TestReliabilityAnalystAgent().run({
        "repository_path": str(tmp_path),
        "repeated_runs": 2,
        "timeout_seconds": 30,
        "slow_threshold_seconds": 100.0,
    })
    assert result["status"] == "success"
    report = result["metadata"]["test_reports"][0]
    assert report["test_name"] == "test_stable"
    assert report["execution_count"] == 2
    assert report["pass_count"] == 2
    assert report["reliability_classification"] == "stable"


def test_reliability_agent_classifies_inconsistent_results(monkeypatch):
    agent = TestReliabilityAnalystAgent()
    monkeypatch.setattr(agent, "_discover", lambda root: [root / "test_sample.py"])
    monkeypatch.setattr(agent, "_test_names", lambda path: ["test_mixed"])
    outcomes = iter([
        {"outcome": "pass", "duration": 0.1, "failure": ""},
        {"outcome": "fail", "duration": 0.1, "failure": "assertion failed"},
    ])
    monkeypatch.setattr(agent, "_execute", lambda *args: next(outcomes))
    result = agent.run({"repository_path": ".", "repeated_runs": 2})
    report = result["metadata"]["test_reports"][0]
    assert report["reliability_classification"] == "potentially_flaky"
