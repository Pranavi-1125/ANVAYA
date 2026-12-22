"""Authenticated local HTTP API for ANVAYA maintenance executions."""

from __future__ import annotations

import asyncio
import hmac
import logging
import os
import uuid
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from src.config.settings import Settings
from src.core.orchestrator import Orchestrator

logger = logging.getLogger("anvaya.api")


class ExecutionRequest(BaseModel):
    """Options for starting a maintenance run."""

    repeated_runs: int = Field(default=3, ge=1, le=5)


def create_app(orchestrator: Orchestrator | None = None, api_token: str | None = None) -> FastAPI:
    """Create the API application, optionally using injected test dependencies."""

    settings = Settings.load()
    runner = orchestrator or Orchestrator(settings)
    tasks: dict[str, asyncio.Task[Any]] = {}
    active_execution: str | None = None

    async def authorize(authorization: str | None = Header(default=None)) -> None:
        expected = api_token if api_token is not None else os.getenv("ANVAYA_API_TOKEN", "")
        if not expected:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="ANVAYA_API_TOKEN is not configured",
            )
        supplied = authorization or ""
        if not hmac.compare_digest(supplied, f"Bearer {expected}"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid bearer token",
                headers={"WWW-Authenticate": "Bearer"},
            )

    app = FastAPI(title="ANVAYA API", version="0.1.0")
    app.state.orchestrator = runner
    app.state.execution_tasks = tasks

    async def run_execution(execution_id: str, repeated_runs: int) -> None:
        nonlocal active_execution
        try:
            await asyncio.to_thread(
                asyncio.run,
                runner.execute(
                    execution_id,
                    context={"repeated_runs": repeated_runs},
                ),
            )
        except Exception:
            logger.exception("Execution %s failed in background", execution_id)
            runner.state.update_execution(execution_id, status="failed", current_stage="failed")
        finally:
            if active_execution == execution_id:
                active_execution = None

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "anvaya"}

    @app.post("/executions", status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(authorize)])
    async def start_execution(request: ExecutionRequest) -> dict[str, str]:
        nonlocal active_execution
        if active_execution is not None:
            task = tasks.get(active_execution)
            if task is not None and not task.done():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An ANVAYA execution is already running",
                )

        execution_id = str(uuid.uuid4())
        runner.state.create_execution(
            execution_id,
            {
                "repository": settings.repository or "local working directory",
                "backend": "local",
                "requested_via": "http_api",
            },
        )
        active_execution = execution_id
        tasks[execution_id] = asyncio.create_task(run_execution(execution_id, request.repeated_runs))
        return {
            "execution_id": execution_id,
            "status": "accepted",
            "status_url": f"/executions/{execution_id}",
        }

    @app.get("/executions/{execution_id}", dependencies=[Depends(authorize)])
    async def get_execution(execution_id: str) -> dict[str, Any]:
        summary = runner.state.execution_summary(execution_id)
        if not summary:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")
        return summary

    @app.post("/executions/{execution_id}/cancel", dependencies=[Depends(authorize)])
    async def cancel_execution(execution_id: str) -> dict[str, str]:
        task = tasks.get(execution_id)
        if task is None or task.done():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Execution is not active in this API process",
            )
        runner.cancel()
        return {"execution_id": execution_id, "status": "cancellation_requested"}

    return app


app = create_app()
