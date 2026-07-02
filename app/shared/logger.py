"""Structured logging with key=value format.

Per system-config-ops-doc-part2.md §6:
- Format: timestamp=... level=... event=... message=...
- Output: stdout + file (logs/app.log)
- Required fields: timestamp (ISO 8601 local), level, event, message
"""

import logging
import os
import sys
from typing import Optional


def setup_logger(
    name: str = "ai-roundtable",
    level: Optional[str] = None,
    log_file: Optional[str] = None,
) -> logging.Logger:
    """Configure structured logger with key=value format.

    Outputs to both stdout and file (if log_file is set).

    Args:
        name: Logger name.
        level: Log level. Defaults to INFO.
        log_file: Path to log file. Defaults to logs/app.log.

    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger(name)

    # Avoid duplicate handlers on re-configuration
    if logger.handlers:
        logger.handlers.clear()

    log_level = getattr(logging, (level or "INFO").upper(), logging.INFO)
    logger.setLevel(log_level)

    # Structured format: timestamp=... level=... event=... message=...
    formatter = logging.Formatter(
        fmt="timestamp=%(asctime)s level=%(levelname)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # Stdout handler
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(log_level)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    # File handler
    file_path = log_file or "logs/app.log"
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    file_handler = logging.FileHandler(file_path, encoding="utf-8")
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "ai-roundtable") -> logging.Logger:
    """Get or create a logger instance.

    Args:
        name: Logger name.

    Returns:
        Logger instance.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logger(name)
    return logger
