import asyncio

from src.core.scheduler import Scheduler


def test_scheduler_stops():
    async def test():
        scheduler = Scheduler()
        count = 0

        async def callback():
            nonlocal count
            count += 1

        await scheduler.run_periodic(0.001, callback, duration_seconds=0.005)
        return count

    assert asyncio.run(test()) >= 1
