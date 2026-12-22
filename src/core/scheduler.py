import asyncio
import signal
from collections.abc import Callable
from datetime import datetime
from zoneinfo import ZoneInfo


class Scheduler:
    def __init__(self, timezone_name: str = "Asia/Kolkata"):
        self.timezone = ZoneInfo(timezone_name)
        self.running = False
        self._task: asyncio.Task | None = None

    def now(self) -> datetime:
        return datetime.now(self.timezone)

    async def run_periodic(
        self,
        interval_seconds: float,
        callback: Callable,
        duration_seconds: float | None = None,
    ) -> None:
        self.running = True
        loop = asyncio.get_running_loop()
        deadline = loop.time() + duration_seconds if duration_seconds is not None else None

        async def stop_on_signal() -> None:
            pass

        try:
            while self.running:
                if deadline is not None and loop.time() >= deadline:
                    break
                result = callback()
                if asyncio.iscoroutine(result):
                    await result
                await asyncio.sleep(min(interval_seconds, 1 if duration_seconds == 0 else interval_seconds))
        except asyncio.CancelledError:
            raise

    def stop(self) -> None:
        self.running = False
