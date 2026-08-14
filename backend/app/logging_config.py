from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_FILE = LOG_DIR / "app.log"

_FMT = "%(asctime)s  %(levelname)-8s  %(name)s: %(message)s"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"

# Per-module levels — anything not listed inherits the root level (INFO)
_MODULE_LEVELS: dict[str, int] = {
    "backend.app.services.session_manager": logging.DEBUG,
    "backend.app.services.stt.whisper_local": logging.DEBUG,
    "backend.app.services.audio": logging.DEBUG,
    # Keep noisy third-party libs at WARNING
    "uvicorn.access": logging.WARNING,
    "httpx": logging.WARNING,
    "httpcore": logging.WARNING,
}


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(_FMT, datefmt=_DATE_FMT)

    # Rotating file: 5 MB per file, keep 5 backups → max ~25 MB
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(file_handler)
    root.addHandler(console_handler)

    for name, level in _MODULE_LEVELS.items():
        logging.getLogger(name).setLevel(level)

    logging.getLogger(__name__).info(
        "Logging initialised — file: %s", LOG_FILE
    )
