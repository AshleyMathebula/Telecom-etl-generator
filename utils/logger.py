"""
utils/logger.py

Purpose
-------
Centralized logging utility for the entire project.

Responsibilities
----------------
- Configure consistent logging output across all modules.
- Log messages to both a file ('logs/activity.log') and the console.
- Apply a standard format with timestamp, level, and module name.
- Ensure idempotency: repeated calls do not duplicate handlers.

Example
-------
    from utils.logger import setup_logger

    logger = setup_logger("excel_handler")
    logger.info("Excel file processed successfully.")
"""

import logging
import os
from typing import Optional

# Directory and file configuration
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "activity.log")


def setup_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Create and configure a logger instance.

    Args:
        name (str, optional): Logger name (typically module name).

    Returns:
        logging.Logger: Configured logger instance.

    Behavior
    --------
    - Ensures log directory exists.
    - Prevents duplicate handlers on repeated initialization.
    - Logs to both file and console.
    - Uses a consistent format across the project.
    """
    # Ensure log directory exists
    os.makedirs(LOG_DIR, exist_ok=True)

    # Create or retrieve logger
    logger = logging.getLogger(name)

    # Prevent duplicate handlers
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    # Standard log format
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] - %(message)s",
        "%Y-%m-%d %H:%M:%S",
    )

    # File handler
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger