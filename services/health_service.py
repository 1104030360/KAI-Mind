"""
Health Service
系統健康檢查服務

Handles:
- Flask server health check
- Database connectivity check
- Knowledge base status check
- AI service availability check
- Storage directory writability check

Following Linus philosophy:
- Simple: Direct checks, no complex frameworks
- Practical: Return actionable status information
- Fast: Timeout-protected checks
"""

import os
import tempfile
import time
from datetime import datetime
from typing import Dict, Optional

from core import log_info, log_error, log_exception
from core.database import get_db_connection
from core.config_loader import get_config_loader


class HealthService:
    """
    System health check service

    Responsibilities:
    - Check all system components health
    - Return unified health status
    - Support individual component checks
    - Provide detailed error messages for debugging
    """

    # Component check timeout in seconds
    CHECK_TIMEOUT = 5

    # Application version
    APP_VERSION = "1.0.0"

    def __init__(self, kb_service=None):
        """
        Initialize HealthService

        Args:
            kb_service: Optional KBService instance for KB health check
        """
        self.kb_service = kb_service
        self._config_loader = get_config_loader()

    def check_all(self) -> Dict:
        """
        Execute all health checks and return unified result

        Returns:
            {
                "status": "healthy|degraded|unhealthy",
                "timestamp": "2025-11-27T12:34:56.789Z",
                "version": "1.0.0",
                "checks": {
                    "flask": {"status": "healthy", "latency_ms": 1},
                    "database": {"status": "healthy", "latency_ms": 5},
                    "knowledge_base": {"status": "healthy", ...},
                    "ai_service": {"status": "warning", "message": "..."},
                    "storage": {"status": "healthy", "latency_ms": 2}
                }
            }
        """
        log_info("Starting system health check...")
        start_time = time.time()

        checks = {}

        # Run all checks
        checks["flask"] = self.check_flask()
        checks["database"] = self.check_database()
        checks["knowledge_base"] = self.check_knowledge_base()
        checks["ai_service"] = self.check_ai_service()
        checks["storage"] = self.check_storage()

        # Determine overall status
        status = self._determine_overall_status(checks)

        total_latency = (time.time() - start_time) * 1000

        result = {
            "status": status,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "version": self.APP_VERSION,
            "total_latency_ms": round(total_latency, 2),
            "checks": checks
        }

        log_info(
            f"Health check completed: {status} "
            f"({total_latency:.2f}ms)"
        )

        return result

    def check_flask(self) -> Dict:
        """
        Check Flask server health

        Flask is always healthy if this endpoint is reached.

        Returns:
            {"status": "healthy", "latency_ms": 1}
        """
        start = time.time()
        latency = (time.time() - start) * 1000

        return {
            "status": "healthy",
            "latency_ms": round(latency, 2),
            "message": "Flask server is running"
        }

    def check_database(self) -> Dict:
        """
        Check SQLite database connectivity

        Executes a simple SELECT 1 query to verify database is accessible.

        Returns:
            {"status": "healthy|unhealthy", "latency_ms": ..., "message": "..."}
        """
        start = time.time()

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            cursor.close()

            latency = (time.time() - start) * 1000

            if result and result[0] == 1:
                return {
                    "status": "healthy",
                    "latency_ms": round(latency, 2),
                    "message": "Database connection successful"
                }
            else:
                return {
                    "status": "unhealthy",
                    "latency_ms": round(latency, 2),
                    "message": "Database query returned unexpected result"
                }

        except Exception as e:
            latency = (time.time() - start) * 1000
            log_error(f"Database health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "latency_ms": round(latency, 2),
                "message": f"Database connection failed: {str(e)}"
            }

    def check_knowledge_base(self) -> Dict:
        """
        Check knowledge base status

        Reuses KBService.check_kb_health() if available, otherwise checks
        file existence directly.

        Returns:
            {"status": "healthy|warning|unhealthy", "latency_ms": ..., ...}
        """
        start = time.time()

        try:
            # If KBService is injected, use it
            if self.kb_service:
                kb_health = self.kb_service.check_kb_health()
                latency = (time.time() - start) * 1000

                status = "healthy" if kb_health.get("healthy") else "warning"

                return {
                    "status": status,
                    "latency_ms": round(latency, 2),
                    "healthy": kb_health.get("healthy", False),
                    "issues": kb_health.get("issues", []),
                    "recommendations": kb_health.get("recommendations", [])
                }

            # Fallback: check file existence directly
            kb_files = [
                "kb_index.faiss",
                "kb_metadata.json",
                "resultDB.db"
            ]

            missing_files = []
            for f in kb_files:
                if not os.path.exists(f):
                    missing_files.append(f)

            latency = (time.time() - start) * 1000

            if not missing_files:
                return {
                    "status": "healthy",
                    "latency_ms": round(latency, 2),
                    "message": "All knowledge base files exist"
                }
            else:
                return {
                    "status": "warning",
                    "latency_ms": round(latency, 2),
                    "message": f"Missing KB files: {', '.join(missing_files)}",
                    "missing_files": missing_files
                }

        except Exception as e:
            latency = (time.time() - start) * 1000
            log_error(f"KB health check failed: {str(e)}")
            return {
                "status": "warning",
                "latency_ms": round(latency, 2),
                "message": f"KB check failed: {str(e)}"
            }

    def check_ai_service(self) -> Dict:
        """
        Check AI service availability

        Tests connectivity to AI Builder and Ollama services.
        This is a non-blocking check - AI unavailability doesn't prevent
        system usage.

        Returns:
            {"status": "healthy|warning|unhealthy", "latency_ms": ..., ...}
        """
        start = time.time()

        try:
            # Check if AI Builder URL is configured
            ai_builder_url = os.getenv("POWERAUTOMATE_URL")
            ollama_cloud_url = os.getenv("OLLAMA_CLOUD_BASE_URL")
            ollama_local_url = os.getenv(
                "OLLAMA_LOCAL_BASE_URL",
                "http://127.0.0.1:11434"
            )

            available_services = []
            unavailable_services = []

            if ai_builder_url:
                available_services.append("AI Builder (configured)")
            else:
                unavailable_services.append("AI Builder (not configured)")

            if ollama_cloud_url:
                available_services.append("Cloud Ollama (configured)")
            else:
                unavailable_services.append("Cloud Ollama (not configured)")

            # Check local Ollama (quick ping)
            local_ollama_available = self._check_local_ollama(ollama_local_url)
            if local_ollama_available:
                available_services.append("Local Ollama")
            else:
                unavailable_services.append("Local Ollama (not running)")

            latency = (time.time() - start) * 1000

            if available_services:
                # At least one AI service is available
                status = "healthy" if len(
                    available_services) >= 2 else "warning"
                return {
                    "status": status,
                    "latency_ms": round(latency, 2),
                    "available": available_services,
                    "unavailable": unavailable_services,
                    "message": f"{len(available_services)} AI service(s) available"
                }
            else:
                return {
                    "status": "warning",
                    "latency_ms": round(latency, 2),
                    "available": [],
                    "unavailable": unavailable_services,
                    "message": "No AI services available - AI features will be limited"
                }

        except Exception as e:
            latency = (time.time() - start) * 1000
            log_error(f"AI service check failed: {str(e)}")
            return {
                "status": "warning",
                "latency_ms": round(latency, 2),
                "message": f"AI service check failed: {str(e)}"
            }

    def _check_local_ollama(self, url: str) -> bool:
        """
        Quick check if local Ollama is running

        Args:
            url: Ollama base URL

        Returns:
            True if Ollama responds, False otherwise
        """
        try:
            import urllib.request
            import urllib.error

            # Quick health check with 2 second timeout
            req = urllib.request.Request(
                f"{url}/api/tags",
                method="GET"
            )
            with urllib.request.urlopen(req, timeout=2) as response:
                return response.status == 200

        except Exception:
            return False

    def check_storage(self) -> Dict:
        """
        Check storage directory writability

        Verifies that required directories are accessible and writable.

        Returns:
            {"status": "healthy|unhealthy", "latency_ms": ..., "message": "..."}
        """
        start = time.time()

        try:
            # Required directories
            required_dirs = [
                "uploads",
                "excel_result_Clustered",
                "excel_result_Unclustered",
                "cache",
                "chat_history",
                "backup"
            ]

            issues = []

            for dir_name in required_dirs:
                # Check if directory exists or can be created
                if not os.path.exists(dir_name):
                    try:
                        os.makedirs(dir_name, exist_ok=True)
                    except Exception as e:
                        issues.append(f"Cannot create {dir_name}: {str(e)}")
                        continue

                # Check if directory is writable
                test_file = os.path.join(dir_name, ".write_test")
                try:
                    with open(test_file, "w") as f:
                        f.write("test")
                    os.remove(test_file)
                except Exception as e:
                    issues.append(f"{dir_name} is not writable: {str(e)}")

            latency = (time.time() - start) * 1000

            if not issues:
                return {
                    "status": "healthy",
                    "latency_ms": round(latency, 2),
                    "message": "All storage directories are accessible",
                    "directories": required_dirs
                }
            else:
                return {
                    "status": "unhealthy",
                    "latency_ms": round(latency, 2),
                    "message": "Storage directory issues detected",
                    "issues": issues
                }

        except Exception as e:
            latency = (time.time() - start) * 1000
            log_error(f"Storage check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "latency_ms": round(latency, 2),
                "message": f"Storage check failed: {str(e)}"
            }

    def _determine_overall_status(self, checks: Dict) -> str:
        """
        Determine overall system status based on individual checks

        Rules:
        - All healthy → healthy
        - Any required component unhealthy → unhealthy
        - Only non-required components warning → degraded
        - Mix of healthy and warning → degraded

        Required components: flask, database, storage
        Non-required components: knowledge_base, ai_service

        Args:
            checks: Dict of component check results

        Returns:
            "healthy", "degraded", or "unhealthy"
        """
        required_components = ["flask", "database", "storage"]
        non_required_components = ["knowledge_base", "ai_service"]

        # Check required components
        for comp in required_components:
            if comp in checks and checks[comp].get("status") == "unhealthy":
                return "unhealthy"

        # Check for any warnings
        has_warning = False
        for comp, result in checks.items():
            if result.get("status") == "warning":
                has_warning = True
                break

        if has_warning:
            return "degraded"

        return "healthy"
