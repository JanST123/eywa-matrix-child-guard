"""Main entrypoint for the Matrix Child Guardian service."""

from __future__ import annotations

import argparse
import asyncio
import logging
import signal
import sys

from src.config import load_config
from src.guardian import MatrixGuardianService


def setup_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


async def async_main(config_path: str | None) -> int:
    try:
        config = load_config(config_path)
    except Exception as exc:  # noqa: BLE001
        print(f"[FATAL] Konfigurationsfehler: {exc}", file=sys.stderr)
        return 1

    setup_logging(config.storage.log_level)
    logger = logging.getLogger("matrix_guardian")
    logger.info(
        "Starte Matrix Child Guardian (Gemini Modell: %s, Familien: %d)",
        config.gemini.model,
        len(config.families),
    )

    service = MatrixGuardianService(config)
    loop = asyncio.get_running_loop()

    def _handle_signal() -> None:
        logger.info("Stopp-Signal empfangen, fahre Matrix Child Guardian herunter...")
        asyncio.create_task(service.stop())

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _handle_signal)
        except NotImplementedError:
            pass

    try:
        await service.start()
    finally:
        await service.stop()

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Matrix Child Guardian Service")
    parser.add_argument(
        "-c",
        "--config",
        default=None,
        help="Pfad zur config.yaml (Standard: config.yaml oder $GUARDIAN_CONFIG)",
    )
    args = parser.parse_args()
    sys.exit(asyncio.run(async_main(args.config)))


if __name__ == "__main__":
    main()
