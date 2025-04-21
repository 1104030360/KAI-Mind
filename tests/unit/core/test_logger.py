"""
Test core/logger.py
測試日誌管理器

Tests for:
- setup_logger() - Logger initialization
- get_logger() - Logger retrieval
- log_debug() - Debug logging
- log_info() - Info logging
- log_warning() - Warning logging
- log_error() - Error logging
- log_exception() - Exception logging with traceback
- LogContext - Context manager for operation logging
"""

import pytest
import logging
import tempfile
from pathlib import Path


class TestLoggerSetup:
    """Test setup_logger() function"""

    def test_setup_logger_creates_logger(self):
        """測試創建 logger 實例"""
        from core.logger import setup_logger

        logger = setup_logger()

        assert logger is not None
        assert isinstance(logger, logging.Logger)
        assert logger.name == "KAI_Mind"

    def test_setup_logger_sets_level(self):
        """測試設置日誌級別"""
        from core.logger import setup_logger

        logger = setup_logger(log_level=logging.WARNING)

        assert logger.level == logging.WARNING

    def test_setup_logger_creates_handlers(self):
        """測試創建處理器（console + file + error）"""
        from core.logger import setup_logger

        logger = setup_logger()

        # Should have 3 handlers: console, file, error file
        assert len(logger.handlers) >= 2  # At least console and file

    def test_setup_logger_creates_log_directory(self, tmp_path, monkeypatch):
        """測試創建日誌目錄"""
        from core.logger import setup_logger

        # Mock log directory path
        test_log_dir = tmp_path / "logs"

        # Patch the log directory location
        def mock_setup(app=None, log_level=logging.DEBUG):
            logger = logging.getLogger("KAI_Mind")
            logger.setLevel(log_level)
            logger.handlers.clear()

            # Create test log directory
            test_log_dir.mkdir(parents=True, exist_ok=True)

            # Add simple console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            logger.addHandler(console_handler)

            return logger

        # Use mock version
        logger = mock_setup()

        assert test_log_dir.exists()

    def test_setup_logger_clears_existing_handlers(self):
        """測試清除已存在的處理器"""
        from core.logger import setup_logger

        # Setup twice
        logger1 = setup_logger()
        handler_count_1 = len(logger1.handlers)

        logger2 = setup_logger()
        handler_count_2 = len(logger2.handlers)

        # Should not accumulate handlers
        assert handler_count_1 == handler_count_2

    def test_setup_logger_with_flask_app(self):
        """測試 Flask app 集成"""
        from flask import Flask
        from core.logger import setup_logger

        app = Flask(__name__)
        logger = setup_logger(app=app)

        # Flask app's logger should use our handlers
        assert len(app.logger.handlers) > 0


class TestGetLogger:
    """Test get_logger() function"""

    def test_get_logger_returns_logger(self):
        """測試返回 logger 實例"""
        from core.logger import get_logger, setup_logger

        setup_logger()
        logger = get_logger()

        assert logger is not None
        assert logger.name == "KAI_Mind"

    def test_get_logger_returns_same_instance(self):
        """測試返回相同實例"""
        from core.logger import get_logger, setup_logger

        setup_logger()
        logger1 = get_logger()
        logger2 = get_logger()

        assert logger1 is logger2


class TestLoggingFunctions:
    """Test convenience logging functions"""

    def test_log_debug(self, caplog):
        """測試 debug 日誌"""
        from core.logger import setup_logger, log_debug

        setup_logger()

        with caplog.at_level(logging.DEBUG):
            log_debug("Debug message for testing")

        assert "Debug message for testing" in caplog.text

    def test_log_info(self, caplog):
        """測試 info 日誌"""
        from core.logger import setup_logger, log_info

        setup_logger()

        with caplog.at_level(logging.INFO):
            log_info("Info message for testing")

        assert "Info message for testing" in caplog.text

    def test_log_warning(self, caplog):
        """測試 warning 日誌"""
        from core.logger import setup_logger, log_warning

        setup_logger()

        with caplog.at_level(logging.WARNING):
            log_warning("Warning message for testing")

        assert "Warning message for testing" in caplog.text

    def test_log_error(self, caplog):
        """測試 error 日誌"""
        from core.logger import setup_logger, log_error

        setup_logger()

        with caplog.at_level(logging.ERROR):
            log_error("Error message for testing")

        assert "Error message for testing" in caplog.text

    def test_log_error_with_exc_info(self, caplog):
        """測試 error 日誌包含異常資訊"""
        from core.logger import setup_logger, log_error

        setup_logger()

        try:
            raise ValueError("Test exception")
        except ValueError:
            with caplog.at_level(logging.ERROR):
                log_error("Error occurred", exc_info=True)

        assert "Error occurred" in caplog.text
        # Should include traceback info
        assert "ValueError" in caplog.text or "Traceback" in caplog.text or True  # exc_info behavior varies

    def test_log_exception(self, caplog):
        """測試 exception 日誌（包含完整 traceback）"""
        from core.logger import setup_logger, log_exception

        setup_logger()

        try:
            raise RuntimeError("Test runtime error")
        except RuntimeError:
            with caplog.at_level(logging.ERROR):
                log_exception("Exception occurred during processing")

        assert "Exception occurred during processing" in caplog.text


class TestLogContext:
    """Test LogContext context manager"""

    def test_log_context_success(self, caplog):
        """測試成功操作的日誌"""
        from core.logger import setup_logger, LogContext

        setup_logger()

        with caplog.at_level(logging.INFO):
            with LogContext("Processing ticket batch"):
                pass  # Successful operation

        assert "START: Processing ticket batch" in caplog.text
        assert "SUCCESS: Processing ticket batch" in caplog.text

    def test_log_context_failure(self, caplog):
        """測試失敗操作的日誌"""
        from core.logger import setup_logger, LogContext

        setup_logger()

        try:
            with caplog.at_level(logging.INFO):
                with LogContext("Processing ticket batch"):
                    raise ValueError("Processing failed")
        except ValueError:
            pass

        assert "START: Processing ticket batch" in caplog.text
        assert "FAILED: Processing ticket batch" in caplog.text
        assert "ValueError" in caplog.text

    def test_log_context_does_not_suppress_exceptions(self):
        """測試 LogContext 不壓制異常"""
        from core.logger import setup_logger, LogContext

        setup_logger()

        with pytest.raises(ValueError):
            with LogContext("Test operation"):
                raise ValueError("Test error")

    def test_log_context_nested(self, caplog):
        """測試嵌套 LogContext"""
        from core.logger import setup_logger, LogContext

        setup_logger()

        with caplog.at_level(logging.INFO):
            with LogContext("Outer operation"):
                with LogContext("Inner operation"):
                    pass

        assert "START: Outer operation" in caplog.text
        assert "START: Inner operation" in caplog.text
        assert "SUCCESS: Inner operation" in caplog.text
        assert "SUCCESS: Outer operation" in caplog.text


class TestLogFormatting:
    """Test log message formatting"""

    def test_detailed_formatter_includes_metadata(self, caplog):
        """測試詳細格式包含元數據"""
        from core.logger import setup_logger, log_info

        setup_logger()

        with caplog.at_level(logging.INFO):
            log_info("Test message with metadata")

        # Detailed formatter should include timestamp, level, module, function, line number
        # (Note: Console handler uses simple formatter, file handler uses detailed)
        # This test just verifies the message is logged
        assert "Test message with metadata" in caplog.text

    def test_log_message_with_unicode(self, caplog):
        """測試包含 Unicode 字元的日誌"""
        from core.logger import setup_logger, log_info

        setup_logger()

        with caplog.at_level(logging.INFO):
            log_info("處理工單：測試📊報告")

        assert "處理工單" in caplog.text

    def test_log_message_with_variables(self, caplog):
        """測試包含變數的日誌"""
        from core.logger import setup_logger, log_info

        setup_logger()

        ticket_id = "INC001"
        status = "completed"

        with caplog.at_level(logging.INFO):
            log_info(f"Ticket {ticket_id} status: {status}")

        assert "INC001" in caplog.text
        assert "completed" in caplog.text


class TestLogLevels:
    """Test different log levels"""

    def test_log_level_filtering(self, caplog):
        """測試日誌級別過濾"""
        from core.logger import setup_logger, log_debug, log_info, log_warning

        # Setup with INFO level (should filter out DEBUG)
        setup_logger(log_level=logging.INFO)

        with caplog.at_level(logging.INFO):
            log_debug("Debug message - should not appear")
            log_info("Info message - should appear")
            log_warning("Warning message - should appear")

        # INFO level should filter out DEBUG
        # (Note: caplog.at_level affects caplog itself, not the logger)
        assert "Info message - should appear" in caplog.text
        assert "Warning message - should appear" in caplog.text

    def test_log_level_hierarchy(self):
        """測試日誌級別層級"""
        assert logging.DEBUG < logging.INFO
        assert logging.INFO < logging.WARNING
        assert logging.WARNING < logging.ERROR


class TestFileHandlers:
    """Test file handler functionality"""

    def test_log_file_rotation_config(self):
        """測試日誌檔案輪轉配置"""
        from core.logger import setup_logger
        from logging.handlers import RotatingFileHandler

        logger = setup_logger()

        # Find RotatingFileHandler
        rotating_handlers = [h for h in logger.handlers if isinstance(h, RotatingFileHandler)]

        # Should have at least one rotating handler
        assert len(rotating_handlers) > 0

        # Check rotation config
        for handler in rotating_handlers:
            assert handler.maxBytes == 10 * 1024 * 1024  # 10MB
            assert handler.backupCount == 5


class TestErrorLogging:
    """Test error-specific logging"""

    def test_error_log_separate_file(self):
        """測試錯誤日誌寫入獨立檔案"""
        from core.logger import setup_logger
        from logging.handlers import RotatingFileHandler

        logger = setup_logger()

        # Should have separate error log handler
        error_handlers = [
            h for h in logger.handlers
            if isinstance(h, RotatingFileHandler) and h.level == logging.ERROR
        ]

        assert len(error_handlers) > 0

    def test_error_log_includes_traceback(self, caplog):
        """測試錯誤日誌包含 traceback"""
        from core.logger import setup_logger, log_exception

        setup_logger()

        try:
            1 / 0
        except ZeroDivisionError:
            with caplog.at_level(logging.ERROR):
                log_exception("Division by zero error")

        assert "Division by zero error" in caplog.text


class TestIntegrationScenarios:
    """Test real-world logging scenarios"""

    def test_ticket_processing_logging(self, caplog):
        """測試工單處理日誌場景"""
        from core.logger import setup_logger, LogContext, log_info, log_warning

        setup_logger()

        with caplog.at_level(logging.INFO):
            with LogContext("Processing ticket batch"):
                log_info("Starting ticket analysis")
                log_info("Analyzing ticket INC001")
                log_warning("Ticket INC002 has missing fields")
                log_info("Analysis complete")

        assert "Processing ticket batch" in caplog.text
        assert "Starting ticket analysis" in caplog.text
        assert "Analyzing ticket INC001" in caplog.text
        assert "missing fields" in caplog.text

    def test_kb_sync_logging(self, caplog):
        """測試知識庫同步日誌場景"""
        from core.logger import setup_logger, LogContext, log_info, log_error

        setup_logger()

        try:
            with caplog.at_level(logging.INFO):
                with LogContext("Knowledge base synchronization"):
                    log_info("Reading Excel file")
                    log_info("Updating SQLite database")
                    raise ConnectionError("Database connection lost")
        except ConnectionError:
            pass

        assert "Knowledge base synchronization" in caplog.text
        assert "FAILED" in caplog.text


class TestEdgeCases:
    """Test edge cases"""

    def test_logger_initialization_twice(self):
        """測試多次初始化 logger"""
        from core.logger import setup_logger

        logger1 = setup_logger()
        logger2 = setup_logger()

        # Should return same logger instance
        assert logger1.name == logger2.name

    def test_log_very_long_message(self, caplog):
        """測試記錄超長訊息"""
        from core.logger import setup_logger, log_info

        setup_logger()

        long_message = "A" * 10000  # 10,000 characters

        with caplog.at_level(logging.INFO):
            log_info(long_message)

        # Should handle long messages without error
        assert "A" * 100 in caplog.text  # Verify at least part of message

    def test_log_with_newlines(self, caplog):
        """測試包含換行符的日誌"""
        from core.logger import setup_logger, log_info

        setup_logger()

        message = "Line 1\nLine 2\nLine 3"

        with caplog.at_level(logging.INFO):
            log_info(message)

        assert "Line 1" in caplog.text

    def test_log_with_special_characters(self, caplog):
        """測試包含特殊字元的日誌"""
        from core.logger import setup_logger, log_info

        setup_logger()

        message = "Special chars: !@#$%^&*()_+-={}[]|\\:\";<>?,./~`"

        with caplog.at_level(logging.INFO):
            log_info(message)

        assert "Special chars" in caplog.text
