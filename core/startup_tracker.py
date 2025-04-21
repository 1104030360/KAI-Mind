"""
Startup status tracking for KAI Mind application.

Design Philosophy (Linus style):
- Simple: Track what we know at startup
- Practical: Return actionable status
- Fast: No expensive operations

This module provides functions to record startup events and
generate a structured status response for the /api/v2/startup/status endpoint.
"""

import time
from datetime import datetime, timezone
from typing import Dict, List, Optional


# Global startup state (set during initialize_app())
_startup_state: Dict = {
    "start_time": None,
    "config_loaded": False,
    "config_details": {},
    "directories_created": [],
    "directories_existing": [],
    "cache_files_deleted": 0,
    "lock_removed": False,
    "blueprints_registered": [],
    "errors": []
}


def reset_startup_state() -> None:
    """
    Reset startup state to initial values.

    Used primarily for testing to ensure clean state between tests.
    """
    global _startup_state
    _startup_state.clear()
    _startup_state.update({
        "start_time": None,
        "config_loaded": False,
        "config_details": {},
        "directories_created": [],
        "directories_existing": [],
        "cache_files_deleted": 0,
        "lock_removed": False,
        "blueprints_registered": [],
        "errors": []
    })


def record_startup_begin() -> None:
    """
    Record startup begin time.

    Call at start of initialize_app().
    """
    _startup_state["start_time"] = time.time()


def record_config_loaded(success: bool, details: Optional[Dict] = None) -> None:
    """
    Record config loading status.

    Args:
        success: True if config loaded successfully
        details: Optional dict with config details (env_file, flask_config, etc.)
    """
    _startup_state["config_loaded"] = success
    _startup_state["config_details"] = details or {}


def record_directory_created(dirname: str) -> None:
    """
    Record a directory that was created during startup.

    Args:
        dirname: Name of the directory that was created
    """
    _startup_state["directories_created"].append(dirname)


def record_directory_existing(dirname: str) -> None:
    """
    Record a directory that already existed.

    Args:
        dirname: Name of the directory that already existed
    """
    _startup_state["directories_existing"].append(dirname)


def record_cache_cleanup(files_deleted: int) -> None:
    """
    Record cache cleanup results.

    Args:
        files_deleted: Number of cache files that were deleted
    """
    _startup_state["cache_files_deleted"] = files_deleted


def record_lock_cleanup(removed: bool) -> None:
    """
    Record lock file cleanup results.

    Args:
        removed: True if lock file was removed, False if not needed
    """
    _startup_state["lock_removed"] = removed


def record_blueprint_registered(name: str) -> None:
    """
    Record a blueprint that was registered.

    Args:
        name: Name of the registered blueprint
    """
    _startup_state["blueprints_registered"].append(name)


def record_error(error: str) -> None:
    """
    Record an error during startup.

    Args:
        error: Error message string
    """
    _startup_state["errors"].append(error)


def get_startup_status() -> Dict:
    """
    Get current startup status for API response.

    Returns structured status information suitable for the
    /api/v2/startup/status endpoint.

    Returns:
        Dict with:
        - status: 'ready' | 'initializing' | 'failed'
        - timestamp: ISO format timestamp
        - uptime_seconds: Time since startup began
        - startup_phase: 'complete' | 'in_progress' | 'failed'
        - components: Dict of component statuses
        - can_proceed: Boolean indicating if app is usable
        - blocking_issues: List of blocking error messages
    """
    # Calculate uptime
    uptime = 0.0
    if _startup_state["start_time"]:
        uptime = time.time() - _startup_state["start_time"]

    # Determine overall status
    has_errors = len(_startup_state["errors"]) > 0
    config_ok = _startup_state["config_loaded"]
    total_dirs = len(_startup_state["directories_created"]) + len(_startup_state["directories_existing"])
    dirs_ok = total_dirs >= 6  # Minimum required directories

    if has_errors or not config_ok:
        status = "failed"
        startup_phase = "failed"
    elif dirs_ok:
        status = "ready"
        startup_phase = "complete"
    else:
        status = "initializing"
        startup_phase = "in_progress"

    # Build component status
    components = {
        "config": {
            "status": "loaded" if config_ok else "failed",
            "message": "Configuration loaded from .env" if config_ok else "Configuration loading failed",
            "details": _startup_state.get("config_details", {})
        },
        "directories": {
            "status": "ready" if dirs_ok else "failed",
            "message": f"{total_dirs} directories ready",
            "created": _startup_state["directories_created"],
            "existing": _startup_state["directories_existing"]
        },
        "cache_cleanup": {
            "status": "completed",
            "message": f"Cleaned {_startup_state['cache_files_deleted']} cache files",
            "files_deleted": _startup_state["cache_files_deleted"]
        },
        "lock_cleanup": {
            "status": "completed" if _startup_state["lock_removed"] else "not_needed",
            "message": "Lock file removed" if _startup_state["lock_removed"] else "No lock file found",
            "lock_removed": _startup_state["lock_removed"]
        },
        "services": {
            "status": "pending",
            "message": "Services initialize on first request (lazy loading)",
            "registered": ["ticket", "risk", "rag", "cluster", "kb", "config", "history", "health"],
            "initialized": []  # Would need DI container introspection
        },
        "blueprints": {
            "status": "registered" if _startup_state["blueprints_registered"] else "pending",
            "message": f"{len(_startup_state['blueprints_registered'])} blueprints registered",
            "list": _startup_state["blueprints_registered"]
        }
    }

    return {
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_seconds": round(uptime, 2),
        "startup_phase": startup_phase,
        "components": components,
        "can_proceed": status == "ready",
        "blocking_issues": _startup_state["errors"]
    }
