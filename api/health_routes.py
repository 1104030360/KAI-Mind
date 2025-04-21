"""
Health Routes Blueprint
系統健康檢查路由

Handles:
- System health check API
- Individual component status
- Startup readiness check

Following Linus philosophy:
- Simple: One endpoint, comprehensive result
- Fast: Timeout-protected checks
- Actionable: Clear status information
"""

from datetime import datetime, timezone

from flask import Blueprint, jsonify
from core import log_info, log_error, get_service, get_startup_status


# ==================== Blueprint Definition ====================

health_bp = Blueprint('health', __name__)


# ==================== Routes ====================

@health_bp.route('/health', methods=['GET'])
def health_check():
    """
    System health check endpoint

    Returns comprehensive health status for all system components.
    Used by frontend SystemChecker for startup validation.

    Response:
        {
            "status": "healthy|degraded|unhealthy",
            "timestamp": "2025-11-27T12:34:56.789Z",
            "version": "1.0.0",
            "total_latency_ms": 45.2,
            "checks": {
                "flask": {"status": "healthy", "latency_ms": 1},
                "database": {"status": "healthy", "latency_ms": 5},
                "knowledge_base": {"status": "healthy", ...},
                "ai_service": {"status": "warning", ...},
                "storage": {"status": "healthy", "latency_ms": 2}
            }
        }

    Status Codes:
        200: System is healthy or degraded (operational)
        503: System is unhealthy (critical components failed)
    """
    try:
        health_service = get_service("health")
        result = health_service.check_all()

        # Return 503 if system is unhealthy (critical failure)
        status_code = 200 if result["status"] != "unhealthy" else 503

        return jsonify(result), status_code

    except Exception as e:
        log_error(f"Health check error: {str(e)}", exc_info=True)
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "message": "Health check failed unexpectedly"
        }), 503


@health_bp.route('/health/ready', methods=['GET'])
def readiness_check():
    """
    Readiness check endpoint

    Simplified check for system readiness (required components only).
    Used for quick startup validation.

    Response:
        {
            "ready": true|false,
            "message": "System is ready|System not ready: ..."
        }

    Status Codes:
        200: System is ready
        503: System is not ready
    """
    try:
        health_service = get_service("health")
        result = health_service.check_all()

        # Check only required components
        required_checks = ["flask", "database", "storage"]
        all_required_healthy = all(
            result["checks"].get(comp, {}).get("status") == "healthy"
            for comp in required_checks
        )

        if all_required_healthy:
            return jsonify({
                "ready": True,
                "message": "System is ready"
            }), 200
        else:
            # Find which component failed
            failed = [
                comp for comp in required_checks
                if result["checks"].get(comp, {}).get("status") != "healthy"
            ]
            return jsonify({
                "ready": False,
                "message": f"System not ready: {', '.join(failed)} check failed",
                "failed_components": failed
            }), 503

    except Exception as e:
        log_error(f"Readiness check error: {str(e)}", exc_info=True)
        return jsonify({
            "ready": False,
            "message": f"Readiness check failed: {str(e)}"
        }), 503


@health_bp.route('/health/live', methods=['GET'])
def liveness_check():
    """
    Liveness check endpoint

    Ultra-simple check - just verifies Flask is running.
    Always returns 200 if reached.

    Response:
        {"alive": true}
    """
    return jsonify({"alive": True}), 200


@health_bp.route('/startup/status', methods=['GET'])
def startup_status():
    """
    Startup initialization status endpoint

    Returns information about the application startup phase,
    including config loading, directory creation, and cache cleanup.

    Note: Services use lazy loading, so they appear as 'pending' until
    first request triggers initialization.

    Response:
        {
            "status": "ready|initializing|failed",
            "timestamp": "2025-11-28T12:00:00+00:00",
            "uptime_seconds": 2.45,
            "startup_phase": "complete|in_progress|failed",
            "components": {
                "config": {"status": "loaded", ...},
                "directories": {"status": "ready", ...},
                "cache_cleanup": {"status": "completed", ...},
                "lock_cleanup": {"status": "not_needed", ...},
                "services": {"status": "pending", ...},
                "blueprints": {"status": "registered", ...}
            },
            "can_proceed": true,
            "blocking_issues": []
        }

    Status Codes:
        200: Always (this is informational, not a health check)
    """
    try:
        status = get_startup_status()
        return jsonify(status), 200

    except ImportError:
        # Fallback if startup_tracker not available
        log_error("Startup tracker module not available")
        return jsonify({
            "status": "ready",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime_seconds": 0,
            "startup_phase": "complete",
            "components": {},
            "can_proceed": True,
            "blocking_issues": []
        }), 200

    except Exception as e:
        log_error(f"Startup status error: {str(e)}", exc_info=True)
        return jsonify({
            "status": "failed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": str(e),
            "can_proceed": False,
            "blocking_issues": [str(e)]
        }), 200  # Still 200 - this is informational
