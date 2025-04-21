"""
Core Infrastructure Package
核心基礎設施套件

Provides:
- Unified error handling
- Configuration management
- Database connection management
- Logging utilities
- Dependency injection
- Startup status tracking
"""

from core.error_handler import (
    ValidationError,
    AIServiceError,
    DatabaseError,
    register_error_handlers,
    make_error_response,
    validate_and_raise,
)

from core.config_loader import (
    load_config,
    get_config_loader,
    ensure_directories,
    initialize_app,
)

from core.database import (
    get_db_connection,
    get_db_cursor,
    init_database,
    execute_query,
    execute_insert,
    execute_many,
)

from core.logger import (
    setup_logger,
    get_logger,
    log_debug,
    log_info,
    log_warning,
    log_error,
    log_exception,
    LogContext,
)

from core.dependencies import (
    init_repositories,
    init_services,
    init_all,
    get_repository,
    get_service,
    reset_dependencies,
)

from core.file_download import FileDownload

from core.startup_tracker import (
    record_startup_begin,
    record_config_loaded,
    record_directory_created,
    record_directory_existing,
    record_cache_cleanup,
    record_lock_cleanup,
    record_blueprint_registered,
    record_error,
    get_startup_status,
    reset_startup_state,
)

__all__ = [
    # Error handling
    "ValidationError",
    "AIServiceError",
    "DatabaseError",
    "register_error_handlers",
    "make_error_response",
    "validate_and_raise",

    # File handling
    "FileDownload",

    # Configuration
    "load_config",
    "get_config_loader",
    "ensure_directories",
    "initialize_app",

    # Database
    "get_db_connection",
    "get_db_cursor",
    "init_database",
    "execute_query",
    "execute_insert",
    "execute_many",

    # Logging
    "setup_logger",
    "get_logger",
    "log_debug",
    "log_info",
    "log_warning",
    "log_error",
    "log_exception",
    "LogContext",

    # Dependency Injection
    "init_repositories",
    "init_services",
    "init_all",
    "get_repository",
    "get_service",
    "reset_dependencies",

    # Startup Tracking
    "record_startup_begin",
    "record_config_loaded",
    "record_directory_created",
    "record_directory_existing",
    "record_cache_cleanup",
    "record_lock_cleanup",
    "record_blueprint_registered",
    "record_error",
    "get_startup_status",
    "reset_startup_state",
]
