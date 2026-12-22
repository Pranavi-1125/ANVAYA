import argparse
import asyncio

from src.config.logging_config import configure_logging
from src.config.settings import Settings
from src.core.autonomous_runner import run_autonomous_cycle


async def main_async(args: argparse.Namespace) -> None:
    configure_logging()
    settings = Settings.load()
    if args.duration is not None:
        settings = Settings(
            **{**settings.__dict__, "autonomous_duration_seconds": args.duration}
        )
    await run_autonomous_cycle(settings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ANVAYA infrastructure runner")
    parser.add_argument("--duration", type=float, default=None, help="Test duration in seconds")
    args = parser.parse_args()
    asyncio.run(main_async(args))
