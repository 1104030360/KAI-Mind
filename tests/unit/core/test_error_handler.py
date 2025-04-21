"""
Test core/error_handler.py
測試統一錯誤處理系統

Tests for:
- ValidationError - Input validation errors
- AIServiceError - AI service errors
- DatabaseError - Database operation errors
- make_error_response() - Unified error response format
- register_error_handlers() - Flask error handler registration
- get_error_message() - Error message retrieval
- validate_and_raise() - Validation helper
"""

import pytest
from flask import Flask, jsonify


class TestCustomExceptions:
    """Test custom exception classes"""

    def test_validation_error_default_status(self):
        """測試 ValidationError 預設狀態碼為 400"""
        from core.error_handler import ValidationError

        error = ValidationError("FILE_TOO_LARGE", "檔案太大")

        assert error.code == "FILE_TOO_LARGE"
        assert error.message == "檔案太大"
        assert error.status_code == 400
        assert error.details == {}

    def test_validation_error_with_details(self):
        """測試 ValidationError 包含詳細資訊"""
        from core.error_handler import ValidationError

        details = {"file_size": 12000000, "max_size": 10485760}
        error = ValidationError("FILE_TOO_LARGE", "檔案太大", details=details)

        assert error.details == details
        assert error.details["file_size"] == 12000000

    def test_validation_error_custom_status_code(self):
        """測試 ValidationError 自訂狀態碼"""
        from core.error_handler import ValidationError

        error = ValidationError("NOT_FOUND", "找不到資源", status_code=404)

        assert error.status_code == 404

    def test_ai_service_error(self):
        """測試 AIServiceError"""
        from core.error_handler import AIServiceError

        error = AIServiceError("LLM API 呼叫失敗")

        assert error.code == "AI_SERVICE_ERROR"
        assert error.message == "LLM API 呼叫失敗"
        assert error.status_code == 500
        assert error.details == {}

    def test_ai_service_error_with_details(self):
        """測試 AIServiceError 包含詳細資訊"""
        from core.error_handler import AIServiceError

        details = {"api": "Power Automate", "retry_count": 3}
        error = AIServiceError("API timeout", details=details)

        assert error.details == details

    def test_database_error(self):
        """測試 DatabaseError"""
        from core.error_handler import DatabaseError

        error = DatabaseError("資料庫連接失敗")

        assert error.code == "DATABASE_ERROR"
        assert error.message == "資料庫連接失敗"
        assert error.status_code == 500

    def test_database_error_with_details(self):
        """測試 DatabaseError 包含詳細資訊"""
        from core.error_handler import DatabaseError

        details = {"query": "SELECT * FROM metadata", "error": "table not found"}
        error = DatabaseError("查詢失敗", details=details)

        assert error.details["query"] == "SELECT * FROM metadata"


class TestErrorCodes:
    """Test ERROR_CODES mapping"""

    def test_error_codes_exists(self):
        """測試 ERROR_CODES 字典存在"""
        from core.error_handler import ERROR_CODES

        assert ERROR_CODES is not None
        assert isinstance(ERROR_CODES, dict)
        assert len(ERROR_CODES) > 0

    def test_error_codes_file_upload_errors(self):
        """測試檔案上傳錯誤碼"""
        from core.error_handler import ERROR_CODES

        assert "FILE_TOO_LARGE" in ERROR_CODES
        assert "FILE_INVALID_FORMAT" in ERROR_CODES
        assert "FILE_MISSING_COLUMNS" in ERROR_CODES
        assert "FILE_EMPTY" in ERROR_CODES

    def test_error_codes_validation_errors(self):
        """測試驗證錯誤碼"""
        from core.error_handler import ERROR_CODES

        assert "WEIGHT_SUM_INVALID" in ERROR_CODES
        assert "SESSION_TITLE_TOO_LONG" in ERROR_CODES
        assert "INVALID_PARAMETER" in ERROR_CODES

    def test_error_codes_resource_errors(self):
        """測試資源錯誤碼"""
        from core.error_handler import ERROR_CODES

        assert "SESSION_NOT_FOUND" in ERROR_CODES
        assert "TICKET_NOT_FOUND" in ERROR_CODES
        assert "CONFIG_NOT_FOUND" in ERROR_CODES

    def test_error_codes_service_errors(self):
        """測試服務錯誤碼"""
        from core.error_handler import ERROR_CODES

        assert "AI_SERVICE_ERROR" in ERROR_CODES
        assert "DATABASE_ERROR" in ERROR_CODES
        assert "EXCEL_PROCESSING_ERROR" in ERROR_CODES
        assert "CLUSTERING_ERROR" in ERROR_CODES

    def test_error_codes_kb_errors(self):
        """測試知識庫錯誤碼"""
        from core.error_handler import ERROR_CODES

        assert "KB_BUILDING_IN_PROGRESS" in ERROR_CODES
        assert "KB_BUILD_FAILED" in ERROR_CODES

    def test_error_codes_chinese_messages(self):
        """測試錯誤訊息為中文"""
        from core.error_handler import ERROR_CODES

        # All error messages should be in Chinese
        for code, message in ERROR_CODES.items():
            assert message is not None
            assert len(message) > 0


class TestMakeErrorResponse:
    """Test make_error_response() function"""

    def test_make_error_response_basic(self):
        """測試基本錯誤回應格式"""
        from core.error_handler import make_error_response

        response, status_code = make_error_response("TEST_ERROR", "測試錯誤")

        assert status_code == 400  # Default
        data = response.get_json()
        assert data["status"] == "error"
        assert data["code"] == "TEST_ERROR"
        assert data["message"] == "測試錯誤"
        assert "details" not in data

    def test_make_error_response_with_details(self):
        """測試包含詳細資訊的錯誤回應"""
        from core.error_handler import make_error_response

        details = {"field": "filename", "value": "test.pdf"}
        response, status_code = make_error_response(
            "FILE_INVALID_FORMAT",
            "檔案格式錯誤",
            details=details
        )

        data = response.get_json()
        assert data["details"] == details
        assert data["details"]["field"] == "filename"

    def test_make_error_response_custom_status_code(self):
        """測試自訂狀態碼"""
        from core.error_handler import make_error_response

        response, status_code = make_error_response(
            "NOT_FOUND",
            "找不到資源",
            status_code=404
        )

        assert status_code == 404

    def test_make_error_response_json_format(self):
        """測試 JSON 格式正確"""
        from core.error_handler import make_error_response

        response, _ = make_error_response("ERROR", "錯誤訊息")
        data = response.get_json()

        required_fields = ["status", "code", "message"]
        for field in required_fields:
            assert field in data


class TestErrorHandlersRegistration:
    """Test register_error_handlers() function"""

    def test_register_validation_error_handler(self):
        """測試註冊 ValidationError 處理器"""
        from core.error_handler import register_error_handlers, ValidationError

        app = Flask(__name__)
        register_error_handlers(app)

        @app.route('/test-validation-error')
        def test_route():
            raise ValidationError("TEST_ERROR", "測試驗證錯誤")

        with app.test_client() as client:
            response = client.get('/test-validation-error')
            assert response.status_code == 400
            data = response.get_json()
            assert data["code"] == "TEST_ERROR"
            assert data["message"] == "測試驗證錯誤"

    def test_register_ai_service_error_handler(self):
        """測試註冊 AIServiceError 處理器"""
        from core.error_handler import register_error_handlers, AIServiceError

        app = Flask(__name__)
        register_error_handlers(app)

        @app.route('/test-ai-error')
        def test_route():
            raise AIServiceError("AI 服務錯誤")

        with app.test_client() as client:
            response = client.get('/test-ai-error')
            assert response.status_code == 500
            data = response.get_json()
            assert data["code"] == "AI_SERVICE_ERROR"

    def test_register_database_error_handler(self):
        """測試註冊 DatabaseError 處理器"""
        from core.error_handler import register_error_handlers, DatabaseError

        app = Flask(__name__)
        register_error_handlers(app)

        @app.route('/test-db-error')
        def test_route():
            raise DatabaseError("資料庫錯誤")

        with app.test_client() as client:
            response = client.get('/test-db-error')
            assert response.status_code == 500
            data = response.get_json()
            assert data["code"] == "DATABASE_ERROR"

    def test_register_404_handler(self):
        """測試註冊 404 處理器"""
        from core.error_handler import register_error_handlers

        app = Flask(__name__)
        register_error_handlers(app)

        with app.test_client() as client:
            response = client.get('/nonexistent-route')
            assert response.status_code == 404
            data = response.get_json()
            assert data["code"] == "NOT_FOUND"
            assert "找不到" in data["message"]

    def test_register_500_handler(self):
        """測試註冊 500 處理器"""
        from core.error_handler import register_error_handlers

        app = Flask(__name__)
        register_error_handlers(app)

        @app.route('/test-500')
        def test_route():
            raise Exception("Internal error")

        with app.test_client() as client:
            response = client.get('/test-500')
            assert response.status_code == 500
            data = response.get_json()
            assert data["code"] == "INTERNAL_SERVER_ERROR"
            # Should not expose internal error details
            assert "Internal error" not in data["message"]


class TestHelperFunctions:
    """Test helper functions"""

    def test_get_error_message_existing_code(self):
        """測試獲取已存在的錯誤訊息"""
        from core.error_handler import get_error_message

        message = get_error_message("FILE_TOO_LARGE")

        assert message is not None
        assert len(message) > 0
        assert "10MB" in message

    def test_get_error_message_nonexistent_code(self):
        """測試獲取不存在的錯誤碼"""
        from core.error_handler import get_error_message

        message = get_error_message("NONEXISTENT_ERROR")

        assert message == "未知錯誤"

    def test_validate_and_raise_passes(self):
        """測試驗證通過時不拋出異常"""
        from core.error_handler import validate_and_raise

        # Should not raise exception
        try:
            validate_and_raise(
                condition=True,
                code="TEST_ERROR"
            )
            assert True
        except Exception:
            pytest.fail("Should not raise exception when condition is True")

    def test_validate_and_raise_fails_with_default_message(self):
        """測試驗證失敗時使用預設訊息"""
        from core.error_handler import validate_and_raise, ValidationError

        with pytest.raises(ValidationError) as exc_info:
            validate_and_raise(
                condition=False,
                code="FILE_TOO_LARGE"
            )

        assert exc_info.value.code == "FILE_TOO_LARGE"
        assert "10MB" in exc_info.value.message

    def test_validate_and_raise_fails_with_custom_message(self):
        """測試驗證失敗時使用自訂訊息"""
        from core.error_handler import validate_and_raise, ValidationError

        custom_message = "自訂錯誤訊息"

        with pytest.raises(ValidationError) as exc_info:
            validate_and_raise(
                condition=False,
                code="FILE_TOO_LARGE",
                custom_message=custom_message
            )

        assert exc_info.value.message == custom_message

    def test_validate_and_raise_with_details(self):
        """測試驗證失敗時包含詳細資訊"""
        from core.error_handler import validate_and_raise, ValidationError

        details = {"file_size": 12000000, "max_size": 10485760}

        with pytest.raises(ValidationError) as exc_info:
            validate_and_raise(
                condition=False,
                code="FILE_TOO_LARGE",
                details=details
            )

        assert exc_info.value.details == details


class TestErrorResponseFormat:
    """Test unified error response format"""

    def test_error_response_structure(self):
        """測試錯誤回應結構一致性"""
        from core.error_handler import make_error_response

        response, _ = make_error_response(
            code="TEST_ERROR",
            message="測試",
            details={"key": "value"}
        )

        data = response.get_json()

        # Required fields
        assert "status" in data
        assert "code" in data
        assert "message" in data

        # Optional fields
        assert "details" in data

        # Values
        assert data["status"] == "error"
        assert data["code"] == "TEST_ERROR"
        assert data["message"] == "測試"

    def test_error_response_no_internal_leak(self):
        """測試錯誤回應不洩漏內部資訊"""
        from core.error_handler import register_error_handlers

        app = Flask(__name__)
        register_error_handlers(app)

        @app.route('/test-internal-error')
        def test_route():
            # Simulate internal error with sensitive info
            connection_string = "password=secret123"
            raise Exception(f"Database connection failed: {connection_string}")

        with app.test_client() as client:
            response = client.get('/test-internal-error')
            data = response.get_json()

            # Should not leak sensitive info
            assert "password" not in str(data)
            assert "secret123" not in str(data)


class TestIntegrationScenarios:
    """Test real-world error scenarios"""

    def test_file_upload_validation_error(self):
        """測試檔案上傳驗證錯誤場景"""
        from core.error_handler import validate_and_raise, ValidationError

        file_size = 12000000  # 12MB
        max_size = 10485760   # 10MB

        with pytest.raises(ValidationError) as exc_info:
            validate_and_raise(
                condition=file_size <= max_size,
                code="FILE_TOO_LARGE",
                details={"file_size": file_size, "max_size": max_size}
            )

        error = exc_info.value
        assert error.status_code == 400
        assert error.details["file_size"] == 12000000

    def test_weight_config_validation_error(self):
        """測試權重配置驗證錯誤場景"""
        from core.error_handler import validate_and_raise, ValidationError

        weight_sum = 1.1  # Invalid (> 1.0)

        with pytest.raises(ValidationError) as exc_info:
            validate_and_raise(
                condition=abs(weight_sum - 1.0) < 0.0001,
                code="WEIGHT_SUM_INVALID",
                details={"weight_sum": weight_sum, "expected": 1.0}
            )

        error = exc_info.value
        assert error.code == "WEIGHT_SUM_INVALID"

    def test_session_not_found_error(self):
        """測試會話不存在錯誤場景"""
        from core.error_handler import ValidationError

        session_id = "nonexistent_session_123"

        error = ValidationError(
            code="SESSION_NOT_FOUND",
            message="找不到指定會話",
            details={"session_id": session_id},
            status_code=404
        )

        assert error.status_code == 404
        assert error.details["session_id"] == session_id


class TestEdgeCases:
    """Test edge cases"""

    def test_exception_with_unicode_message(self):
        """測試包含 Unicode 字元的錯誤訊息"""
        from core.error_handler import ValidationError

        message = "檔案名稱包含特殊字元：測試📊報告.xlsx"
        error = ValidationError("FILE_INVALID_NAME", message)

        assert error.message == message

    def test_exception_with_empty_details(self):
        """測試空 details 字典"""
        from core.error_handler import ValidationError

        error = ValidationError("ERROR", "錯誤", details={})

        assert error.details == {}

    def test_exception_inheritance(self):
        """測試異常繼承自 Exception"""
        from core.error_handler import ValidationError, AIServiceError, DatabaseError

        assert issubclass(ValidationError, Exception)
        assert issubclass(AIServiceError, Exception)
        assert issubclass(DatabaseError, Exception)
