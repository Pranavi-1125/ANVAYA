import asyncio
from collections.abc import Awaitable, Callable
from typing import Any


class ExecutionManager:
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers

    async def run_parallel(
        self,
        tasks: dict[str, Callable[[], Awaitable[Any]]],
    ) -> dict[str, Any]:
        semaphore = asyncio.Semaphore(self.max_workers)

        async def protected(name: str, callback: Callable[[], Awaitable[Any]]) -> tuple[str, Any]:
            async with semaphore:
                try:
                    return name, await callback()
                except Exception as exc:
                    return name, exc

        results = await asyncio.gather(*(protected(name, callback) for name, callback in tasks.items()))
        return dict(results)
