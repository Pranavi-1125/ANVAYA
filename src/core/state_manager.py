import json
import sqlite3
import threading
from contextlib import closing
from pathlib import Path
from typing import Any

from src.core.models import utcnow


class StateManager:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def initialize(self) -> None:
        with self._lock, closing(self._connect()) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS executions (
                    id TEXT PRIMARY KEY,
                    started_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_stage TEXT,
                    metadata TEXT NOT NULL DEFAULT '{}'
                );
                CREATE TABLE IF NOT EXISTS agent_runs (
                    id TEXT PRIMARY KEY,
                    execution_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    result TEXT,
                    error TEXT,
                    FOREIGN KEY(execution_id) REFERENCES executions(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS findings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(execution_id) REFERENCES executions(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(execution_id) REFERENCES executions(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    completed_agents TEXT NOT NULL,
                    data TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(execution_id) REFERENCES executions(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    path TEXT,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(execution_id) REFERENCES executions(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS execution_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    value REAL NOT NULL,
                    recorded_at TEXT NOT NULL,
                    FOREIGN KEY(execution_id) REFERENCES executions(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_agent_runs_execution ON agent_runs(execution_id);
                CREATE INDEX IF NOT EXISTS idx_checkpoints_execution ON checkpoints(execution_id);
                """
            )
            connection.commit()

    def create_execution(self, execution_id: str, metadata: dict[str, Any] | None = None) -> None:
        now = utcnow()
        with self._lock, closing(self._connect()) as connection:
            connection.execute(
                "INSERT INTO executions(id, started_at, updated_at, status, current_stage, metadata) VALUES (?, ?, ?, ?, ?, ?)",
                (execution_id, now, now, "running", "repository_initialisation", json.dumps(metadata or {})),
            )
            connection.commit()

    def update_execution(self, execution_id: str, **fields: Any) -> None:
        allowed = {"status", "current_stage", "metadata"}
        values = {key: value for key, value in fields.items() if key in allowed}
        if not values:
            return
        sets = []
        params: list[Any] = []
        for key, value in values.items():
            sets.append(f"{key} = ?")
            params.append(json.dumps(value) if key == "metadata" else value)
        sets.append("updated_at = ?")
        params.append(utcnow())
        params.append(execution_id)
        with self._lock, closing(self._connect()) as connection:
            connection.execute(f"UPDATE executions SET {', '.join(sets)} WHERE id = ?", params)
            connection.commit()

    def record_agent_run(self, execution_id: str, agent_name: str, run_id: str, status: str,
                         result: dict[str, Any] | None = None, error: str | None = None,
                         finished: bool = True) -> None:
        now = utcnow()
        with self._lock, closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO agent_runs(id, execution_id, agent_name, status, started_at, finished_at, result, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET status=excluded.status, finished_at=excluded.finished_at,
                result=excluded.result, error=excluded.error
                """,
                (run_id, execution_id, agent_name, status, now, now if finished else None,
                 json.dumps(result) if result is not None else None, error),
            )
            connection.commit()

    def add_findings(self, execution_id: str, agent_name: str, findings: list[dict[str, Any]]) -> None:
        now = utcnow()
        with self._lock, closing(self._connect()) as connection:
            connection.executemany(
                "INSERT INTO findings(execution_id, agent_name, data, created_at) VALUES (?, ?, ?, ?)",
                [(execution_id, agent_name, json.dumps(item), now) for item in findings],
            )
            connection.commit()

    def add_actions(self, execution_id: str, agent_name: str, actions: list[dict[str, Any]]) -> None:
        now = utcnow()
        with self._lock, closing(self._connect()) as connection:
            connection.executemany(
                "INSERT INTO actions(execution_id, agent_name, data, created_at) VALUES (?, ?, ?, ?)",
                [(execution_id, agent_name, json.dumps(item), now) for item in actions],
            )
            connection.commit()

    def checkpoint(self, execution_id: str, stage: str, completed_agents: list[str],
                   data: dict[str, Any] | None = None) -> None:
        with self._lock, closing(self._connect()) as connection:
            connection.execute(
                "INSERT INTO checkpoints(execution_id, stage, completed_agents, data, created_at) VALUES (?, ?, ?, ?, ?)",
                (execution_id, stage, json.dumps(completed_agents), json.dumps(data or {}), utcnow()),
            )
            connection.commit()

    def latest_checkpoint(self, execution_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM checkpoints WHERE execution_id=? ORDER BY id DESC LIMIT 1",
                (execution_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "stage": row["stage"],
            "completed_agents": json.loads(row["completed_agents"]),
            "data": json.loads(row["data"]),
            "created_at": row["created_at"],
        }

    def completed_agents(self, execution_id: str) -> list[str]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT DISTINCT agent_name FROM agent_runs WHERE execution_id=? AND status IN ('success', 'warning', 'skipped')",
                (execution_id,),
            ).fetchall()
        return [row["agent_name"] for row in rows]

    def execution_summary(self, execution_id: str) -> dict[str, Any]:
        with closing(self._connect()) as connection:
            execution = connection.execute("SELECT * FROM executions WHERE id=?", (execution_id,)).fetchone()
            runs = connection.execute(
                "SELECT * FROM agent_runs WHERE execution_id=? ORDER BY started_at", (execution_id,)
            ).fetchall()
            findings = connection.execute(
                "SELECT * FROM findings WHERE execution_id=?", (execution_id,)
            ).fetchall()
            actions = connection.execute(
                "SELECT * FROM actions WHERE execution_id=?", (execution_id,)
            ).fetchall()
        if execution is None:
            return {}
        return {
            "execution_id": execution_id,
            "started_at": execution["started_at"],
            "updated_at": execution["updated_at"],
            "status": execution["status"],
            "current_stage": execution["current_stage"],
            "metadata": json.loads(execution["metadata"]),
            "agents": [
                {
                    "agent": row["agent_name"],
                    "status": row["status"],
                    "started_at": row["started_at"],
                    "finished_at": row["finished_at"],
                    "result": json.loads(row["result"]) if row["result"] else None,
                    "error": row["error"],
                }
                for row in runs
            ],
            "findings": [json.loads(row["data"]) for row in findings],
            "actions": [json.loads(row["data"]) for row in actions],
        }

    def list_executions(self, limit: int = 20) -> list[dict[str, Any]]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT id, started_at, updated_at, status, current_stage FROM executions ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def incomplete_executions(self) -> list[str]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT id FROM executions WHERE status IN ('running', 'recovering')"
            ).fetchall()
        return [row["id"] for row in rows]

    def record_metric(self, execution_id: str, name: str, value: float) -> None:
        with closing(self._connect()) as connection:
            connection.execute(
                "INSERT INTO execution_metrics(execution_id, name, value, recorded_at) VALUES (?, ?, ?, ?)",
                (execution_id, name, value, utcnow()),
            )
            connection.commit()
