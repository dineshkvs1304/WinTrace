import logging
import platform

from wintrace import __version__
from wintrace.config import settings
from wintrace.logging_setup import configure_logging


def main() -> None:
    configure_logging()
    logger = logging.getLogger("wintrace")

    if platform.system() != "Windows":
        logger.error("WinTrace requires Windows.")
        raise SystemExit(1)

    logger.info("Starting WinTrace %s", __version__)
    logger.info("Operating system: %s", platform.platform())
    logger.info("Database path: %s", settings.database_path)
    logger.info("Sampling interval: %.1f seconds", settings.sample_interval_seconds)
    logger.info("Data retention: %d days", settings.retention_days)
    logger.info("Application configuration initialized successfully")


if __name__ == "__main__":
    main()
