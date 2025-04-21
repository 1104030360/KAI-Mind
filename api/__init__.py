"""
API Layer Package
API 層套件

Provides Flask Blueprints for:
- Upload routes (file upload, analysis)
- Chat routes (RAG queries, sessions)
- Cluster routes (clustering analysis)
- Config routes (system configuration)
- History routes (historical records)
- Page routes (static page rendering)
- Health routes (system health check)
"""

from typing import Dict, Any
from flask import request, abort


def get_json_or_400(silent: bool = False) -> Dict[str, Any]:
    """
    Get JSON from request body or abort with 400 Bad Request.

    Phase 12 Emergent Fix: Safe JSON parsing to prevent TypeError crashes
    when request body is empty or Content-Type is wrong.

    Args:
        silent: If True, return empty dict instead of aborting on None.
                Useful for routes that accept optional JSON body.

    Returns:
        Parsed JSON dictionary

    Raises:
        400 Bad Request: If JSON is None and silent=False
        400 Bad Request: If JSON parsing fails (malformed JSON)

    Example:
        @app.route('/api/endpoint', methods=['POST'])
        def endpoint():
            data = get_json_or_400()  # Returns dict or aborts with 400
            return jsonify(data)
    """
    try:
        data = request.get_json(force=False, silent=True)
    except Exception:
        abort(400, description="Invalid JSON format")

    if data is None:
        if silent:
            return {}
        abort(400, description="Request body must be valid JSON with Content-Type: application/json")

    if not isinstance(data, dict):
        abort(400, description="Request body must be a JSON object")

    return data


from api.upload_routes import upload_bp
from api.chat_routes import chat_bp
from api.cluster_routes import cluster_bp
from api.config_routes import config_bp
from api.history_routes import history_bp
from api.page_routes import page_bp
from api.health_routes import health_bp

__all__ = [
    "upload_bp",
    "chat_bp",
    "cluster_bp",
    "config_bp",
    "history_bp",
    "page_bp",
    "health_bp",
    "get_json_or_400",
]
