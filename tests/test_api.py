import asyncio
import time

from fastapi.testclient import TestClient

from src.api import create_app


class InMemoryState:
    def __init__(self):
        self.executions = {}

    def create_execution(self, execution_id, metadata):
        self.executions[execution_id] = {
            "execution_id": execution_id,
            "status": "running",
            "metadata": metadata,
        }

    def update_execution(self, execution_id, **fields):
        self.executions[execution_id].update(fields)

    def execution_summary(self, execution_id):
        return self.executions.get(execution_id, {})


class FakeOrchestrator:
    def __init__(self):
        self.state = InMemoryState()
        self.cancelled = False

    async def execute(self, execution_id, context=None):
        await asyncio.sleep(0.05)
        self.state.update_execution(execution_id, status="completed")
        return self.state.execution_summary(execution_id)

    def cancel(self):
        self.cancelled = True


def test_api_health_is_public():
    client = TestClient(create_app(FakeOrchestrator(), api_token="secret"))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "anvaya"}


def test_api_requires_bearer_token():
    client = TestClient(create_app(FakeOrchestrator(), api_token="secret"))
    response = client.post("/executions", json={})
    assert response.status_code == 401


def test_api_starts_and_reports_execution():
    orchestrator = FakeOrchestrator()
    client = TestClient(create_app(orchestrator, api_token="secret"))
    headers = {"Authorization": "Bearer secret"}

    response = client.post("/executions", headers=headers, json={"repeated_runs": 2})

    assert response.status_code == 202
    execution_id = response.json()["execution_id"]
    deadline = time.monotonic() + 2
    summary = None
    while time.monotonic() < deadline:
        summary = client.get(f"/executions/{execution_id}", headers=headers)
        if summary.json().get("status") == "completed":
            break
        time.sleep(0.01)
    assert summary is not None
    assert summary.status_code == 200
    assert summary.json()["status"] == "completed"


def test_api_validates_repeated_runs():
    client = TestClient(create_app(FakeOrchestrator(), api_token="secret"))
    response = client.post(
        "/executions",
        headers={"Authorization": "Bearer secret"},
        json={"repeated_runs": 6},
    )
    assert response.status_code == 422
