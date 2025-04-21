"""
Logger Configuration
日誌管理器

Following Linus philosophy:
- Simple: Use Python's built-in logging
- Practical: File rotation, different levels
- Debug-friendly: Verbose logging for troubleshooting
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler


# ==================== Logger Configuration ====================

def setup_logger(app=None, log_level=logging.DEBUG):
    """
    Setup application logger

    Args:
        app: Flask app (optional)
        log_level: Logging level (default: DEBUG)

    Returns:
        Logger instance
    """
    # Get logger
    logger = logging.getLogger("KAI_Mind")
    logger.setLevel(log_level)

    # Clear existing handlers
    logger.handlers.clear()

    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt='[%(asctime)s] %(levelname)s in %(module)s (%(funcName)s:%(lineno)d): %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    simple_formatter = logging.Formatter(
        fmt='%(levelname)s: %(message)s'
    )

    # ==================== Console Handler ====================
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)

    # ==================== File Handler (with rotation) ====================
    log_dir = Path(__file__).parent.parent / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "app.log"

    file_handler = RotatingFileHandler(
        filename=str(log_file),
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,  # Keep 5 backup files
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)

    # ==================== Error Log File ====================
    error_log_file = log_dir / "error.log"

    error_handler = RotatingFileHandler(
        filename=str(error_log_file),
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_formatter)
    logger.addHandler(error_handler)

    # ==================== Flask Integration ====================
    if app:
        # Set Flask's logger to use our handlers
        app.logger.handlers = logger.handlers
        app.logger.setLevel(log_level)

    logger.info("Logger initialized successfully")
    return logger


# ==================== Convenience Functions ====================

def get_logger():
    """Get application logger"""
    return logging.getLogger("KAI_Mind")


def log_debug(message):
    """Log debug message"""
    get_logger().debug(message)


def log_info(message):
    """Log info message"""
    get_logger().info(message)


def log_warning(message):
    """Log warning message"""
    get_logger().warning(message)


def log_error(message, exc_info=False):
    """
    Log error message

    Args:
        message: Error message
        exc_info: Include exception traceback (default: False)
    """
    get_logger().error(message, exc_info=exc_info)


def log_exception(message):
    """
    Log exception with full traceback

    Use inside except block:
        try:
            ...
        except Exception:
            log_exception("Failed to process ticket")
    """
    get_logger().exception(message)


# ==================== Context Logging ====================

class LogContext:
    """
    Context manager for logging operations

    Example:
        with LogContext("Processing ticket batch"):
            process_tickets()
    """

    def __init__(self, operation_name):
        self.operation_name = operation_name
        self.logger = get_logger()

    def __enter__(self):
        self.logger.info(f"START: {self.operation_name}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.logger.info(f"SUCCESS: {self.operation_name}")
        else:
            self.logger.error(
                f"FAILED: {self.operation_name} - {exc_type.__name__}: {exc_val}",
                exc_info=True
            )
        return False  # Don't suppress exceptions
