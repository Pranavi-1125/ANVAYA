import asyncio

from src.core.execution_manager import ExecutionManager


def test_bounded_parallel_execution():
    async def test():
        async def work(value):
            await asyncio.sleep(0)
            return value

        manager = ExecutionManager(max_workers=2)
        results = await manager.run_parallel({
            "one": lambda: work("1"),
            "two": lambda: work("2"),
        })
        return results

    assert asyncio.run(test()) == {"one": "1", "two": "2"}
