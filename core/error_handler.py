"""
Unified Error Handling System
統一錯誤處理系統

Following Linus philosophy: Simple, practical, clear error messages
"""

from flask import jsonify, has_app_context
from werkzeug.exceptions import HTTPException


# ==================== Custom Exception Classes ====================

class ValidationError(Exception):
    """Input validation error - user-facing errors"""
    def __init__(self, code, message, details=None, status_code=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}
        self.status_code = status_code


class AIServiceError(Exception):
    """AI service errors (LLM, embedding, etc.)"""
    def __init__(self, message, details=None):
        super().__init__(message)
        self.code = "AI_SERVICE_ERROR"
        self.message = message
        self.details = details or {}
        self.status_code = 500


class DatabaseError(Exception):
    """Database operation errors"""
    def __init__(self, message, details=None):
        super().__init__(message)
        self.code = "DATABASE_ERROR"
        self.message = message
        self.details = details or {}
        self.status_code = 500


# ==================== Error Code Mapping ====================

ERROR_CODES = {
    # File upload errors (400)
    "FILE_TOO_LARGE": "檔案大小超過 10MB",
    "FILE_INVALID_FORMAT": "檔案格式錯誤，僅支援 .xlsx",
    "FILE_MISSING_COLUMNS": "Excel 缺少必要欄位",
    "FILE_EMPTY": "檔案內容為空",

    # Validation errors (400)
    "WEIGHT_SUM_INVALID": "權重總和必須等於 1.0",
    "SESSION_TITLE_TOO_LONG": "會話標題超過 100 字",
    "SESSION_TITLE_INVALID_CHARS": "會話標題包含特殊字元",
    "INVALID_PARAMETER": "參數格式錯誤",

    # Resource errors (404)
    "SESSION_NOT_FOUND": "找不到指定會話",
    "TICKET_NOT_FOUND": "找不到指定工單",
    "CONFIG_NOT_FOUND": "找不到配置檔案",

    # Service errors (500)
    "AI_SERVICE_ERROR": "AI 服務呼叫失敗",
    "DATABASE_ERROR": "資料庫操作失敗",
    "EXCEL_PROCESSING_ERROR": "Excel 處理失敗",
    "CLUSTERING_ERROR": "聚類分析失敗",

    # Knowledge base errors (503)
    "KB_BUILDING_IN_PROGRESS": "知識庫同步中，請稍後再試",
    "KB_BUILD_FAILED": "知識庫建構失敗",
}


# ==================== Unified Error Response Format ====================

def make_error_response(code, message, details=None, status_code=400):
    """
    Create unified error response

    Format:
    {
        "status": "error",
        "code": "ERROR_CODE",
        "message": "User-friendly error message in Chinese",
        "details": {...}  # Optional debug info
    }
    """
    response = {
        "status": "error",
        "code": code,
        "message": message
    }

    if details:
        response["details"] = details

    if has_app_context():
        return jsonify(response), status_code

    class _MockJSONResponse:
        def __init__(self, payload):
            self._payload = payload

        def get_json(self):
            return self._payload

    return _MockJSONResponse(response), status_code


# ==================== Error Handlers Registration ====================

def register_error_handlers(app):
    """
    Register all error handlers to Flask app

    Following Linus: Simple, predictable error handling
    Never expose internal errors to users
    """

    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        """Handle validation errors (user input errors)"""
        return make_error_response(
            code=e.code,
            message=e.message,
            details=e.details,
            status_code=e.status_code
        )

    @app.errorhandler(AIServiceError)
    def handle_ai_service_error(e):
        """Handle AI service errors"""
        return make_error_response(
            code=e.code,
            message=e.message,
            details=e.details,
            status_code=e.status_code
        )

    @app.errorhandler(DatabaseError)
    def handle_database_error(e):
        """Handle database errors"""
        return make_error_response(
            code=e.code,
            message=e.message,
            details=e.details,
            status_code=e.status_code
        )

    @app.errorhandler(404)
    def handle_not_found(e):
        """Handle 404 errors"""
        return make_error_response(
            code="NOT_FOUND",
            message="找不到請求的資源",
            status_code=404
        )

    @app.errorhandler(500)
    def handle_internal_error(e):
        """Handle 500 internal server errors"""
        # Log the actual error for debugging
        app.logger.error(f"Internal error: {str(e)}")

        # Never expose internal error details to users (Linus: security first)
        return make_error_response(
            code="INTERNAL_SERVER_ERROR",
            message="伺服器內部錯誤，請稍後再試",
            status_code=500
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(e):
        """Handle all other HTTP exceptions"""
        return make_error_response(
            code=f"HTTP_{e.code}",
            message=e.description or "請求處理失敗",
            status_code=e.code
        )


# ==================== Helper Functions ====================

def get_error_message(code):
    """Get error message by code"""
    return ERROR_CODES.get(code, "未知錯誤")


def validate_and_raise(condition, code, custom_message=None, details=None):
    """
    Validate condition and raise ValidationError if False

    Example:
        validate_and_raise(
            condition=file_size <= 10485760,
            code="FILE_TOO_LARGE",
            details={"file_size": file_size, "max_size": 10485760}
        )
    """
    if not condition:
        message = custom_message or get_error_message(code)
        raise ValidationError(code, message, details)
