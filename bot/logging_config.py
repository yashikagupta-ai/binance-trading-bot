"""
logging_config.py — Centralized logging setup.
"""

import logging
import logging.handlers
import os
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_FILE = LOG_DIR / "trading_bot.log"

_configured = False


def setup_logging(log_level_file: int = logging.DEBUG, log_level_console: int = logging.WARNING):
    """Call once at app startup to wire up handlers."""
    global _configured
    if _configured:
        return
    _configured = True

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler — 5 MB per file, keep 3 backups
    fh = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    fh.setLevel(log_level_file)
    fh.setFormatter(fmt)

    # Console handler — only warnings + errors so output stays clean
    ch = logging.StreamHandler()
    ch.setLevel(log_level_console)
    ch.setFormatter(fmt)

    root.addHandler(fh)
    root.addHandler(ch)


def get_logger(name: str) -> logging.Logger:
    """Return a module-level logger (call setup_logging first)."""
    return logging.getLogger(name)
