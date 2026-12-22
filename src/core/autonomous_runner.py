import asyncio
import uuid

from src.config.settings import Settings
from src.core.orchestrator import Orchestrator
from src.core.scheduler import Scheduler


async def run_autonomous_cycle(settings: Settings | None = None,
                               orchestrator: Orchestrator | None = None) -> dict:
    settings = settings or Settings.load()
    orchestrator = orchestrator or Orchestrator(settings)
    scheduler = Scheduler()
    deadline = asyncio.get_running_loop().time() + settings.autonomous_duration_seconds
    last_result: dict = {}

    while scheduler.running is False or asyncio.get_running_loop().time() < deadline:
        scheduler.running = True
        for execution_id in orchestrator.recovery.recoverable_executions():
            last_result = await orchestrator.execute(execution_id, resume=True)
        execution_id = str(uuid.uuid4())
        last_result = await orchestrator.execute(execution_id)
        if asyncio.get_running_loop().time() >= deadline:
            break
        if settings.poll_interval_seconds > 0:
            await asyncio.sleep(min(settings.poll_interval_seconds,
                                    max(0, deadline - asyncio.get_running_loop().time())))
        if asyncio.get_running_loop().time() >= deadline:
            break
    scheduler.stop()
    return last_result
