"""Command line entry point for the CEX second-tick collector."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import signal
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - optional dependency
    yaml = None  # type: ignore[assignment]

from .collector import TickCollector
from .config import StorageConfig, build_exchange_configs

logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect second-level ticks from CEX exchanges using ccxt")
    parser.add_argument("config", type=Path, help="Path to a JSON or YAML configuration file")
    parser.add_argument("--log-level", default="INFO", help="Logging level (default: INFO)")
    return parser.parse_args(argv)


def load_config(path: Path) -> dict[str, Any]:
    data = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        if yaml is None:
            raise RuntimeError("PyYAML is required to parse YAML configuration files")
        return yaml.safe_load(data)
    return json.loads(data)


async def run_from_config(config: dict[str, Any]) -> None:
    logging.getLogger("ccxt").setLevel(logging.WARNING)
    storage_settings = config.get("storage")
    if not storage_settings:
        raise ValueError("Configuration must define a 'storage' section")
    storage_config = StorageConfig(
        backend=storage_settings["backend"],
        options=storage_settings.get("options", {}),
    )
    storage = storage_config.create_storage()
    poll_interval = float(config.get("poll_interval", 1.0))
    exchanges = config.get("exchanges")
    if not exchanges:
        raise ValueError("Configuration must define an 'exchanges' section")
    exchange_configs = build_exchange_configs(exchanges)

    collector = TickCollector(storage=storage, poll_interval=poll_interval)
    loop = asyncio.get_running_loop()

    stop_event = asyncio.Event()

    def _request_stop() -> None:
        logger.info("Stop signal received, shutting down collector")
        collector.request_stop()
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _request_stop)
        except NotImplementedError:  # pragma: no cover - platform dependent
            pass

    run_task = asyncio.create_task(collector.run(exchange_configs))
    stop_task = asyncio.create_task(stop_event.wait())

    try:
        done, _ = await asyncio.wait({run_task, stop_task}, return_when=asyncio.FIRST_COMPLETED)

        if run_task in done:
            exc = run_task.exception()
            if exc:
                raise exc
    finally:
        collector.request_stop()
        stop_task.cancel()
        await asyncio.gather(run_task, stop_task, return_exceptions=True)
        await storage.close()


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))
    config = load_config(args.config)
    try:
        asyncio.run(run_from_config(config))
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received, exiting")


if __name__ == "__main__":
    main()
