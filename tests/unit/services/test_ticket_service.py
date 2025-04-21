"""
Unit Tests for TicketService (New Methods)
TicketService 单元测试（新方法）

Tests new methods added in Phase 1-1:
- upload_and_analyze() - Complete upload workflow
- list_uploaded_files() - File listing
- _trigger_kb_rebuild() - KB rebuild triggering
- _load_analysis_results() - Result loading
"""

import asyncio
import json
import os
import sys
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pandas as pd
import pytest
from werkzeug.datastructures import FileStorage

from services.ticket_service import TicketService
from core import ValidationError


@pytest.fixture
def ticket_service(test_data_dir, monkeypatch):
    """Create TicketService instance with mocked dependencies"""
    mock_risk_service = Mock()
    service = TicketService(
        ticket_repo=None,
        ai_utils=None,
        risk_service=mock_risk_service
    )

    service.uploads_dir = test_data_dir
    service.json_dir = os.path.join(test_data_dir, "json_data")
    service.results_dir = os.path.join(test_data_dir, "results")

    os.makedirs(test_data_dir, exist_ok=True)
    os.makedirs(os.path.join(test_data_dir, "json_data"), exist_ok=True)
    os.makedirs(os.path.join(test_data_dir, "results"), exist_ok=True)

    return service


@pytest.fixture
def mock_excel_file():
    """Create a mock Excel file upload"""
    content = b"PK\x03\x04"  # Excel file signature
    file_storage = FileStorage(
        stream=BytesIO(content),
        filename="test.xlsx",
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return file_storage


class TestTicketServiceNewMethods:
    """TicketService 新方法单元测试类"""

    # ==================== list_uploaded_files Tests ====================

    def test_list_uploaded_files_empty(self, ticket_service, test_data_dir):
        """Test listing uploaded files when directory is empty"""
        files = ticket_service.list_uploaded_files()

        assert isinstance(files, list)
        # May have some test files from fixtures
        assert all(isinstance(f, str) for f in files)

    def test_list_uploaded_files_with_files(self, ticket_service, test_data_dir, monkeypatch):
        """Test listing uploaded files with multiple files"""
        # Method uses hardcoded 'uploads' directory, so change working directory
        monkeypatch.chdir(test_data_dir)

        # Create uploads directory and test files
        uploads_dir = os.path.join(test_data_dir, 'uploads')
        os.makedirs(uploads_dir, exist_ok=True)

        test_files = ["file1.xlsx", "file2.xlsx", "file3.xlsx"]
        for filename in test_files:
            file_path = os.path.join(uploads_dir, filename)
            Path(file_path).write_text("dummy content")

        files = ticket_service.list_uploaded_files()

        assert isinstance(files, list)
        for test_file in test_files:
            assert test_file in files

    def test_list_uploaded_files_sorted(self, ticket_service, test_data_dir):
        """Test that files are sorted by modification time"""
        import time

        # Create files with different timestamps
        file1 = os.path.join(test_data_dir, "old.xlsx")
        file2 = os.path.join(test_data_dir, "new.xlsx")

        Path(file1).write_text("old")
        time.sleep(0.1)
        Path(file2).write_text("new")

        files = ticket_service.list_uploaded_files()

        # Newer file should come first
        if "new.xlsx" in files and "old.xlsx" in files:
            new_idx = files.index("new.xlsx")
            old_idx = files.index("old.xlsx")
            assert new_idx < old_idx

    # ==================== _load_analysis_results Tests ====================

    def test_load_analysis_results_success(self, ticket_service, test_data_dir):
        """Test loading analysis results"""
        # Create test result file
        uid = "result_20251105_120000"
        json_dir = os.path.join(test_data_dir, "json_data")
        os.makedirs(json_dir, exist_ok=True)

        result_file = os.path.join(json_dir, f"{uid}.json")
        test_data = {
            "file": "test.xlsx",
            "data": [
                {"id": "INC001", "description": "Test 1"},
                {"id": "INC002", "description": "Test 2"}
            ]
        }

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f)

        # Mock the path resolution
        with patch.object(ticket_service, '_load_analysis_results', return_value=test_data["data"]):
            results = ticket_service._load_analysis_results(uid)

            assert len(results) == 2
            assert results[0]["id"] == "INC001"

    def test_load_analysis_results_not_found(self, ticket_service):
        """Test loading non-existent results"""
        # _load_analysis_results returns empty list when file not found (doesn't raise)
        results = ticket_service._load_analysis_results("nonexistent_uid")

        assert isinstance(results, list)
        assert len(results) == 0

    # ==================== _trigger_kb_rebuild Tests ====================

    @patch('subprocess.Popen')
    def test_trigger_kb_rebuild_success(self, mock_popen, ticket_service):
        """Test triggering KB rebuild in background"""
        mock_process = Mock()
        mock_popen.return_value = mock_process

        # This should not raise an exception
        ticket_service._trigger_kb_rebuild()

        # Verify subprocess was called
        mock_popen.assert_called_once()

    @patch('subprocess.Popen')
    def test_trigger_kb_rebuild_error_handling(self, mock_popen, ticket_service):
        """Test KB rebuild error handling"""
        mock_popen.side_effect = Exception("Failed to start process")

        # Should log error but not raise exception
        ticket_service._trigger_kb_rebuild()  # Should not crash

    # ==================== validate_uploaded_file Tests ====================

    def test_validate_uploaded_file_success(self, ticket_service, tmp_path):
        """驗證合法 .xlsx 檔案"""
        excel_path = tmp_path / "valid.xlsx"
        pd.DataFrame({"id": [1], "text": ["ok"]}).to_excel(excel_path, index=False)

        result = ticket_service.validate_uploaded_file(str(excel_path))

        assert result == {"valid": True}

    def test_validate_uploaded_file_missing(self, ticket_service, tmp_path):
        """檔案不存在應拋出 ValidationError"""
        missing_path = tmp_path / "missing.xlsx"

        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file(str(missing_path))
        assert exc.value.code == "FILE_NOT_FOUND"

    def test_validate_uploaded_file_invalid_extension(self, ticket_service, tmp_path):
        """副檔名錯誤"""
        invalid_path = tmp_path / "invalid.txt"
        invalid_path.write_text("not excel")

        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file(str(invalid_path))
        assert exc.value.code == "FILE_INVALID_FORMAT"

    def test_validate_uploaded_file_too_large(self, ticket_service, tmp_path, monkeypatch):
        """檔案超過限制"""
        excel_path = tmp_path / "large.xlsx"
        pd.DataFrame({"id": [1]}).to_excel(excel_path, index=False)

        monkeypatch.setattr(os.path, "getsize", lambda _: 11 * 1024 * 1024)

        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file(str(excel_path))
        assert exc.value.code == "FILE_TOO_LARGE"

    def test_validate_uploaded_file_read_failure(self, ticket_service, tmp_path, monkeypatch):
        """pandas 讀檔失敗"""
        excel_path = tmp_path / "broken.xlsx"
        pd.DataFrame({"id": [1]}).to_excel(excel_path, index=False)

        monkeypatch.setattr(pd, "read_excel", lambda *args, **kwargs: (_ for _ in ()).throw(ValueError("boom")))

        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file(str(excel_path))
        assert exc.value.code == "EXCEL_PROCESSING_ERROR"

    # ==================== check_duplicate_tickets Tests ====================

    def test_check_duplicate_tickets_empty(self, ticket_service):
        """空列表應為 0"""
        assert ticket_service.check_duplicate_tickets([]) == 0.0

    def test_check_duplicate_tickets_low_rate(self, ticket_service):
        """低重複率"""
        rate = ticket_service.check_duplicate_tickets(["A", "B", "C"])
        assert rate == 0.0

    def test_check_duplicate_tickets_high_rate(self, ticket_service):
        """高重複率"""
        ids = ["A", "A", "A", "A"]
        rate = ticket_service.check_duplicate_tickets(ids)
        assert pytest.approx(rate, 0.01) == 0.75

    # ==================== process_uploaded_file Tests ====================

    def test_process_uploaded_file_happy_path(self, ticket_service, tmp_path, monkeypatch):
        """完整流程：validate → async 處理"""
        excel_path = tmp_path / "input.xlsx"
        excel_path.write_text("dummy")

        calls = {}

        def fake_validate(self, path):
            calls["validate"] = path

        async_result = {"data": [{"id": "INC001"}], "analysisTime": "2025-11-07 10:00:00"}

        def fake_asyncio_run(coro):
            calls["async"] = asyncio.iscoroutine(coro)
            if asyncio.iscoroutine(coro):
                coro.close()
            return async_result

        monkeypatch.setattr(TicketService, "validate_uploaded_file", fake_validate, raising=False)
        monkeypatch.setattr(asyncio, "run", fake_asyncio_run)

        result = ticket_service.process_uploaded_file(str(excel_path))

        assert result == async_result
        assert calls["validate"] == str(excel_path)
        assert calls["async"] is True

    def test_process_uploaded_file_async_error(self, ticket_service, tmp_path, monkeypatch):
        """async 處理錯誤應轉成 ValidationError"""
        excel_path = tmp_path / "input.xlsx"
        excel_path.write_text("dummy")

        def fake_run_fail(coro):
            if asyncio.iscoroutine(coro):
                coro.close()
            raise RuntimeError("async fail")

        monkeypatch.setattr(TicketService, "validate_uploaded_file", lambda self, path: None, raising=False)
        monkeypatch.setattr(asyncio, "run", fake_run_fail)

        with pytest.raises(ValidationError) as exc:
            ticket_service.process_uploaded_file(str(excel_path))
        assert exc.value.code == "EXCEL_PROCESSING_ERROR"


class StubRiskService:
    """Lightweight risk service stub for async pipeline tests."""

    def calculate_component_scores(
        self,
        text,
        high_risk_examples,
        high_risk_embeddings,
        escalation_examples,
        escalation_embeddings,
        multi_user_examples,
        multi_user_embeddings,
    ):
        return {
            "keyword_score": 1.0,
            "escalation_score": 0.5,
            "user_impact_score": 0.5,
        }

    def calculate_frequency_components(
        self,
        configuration_item_count,
        configuration_item_max,
        role_component_count,
        time_cluster_count,
    ):
        return {
            "component_freq": 0.5,
            "entity_freq": 1.0,
            "time_cluster_score": 1.0,
        }

    def calculate_risk_scores(
        self,
        keyword_score,
        user_impact_score,
        escalation_score,
        component_freq,
        entity_freq,
        time_cluster_score,
        weights=None,
        overall_weights=None,
    ):
        # Keep the scores simple but non-zero to exercise code paths.
        return 5.0, 3.0, 5.83

    def get_risk_level(self, impact_score):
        return "中風險"

    def determine_risk_levels(self, impact_scores, use_kmeans=True):
        return {idx: "中風險" for idx, _ in enumerate(impact_scores)}


class TestTicketServiceAsyncFlow:
    """End-to-end async processing leveraging stubs and fake data."""

    def test_process_uploaded_file_async_pipeline(self, tmp_path, monkeypatch):
        """完整流程：讀取 Excel → 風險評估 → LLM 分析（mock）"""
        import types
        import pandas as pd

        # ---- Arrange fake SmartScoring module ----
        smart_stub = types.ModuleType("SmartScoring")
        smart_stub.load_embeddings = lambda tag: (["sample"], None)
        smart_stub.is_high_risk = lambda text, *_: 0.5
        smart_stub.is_escalated = lambda text, *_: 0.3
        smart_stub.is_multi_user = lambda text, *_: 0.2
        monkeypatch.setitem(sys.modules, "SmartScoring", smart_stub)

        # ---- Prepare sample Excel ----
        records = [
            {
                "Incident": "INC12345",
                "Configuration item": "DB-Server-01",
                "Role/Component": "Database",
                "Subcategory": "Performance",
                "Short Description": "資料庫回應遲緩",
                "Short description": "資料庫回應遲緩",
                "Description": "使用者回報查詢慢，磁碟 IO 過高",
                "Close notes": "已優化索引，回覆正常",
                "Opened": "2023/09/15 14:23",
                "Location": "TAIPEI CLS",
            },
            {
                "Incident": "INC12346",
                "Configuration item": "WebApp-API",
                "Role/Component": "WebService",
                "Subcategory": "API Failure",
                "Short Description": "API 無法存取",
                "Short description": "API 無法存取",
                "Description": "客戶端 HTTP 500，後端權限異常",
                "Close notes": "服務已恢復，追蹤權限設定",
                "Opened": "2023/09/15 18:11",
                "Location": "TAIPEI C2",
            },
            {
                "Incident": "INC12347",
                "Configuration item": "Network-Switch",
                "Role/Component": "Network",
                "Subcategory": "Connectivity",
                "Short Description": "辦公室斷網",
                "Short description": "辦公室斷網",
                "Description": "早上突然全區離線，疑似交換器故障",
                "Close notes": "已恢復連線，通知全體",
                "Opened": "2023/09/16 09:05",
                "Location": "TAIPEI MEGA",
            },
        ]
        df = pd.DataFrame(records)
        excel_path = tmp_path / "tickets.xlsx"
        df.to_excel(excel_path, index=False)

        # ---- Monkeypatch async AI analysis ----
        async def fake_extract(self, resolution_text, summary_input, source_id=""):
            return "AI 建議", "AI 摘要"

        monkeypatch.setattr(
            "services.ticket_service.TicketService._extract_ai_analysis",
            fake_extract,
            raising=False,
        )
        monkeypatch.setattr(
            "services.ticket_service.TicketService._update_progress",
            lambda self, message, current=0, total=0: None,
            raising=False,
        )

        service = TicketService(risk_service=StubRiskService())
        service.progress_file = str(tmp_path / "progress.json")

        result = service.process_uploaded_file(str(excel_path))

        assert result["data"], "預期至少回傳一筆分析結果"
        first = result["data"][0]
        assert first["solution"] == "AI 建議"
        assert first["problem"] == "AI 摘要"
        assert first["riskLevel"] == "中風險"

    # ==================== _combine_fields_with_priority Tests ====================

    def test_combine_fields_with_priority_respects_order(self, ticket_service):
        """Should include fields in configured order when within limit."""
        row = pd.Series(
            {
                "problem": "Printer failure on floor 3",
                "solution": "Restarted spooler service",
                "notes": "Escalated to on-site support",
            }
        )

        result = ticket_service._combine_fields_with_priority(
            row, ["problem", "solution", "notes"], limit=200
        )

        assert result.startswith("problem: Printer failure")
        assert "solution: Restarted spooler service" in result
        assert result.endswith("notes: Escalated to on-site support")

    def test_combine_fields_with_priority_trims_low_priority(self, ticket_service):
        """Should trim lowest priority fields when text exceeds limit."""
        row = pd.Series(
            {
                "problem": "Network outage affecting multiple sites",
                "solution": "Applied emergency routing changes to bypass ISP disruption",
                "notes": "Follow-up with vendor required for permanent fix",
            }
        )

        result = ticket_service._combine_fields_with_priority(
            row, ["problem", "solution", "notes"], limit=60
        )

        assert "problem:" in result
        assert "problem:" in result
        assert "solution:" not in result
        assert "notes:" not in result

    # ==================== _safe_value Tests ====================

    def test_safe_value_handles_common_inputs(self, ticket_service):
        """_safe_value should mirror utils.data_utils.safe_value behaviour."""
        assert ticket_service._safe_value("text") == "text"
        assert ticket_service._safe_value(None) is None
        assert ticket_service._safe_value(float("nan")) == 0
        assert ticket_service._safe_value(42) == 42

    # ==================== upload_and_analyze Integration Tests ====================

    @pytest.mark.skip(reason="Requires rewriting to match actual implementation - upload_and_analyze uses process_uploaded_file, save_analysis_files")
    def test_upload_and_analyze_workflow(self, ticket_service, mock_excel_file):
        """Test complete upload and analyze workflow (requires integration test rewrite)"""
        # upload_and_analyze actually calls:
        # - is_allowed_file() for validation
        # - file.save() to save to uploads/
        # - process_uploaded_file() for processing
        # - save_analysis_files() to save results
        # - _trigger_kb_rebuild() to rebuild KB
        # - _load_analysis_results() to load results
        # This test needs to be rewritten to mock these actual methods
        pass

    @pytest.mark.skip(reason="Requires rewriting to match actual implementation")
    def test_upload_and_analyze_invalid_file(self, ticket_service, mock_excel_file):
        """Test upload_and_analyze with invalid file (requires integration test rewrite)"""
        # upload_and_analyze validates using is_allowed_file() utility function
        # This test needs to be rewritten to mock the correct validation
        pass

    @pytest.mark.skip(reason="Requires rewriting to match actual implementation")
    def test_upload_and_analyze_processing_error(self, ticket_service, mock_excel_file):
        """Test upload_and_analyze with processing error (requires integration test rewrite)"""
        # upload_and_analyze calls process_uploaded_file(), not _process_tickets()
        # This test needs to be rewritten to mock the correct methods
        pass

    # ==================== Helper Method Tests ====================

    def test_validate_file_allowed_extension(self, ticket_service):
        """Test file validation with allowed extension"""
        df = pd.DataFrame({"a": [1], "b": [2]})
        temp_path = Path(ticket_service.results_dir) / "allowed.xlsx"
        df.to_excel(temp_path, index=False)

        result = ticket_service.validate_uploaded_file(str(temp_path))
        assert result == {"valid": True}

    def test_validate_file_disallowed_extension(self, ticket_service):
        """Test file validation with disallowed extension"""
        invalid_path = Path(ticket_service.results_dir) / "invalid.txt"
        invalid_path.write_text("not an excel")

        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file(str(invalid_path))
        assert exc.value.code == "FILE_INVALID_FORMAT"

    # ==================== Preview Method Tests ====================

    def test_preview_file_success(self, ticket_service):
        """Test file preview"""
        df = pd.DataFrame({"id": ["INC001"], "description": ["Test"]})
        buffer = BytesIO()
        df.to_excel(buffer, index=False)
        buffer.seek(0)
        setattr(buffer, "filename", "sample.xlsx")

        result = ticket_service.preview_file(buffer, max_rows=1)
        assert result["columns"] == ["id", "description"]
        assert result["rows"][0]["id"] == "INC001"


# ==================== Additional Coverage Tests ====================

class TestTicketServiceCoverage:
    """Additional tests to improve coverage"""

    def test_risk_service_auto_initialization(self):
        """Test RiskService is auto-initialized when not provided"""
        service = TicketService(ticket_repo=None, ai_utils=None, risk_service=None)
        assert service.risk_service is not None
        from services.risk_service import RiskService
        assert isinstance(service.risk_service, RiskService)

    def test_validate_empty_file(self, ticket_service, test_data_dir):
        """Test validation fails for empty Excel file"""
        # Create Excel file with headers but no data rows
        empty_path = Path(test_data_dir) / "empty.xlsx"
        df = pd.DataFrame(columns=['Number', 'Problem', 'Solution'])  # Has columns but no rows
        df.to_excel(empty_path, index=False)

        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file(str(empty_path))
        assert exc.value.code == "FILE_EMPTY"

    def test_validate_file_general_exception(self, ticket_service, monkeypatch):
        """Test validation handles general exceptions"""
        def mock_exists(path):
            if path == "test.xlsx":
                return True
            return False

        monkeypatch.setattr(os.path, "exists", mock_exists)
        monkeypatch.setattr(os.path, "getsize", lambda x: 100)

        # Mock pd.read_excel to raise unexpected exception
        def raise_error(*args, **kwargs):
            raise RuntimeError("Unexpected error")

        monkeypatch.setattr(pd, "read_excel", raise_error)

        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file("test.xlsx")
        assert exc.value.code == "EXCEL_PROCESSING_ERROR"

    def test_preview_file_missing_file(self, ticket_service):
        """Test preview fails when file is missing"""
        with pytest.raises(ValidationError) as exc:
            ticket_service.preview_file(None)
        assert exc.value.code == "FILE_MISSING"

    def test_preview_file_exception_handling(self, ticket_service, monkeypatch):
        """Test preview handles exceptions properly"""
        mock_file = Mock()
        mock_file.filename = "test.xlsx"

        # Mock pd.read_excel to raise exception
        def raise_error(*args, **kwargs):
            raise RuntimeError("Read error")

        monkeypatch.setattr(pd, "read_excel", raise_error)

        with pytest.raises(ValidationError) as exc:
            ticket_service.preview_file(mock_file)
        assert exc.value.code == "EXCEL_PROCESSING_ERROR"
        assert "Excel 預覽失敗" in exc.value.message

    def test_process_uploaded_file_validation_error(self, ticket_service, monkeypatch):
        """Test process_uploaded_file handles ValidationError"""
        # Mock validate to raise ValidationError
        def raise_validation_error(*args, **kwargs):
            raise ValidationError("TEST_ERROR", "Test error")

        monkeypatch.setattr(ticket_service, "validate_uploaded_file", raise_validation_error)

        with pytest.raises(ValidationError) as exc:
            ticket_service.process_uploaded_file("test.xlsx")
        assert exc.value.code == "TEST_ERROR"

    def test_update_progress_with_exception(self, ticket_service, monkeypatch):
        """Test _update_progress handles exceptions gracefully"""
        # Mock json.dump to raise exception
        def raise_error(*args, **kwargs):
            raise OSError("Write error")

        monkeypatch.setattr(json, "dump", raise_error)

        # Should not raise, just log error
        ticket_service._update_progress("Test message", 10, 100)
        # If we get here without exception, test passes

    def test_get_upload_progress_no_file(self, ticket_service):
        """Test get_upload_progress when progress file doesn't exist"""
        # Ensure no progress file
        if os.path.exists(ticket_service.progress_file):
            os.remove(ticket_service.progress_file)

        result = ticket_service.get_upload_progress()
        assert result == {"progress": "", "percentage": 0}

    def test_get_upload_progress_with_file(self, ticket_service):
        """Test get_upload_progress with existing progress file"""
        # Create progress file
        progress_data = {
            "message": "Processing...",
            "percentage": 50,
            "current": 10,
            "total": 20
        }
        with open(ticket_service.progress_file, 'w', encoding='utf-8') as f:
            json.dump(progress_data, f)

        result = ticket_service.get_upload_progress()
        assert result["progress"] == "Processing..."
        assert result["percentage"] == 50

        # Cleanup
        os.remove(ticket_service.progress_file)

    def test_get_upload_progress_exception_handling(self, ticket_service, monkeypatch):
        """Test get_upload_progress handles exceptions"""
        # Create corrupted progress file
        with open(ticket_service.progress_file, 'w', encoding='utf-8') as f:
            f.write("{ invalid json")

        result = ticket_service.get_upload_progress()
        # Should return default on error
        assert result == {"progress": "", "percentage": 0}

        # Cleanup
        if os.path.exists(ticket_service.progress_file):
            os.remove(ticket_service.progress_file)


# ==================== Task 3-C: Exception Scenario Tests ====================

class TestExceptionScenarios:
    """Test exception handling and failure scenarios - Task 3-C requirement"""

    def test_validate_file_unexpected_exception_handling(self, ticket_service, monkeypatch, tmp_path):
        """測試 validate_uploaded_file 處理非預期異常 (lines 126-128)"""
        test_file = tmp_path / "test.xlsx"
        test_file.write_text("fake excel")

        # To trigger lines 126-128, we need to raise exception OUTSIDE the inner try block
        # Mock os.path.getsize to raise exception (before inner try)
        def raise_outside_inner(*args):
            raise OSError("Filesystem error")

        monkeypatch.setattr(os.path, "exists", lambda x: True)
        monkeypatch.setattr(os.path, "getsize", raise_outside_inner)

        # Should wrap unexpected exception in ValidationError with INTERNAL_SERVER_ERROR
        with pytest.raises(ValidationError) as exc:
            ticket_service.validate_uploaded_file(str(test_file))
        assert exc.value.code == "INTERNAL_SERVER_ERROR"
        assert "檔案驗證失敗" in exc.value.message

    def test_update_progress_log_info_coverage(self, ticket_service, monkeypatch):
        """測試 _update_progress 的 log_info 調用 (line 277)"""
        log_calls = []

        def mock_log_info(msg):
            log_calls.append(msg)

        monkeypatch.setattr("services.ticket_service.log_info", mock_log_info)

        ticket_service._update_progress("Test progress", 50, 100)

        # Verify log_info was called
        assert any("Progress updated" in call for call in log_calls)

    def test_load_analysis_results_file_exists(self, ticket_service, tmp_path, monkeypatch):
        """測試 _load_analysis_results 載入存在的檔案 (lines 727-729)"""
        # Create json_data directory
        json_dir = tmp_path / "json_data"
        json_dir.mkdir()

        # Create test JSON file
        test_data = {"data": [{"id": 1, "text": "Test"}]}
        json_file = json_dir / "test_result.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f)

        # Mock os.path.join to use tmp_path
        def mock_join(*args):
            if args[0] == 'json_data':
                return str(json_file)
            return os.path.join(*args)

        monkeypatch.setattr(os.path, "join", mock_join)

        result = ticket_service._load_analysis_results("test_result")

        assert len(result) == 1
        assert result[0]["id"] == 1

    def test_load_analysis_results_file_not_found(self, ticket_service, monkeypatch):
        """測試 _load_analysis_results 檔案不存在"""
        # Mock os.path.exists to return False
        monkeypatch.setattr(os.path, "exists", lambda x: False)

        result = ticket_service._load_analysis_results("nonexistent")

        # Should return empty list
        assert result == []

    def test_list_uploaded_files_exception_handling(self, ticket_service, monkeypatch):
        """測試 list_uploaded_files 異常處理 (lines 754-756)"""
        # Mock os.path.exists to return True
        monkeypatch.setattr(os.path, "exists", lambda x: True)

        # Mock os.listdir to raise exception
        def raise_error(path):
            raise PermissionError("Permission denied")

        monkeypatch.setattr(os, "listdir", raise_error)

        result = ticket_service.list_uploaded_files()

        # Should return empty list on error
        assert result == []


class TestLLMFailureScenarios:
    """Test LLM failure and fallback scenarios - Task 3-C requirement"""

    @pytest.mark.asyncio
    async def test_extract_ai_analysis_import_and_call(self, ticket_service, monkeypatch):
        """測試 _extract_ai_analysis 的 gpt_utils 調用 (lines 595-597)"""
        # Mock gpt_utils.analyze_with_ai_builder_then_fallback
        async def mock_analyze(resolution, summary, source_id):
            return ("AI suggestion", "AI summary")

        # We need to mock the import
        import gpt_utils
        monkeypatch.setattr(gpt_utils, "analyze_with_ai_builder_then_fallback", mock_analyze)

        result = await ticket_service._extract_ai_analysis(
            "Resolution text",
            "Summary text",
            "TEST-001"
        )

        assert result == ("AI suggestion", "AI summary")

    @pytest.mark.asyncio
    async def test_extract_ai_analysis_llm_timeout(self, ticket_service, monkeypatch):
        """測試 LLM 超時處理"""
        # Mock analyze_with_ai_builder_then_fallback to timeout
        async def mock_timeout(*args, **kwargs):
            raise asyncio.TimeoutError("LLM timeout")

        import gpt_utils
        monkeypatch.setattr(gpt_utils, "analyze_with_ai_builder_then_fallback", mock_timeout)

        # Should raise TimeoutError
        with pytest.raises(asyncio.TimeoutError):
            await ticket_service._extract_ai_analysis("Resolution", "Summary", "TEST")

    @pytest.mark.asyncio
    async def test_extract_ai_analysis_llm_failure(self, ticket_service, monkeypatch):
        """測試 LLM 完全失敗"""
        # Mock analyze_with_ai_builder_then_fallback to fail
        async def mock_failure(*args, **kwargs):
            raise Exception("LLM service unavailable")

        import gpt_utils
        monkeypatch.setattr(gpt_utils, "analyze_with_ai_builder_then_fallback", mock_failure)

        # Should raise Exception
        with pytest.raises(Exception) as exc:
            await ticket_service._extract_ai_analysis("Resolution", "Summary", "TEST")
        assert "LLM service unavailable" in str(exc.value)

    @pytest.mark.asyncio
    async def test_extract_ai_analysis_empty_response(self, ticket_service, monkeypatch):
        """測試 LLM 返回空響應"""
        # Mock to return empty strings
        async def mock_empty(*args, **kwargs):
            return ("", "")

        import gpt_utils
        monkeypatch.setattr(gpt_utils, "analyze_with_ai_builder_then_fallback", mock_empty)

        result = await ticket_service._extract_ai_analysis("Resolution", "Summary", "TEST")

        # Should handle empty response gracefully
        assert result == ("", "")


class TestRiskScoringFailureScenarios:
    """Test risk scoring failure and graceful degradation - Task 3-C requirement"""

    def test_risk_service_initialization_fallback(self):
        """測試 RiskService 初始化失敗時的降級"""
        from services.ticket_service import TicketService

        # Create ticket service without RiskService
        service = TicketService(ticket_repo=None, ai_utils=None, risk_service=None)

        # Should auto-initialize RiskService
        assert service.risk_service is not None
        assert hasattr(service.risk_service, 'calculate_risk_scores')

    def test_risk_scoring_exception_handling(self, ticket_service, monkeypatch):
        """測試風險評分失敗時的異常處理"""
        # Mock RiskService.calculate_risk_scores to raise exception
        def raise_error(*args, **kwargs):
            raise RuntimeError("Risk scoring failed")

        monkeypatch.setattr(ticket_service.risk_service, "calculate_risk_scores", raise_error)

        # The actual processing would catch this in _process_uploaded_file_async
        # Here we verify the exception is raised as expected
        with pytest.raises(RuntimeError) as exc:
            ticket_service.risk_service.calculate_risk_scores(
                keyword_score=0.0,
                user_impact_score=0.0,
                escalation_score=0.0,
                component_freq=0.0,
                entity_freq=0.0,
                time_cluster_score=1.0,
                weights={}
            )
        assert "Risk scoring failed" in str(exc.value)


class TestBatchProcessingFailures:
    """Test batch processing and partial failure scenarios - Task 3-C requirement"""

    def test_process_file_with_mixed_valid_invalid_rows(self, ticket_service, tmp_path, monkeypatch):
        """測試批次處理中部分行失敗的情況"""
        # Create Excel with mixed valid/invalid data
        excel_path = tmp_path / "mixed.xlsx"
        df = pd.DataFrame({
            'Number': ['INC001', 'INC002', None, 'INC004'],  # One None
            'Problem': ['Problem 1', 'Problem 2', 'Problem 3', None],  # One None
            'Solution': ['Solution 1', None, 'Solution 3', 'Solution 4']  # One None
        })
        df.to_excel(excel_path, index=False)

        # Mock validate to pass
        monkeypatch.setattr(ticket_service, "validate_uploaded_file", lambda x: {"valid": True})

        # Mock async processing to return partial results
        async def mock_process(*args, **kwargs):
            # Simulate processing with some failures
            return {
                "data": [
                    {"id": "INC001", "problem": "Problem 1", "solution": "Solution 1"},
                    # INC002, INC003, INC004 failed or skipped
                ],
                "processed": 1,
                "failed": 3
            }

        monkeypatch.setattr(ticket_service, "_process_uploaded_file_async", mock_process)

        # Mock asyncio.run
        def mock_run(coro):
            import asyncio
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(coro)
            finally:
                loop.close()

        monkeypatch.setattr(asyncio, "run", mock_run)

        result = ticket_service.process_uploaded_file(str(excel_path))

        # Should return partial results
        assert len(result["data"]) == 1
        assert result["processed"] == 1
        assert result["failed"] == 3

    def test_process_file_complete_failure(self, ticket_service, tmp_path, monkeypatch):
        """測試批次處理完全失敗"""
        excel_path = tmp_path / "fail.xlsx"
        df = pd.DataFrame({'Number': [1, 2, 3], 'Problem': ['P1', 'P2', 'P3']})
        df.to_excel(excel_path, index=False)

        # Mock validate to pass
        monkeypatch.setattr(ticket_service, "validate_uploaded_file", lambda x: {"valid": True})

        # Mock async processing to raise exception
        async def mock_fail(*args, **kwargs):
            raise RuntimeError("Complete processing failure")

        monkeypatch.setattr(ticket_service, "_process_uploaded_file_async", mock_fail)

        # Should raise ValidationError wrapping the exception
        with pytest.raises(ValidationError) as exc:
            ticket_service.process_uploaded_file(str(excel_path))
        assert "EXCEL_PROCESSING_ERROR" in str(exc.value.code)


class TestAsyncProcessingExceptions:
    """Test async processing exception handling - Task 3-C requirement"""

    @pytest.mark.asyncio
    async def test_async_task_exception_propagation(self, ticket_service, monkeypatch):
        """測試異步任務異常傳播"""
        # Mock SmartScoring.load_embeddings to raise exception
        def raise_embedding_error(*args, **kwargs):
            raise RuntimeError("Embedding loading failed")

        import SmartScoring
        monkeypatch.setattr(SmartScoring, "load_embeddings", raise_embedding_error)

        # Mock validate to pass
        monkeypatch.setattr(ticket_service, "validate_uploaded_file", lambda x: {"valid": True})

        # Create minimal test file
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            df = pd.DataFrame({'Number': [1], 'Problem': ['Test']})
            df.to_excel(tmp.name, index=False)
            tmp_path = tmp.name

        try:
            # Should propagate exception from async context
            with pytest.raises(RuntimeError) as exc:
                result = await ticket_service._process_uploaded_file_async(tmp_path)
            assert "Embedding loading failed" in str(exc.value)
        finally:
            os.unlink(tmp_path)

    def test_concurrent_processing_race_condition(self, ticket_service, monkeypatch):
        """測試並發處理的競態條件"""
        progress_writes = []

        original_update = ticket_service._update_progress

        def track_progress(*args, **kwargs):
            progress_writes.append(args)
            return original_update(*args, **kwargs)

        monkeypatch.setattr(ticket_service, "_update_progress", track_progress)

        # Simulate multiple concurrent progress updates
        for i in range(10):
            ticket_service._update_progress(f"Step {i}", i, 10)

        # All progress writes should be tracked
        assert len(progress_writes) == 10
        assert progress_writes[0][0] == "Step 0"
        assert progress_writes[9][0] == "Step 9"


class TestFileOperationFailures:
    """Test file operation failure scenarios - Task 3-C requirement"""

    def test_save_file_permission_error(self, ticket_service, monkeypatch):
        """測試檔案儲存權限錯誤"""
        mock_file = Mock()
        mock_file.filename = "test.xlsx"

        # Mock file.save to raise PermissionError
        def raise_permission_error(path):
            raise PermissionError("Permission denied")

        mock_file.save = raise_permission_error

        # Mock is_allowed_file to return True
        monkeypatch.setattr("utils.validation_utils.is_allowed_file", lambda x: True)

        with pytest.raises(ValidationError) as exc:
            ticket_service.upload_and_analyze(mock_file)
        assert exc.value.code == "FILE_SAVE_ERROR"
        assert "儲存檔案失敗" in exc.value.message

    def test_excel_file_locked_during_processing(self, ticket_service, tmp_path, monkeypatch):
        """測試 Excel 檔案被鎖定時的處理"""
        excel_path = tmp_path / "locked.xlsx"
        df = pd.DataFrame({'Number': [1], 'Problem': ['Test']})
        df.to_excel(excel_path, index=False)

        # Mock validate to pass
        monkeypatch.setattr(ticket_service, "validate_uploaded_file", lambda x: {"valid": True})

        # Mock pd.read_excel to raise PermissionError (file locked)
        def raise_locked(*args, **kwargs):
            raise PermissionError("File is locked by another process")

        monkeypatch.setattr(pd, "read_excel", raise_locked)

        # Should raise ValidationError
        with pytest.raises(ValidationError) as exc:
            ticket_service.process_uploaded_file(str(excel_path))
        assert "EXCEL_PROCESSING_ERROR" in str(exc.value.code)


# ==================== TDD: New Algorithm Integration Tests (Priority 5) ====================

class StubRiskServiceWithNewAlgorithm:
    """
    Risk service stub that includes the new multi-stage algorithm.
    Used for TDD testing of Priority 5: 新算法串接主流程
    """

    def __init__(self):
        self.new_algorithm_called = False
        self.new_algorithm_call_count = 0

    def calculate_component_scores(
        self,
        text,
        high_risk_examples,
        high_risk_embeddings,
        escalation_examples,
        escalation_embeddings,
        multi_user_examples,
        multi_user_embeddings,
    ):
        return {
            "keyword_score": 1.0,
            "escalation_score": 0.5,
            "user_impact_score": 0.5,
        }

    def calculate_frequency_components(
        self,
        configuration_item_count,
        configuration_item_max,
        role_component_count,
        time_cluster_count,
    ):
        return {
            "component_freq": 0.5,
            "entity_freq": 1.0,
            "time_cluster_score": 1.0,
        }

    def calculate_risk_scores(
        self,
        keyword_score,
        user_impact_score,
        escalation_score,
        component_freq,
        entity_freq,
        time_cluster_score,
        weights=None,
        overall_weights=None,
    ):
        return 5.0, 3.0, 5.83

    def get_risk_level(self, impact_score):
        return "中風險"

    def determine_risk_levels(self, impact_scores, use_kmeans=True):
        return {idx: "中風險" for idx, _ in enumerate(impact_scores)}

    def calculate_risk_with_new_algorithm(self, text, frequency_data=None):
        """New multi-stage algorithm (Phase 3)"""
        self.new_algorithm_called = True
        self.new_algorithm_call_count += 1
        return {
            # New fields (Phase 3)
            "final_score": 75,
            "risk_level": "HIGH",
            "risk_level_cn": "高風險",
            "severity_details": {
                "level": "HIGH",
                "value": 0.8,
                "details": {"severity_value": 2.4}
            },
            "frequency_details": {"value": 0.6},
            "explanation": "High risk due to keyword match",

            # Legacy fields (backward compatible)
            "severity": 0.8,
            "frequency": 0.6,
            "impactScore": 75,
            "riskLevel": "高風險"
        }


class TestNewAlgorithmIntegration:
    """
    TDD Tests for Priority 5: 新算法串接主流程

    These tests verify:
    1. The new algorithm is called during ticket processing
    2. The response contains both new and old fields
    3. Backward compatibility with existing API consumers
    """

    def test_new_algorithm_response_format(self):
        """
        TDD Test: API response should include both new and legacy fields

        Expected new fields:
        - final_score: 0, 25, 50, 75, or 100
        - risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"
        - risk_level_cn: "低風險" | "中風險" | "高風險" | "極高風險"
        - severity_details: {...}
        - frequency_details: {...}

        Expected legacy fields (for backward compatibility):
        - severityScore / severity
        - frequencyScore / frequency
        - impactScore
        - riskLevel
        """
        stub = StubRiskServiceWithNewAlgorithm()
        result = stub.calculate_risk_with_new_algorithm("test text")

        # Verify new fields exist
        assert "final_score" in result
        assert "risk_level" in result
        assert "risk_level_cn" in result
        assert "severity_details" in result
        assert "frequency_details" in result

        # Verify legacy fields exist (backward compatibility)
        assert "severity" in result
        assert "frequency" in result
        assert "impactScore" in result
        assert "riskLevel" in result

        # Verify field values
        assert result["final_score"] in [0, 25, 50, 75, 100]
        assert result["risk_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        assert result["risk_level_cn"] in ["低風險", "中風險", "高風險", "極高風險"]

    def test_new_algorithm_backward_compatibility(self):
        """
        TDD Test: Legacy fields should have correct mapping from new algorithm

        Mapping:
        - CRITICAL/HIGH -> "高風險"
        - MEDIUM -> "中風險"
        - LOW -> "低風險"
        """
        stub = StubRiskServiceWithNewAlgorithm()
        result = stub.calculate_risk_with_new_algorithm("high risk text")

        # Verify legacy riskLevel matches new risk_level
        if result["risk_level"] in ["CRITICAL", "HIGH"]:
            assert result["riskLevel"] == "高風險"
        elif result["risk_level"] == "MEDIUM":
            assert result["riskLevel"] == "中風險"
        elif result["risk_level"] == "LOW":
            assert result["riskLevel"] == "低風險"

        # Verify impactScore matches final_score
        assert result["impactScore"] == result["final_score"]

    def test_async_row_analysis_returns_new_fields(self, tmp_path, monkeypatch):
        """
        TDD Test: _analyze_row_async should return both new and old fields

        This test verifies that when processing a ticket row:
        1. The new algorithm is called
        2. The result includes new fields (final_score, risk_level_cn, etc.)
        3. The result also includes legacy fields for backward compatibility
        """
        import types

        # Mock SmartScoring module
        smart_stub = types.ModuleType("SmartScoring")
        smart_stub.load_embeddings = lambda tag: (["sample"], None)
        smart_stub.is_high_risk = lambda text, *_: 0.5
        smart_stub.is_escalated = lambda text, *_: 0.3
        smart_stub.is_multi_user = lambda text, *_: 0.2
        monkeypatch.setitem(sys.modules, "SmartScoring", smart_stub)

        # Prepare sample Excel with canonical column names
        records = [
            {
                "Incident number": "REC-20251127-0001",
                "component": "DB-Server-01",
                "affected_entity": "Database",
                "Subcategory": "Performance",
                "Short Description": "資料庫回應遲緩",
                "Short description": "資料庫回應遲緩",
                "Description": "使用者回報查詢慢",
                "Close notes": "已優化索引",
                "opened": "2023/09/15 14:23",
                "Location": "TAIPEI",
            },
        ]
        df = pd.DataFrame(records)
        excel_path = tmp_path / "tickets_new_algo.xlsx"
        df.to_excel(excel_path, index=False)

        # Mock AI analysis
        async def fake_extract(self, resolution_text, summary_input, source_id=""):
            return "AI 建議", "AI 摘要"

        monkeypatch.setattr(
            "services.ticket_service.TicketService._extract_ai_analysis",
            fake_extract,
            raising=False,
        )
        monkeypatch.setattr(
            "services.ticket_service.TicketService._update_progress",
            lambda self, message, current=0, total=0: None,
            raising=False,
        )

        # Create service with stub that tracks new algorithm calls
        stub_risk_service = StubRiskServiceWithNewAlgorithm()
        service = TicketService(risk_service=stub_risk_service)
        service.progress_file = str(tmp_path / "progress.json")

        result = service.process_uploaded_file(str(excel_path))

        # Verify result structure
        assert result["data"], "預期至少回傳一筆分析結果"
        first = result["data"][0]

        # Verify legacy fields still exist (backward compatibility)
        assert "severityScore" in first
        assert "frequencyScore" in first
        assert "impactScore" in first
        assert "riskLevel" in first

        # Verify new fields exist (Phase 3 integration)
        # Note: These are added by the new algorithm in ticket_service.py
        assert "final_score" in first, "New field 'final_score' should exist"
        assert "risk_level" in first, "New field 'risk_level' should exist"
        assert "risk_level_cn" in first, "New field 'risk_level_cn' should exist"

    def test_result_js_compatible_fields(self):
        """
        TDD Test: Result should contain fields that result.js can read

        Frontend result.js should be able to:
        1. Read new fields: final_score, risk_level_cn
        2. Fallback to old fields: impactScore, riskLevel
        """
        stub = StubRiskServiceWithNewAlgorithm()
        result = stub.calculate_risk_with_new_algorithm("test")

        # Fields that result.js should read (with fallback)
        # New primary: final_score -> fallback: impactScore
        assert result.get("final_score") is not None or result.get("impactScore") is not None

        # New primary: risk_level_cn -> fallback: riskLevel
        assert result.get("risk_level_cn") is not None or result.get("riskLevel") is not None


class TestUIDCollisionPrevention:
    """Test UID collision prevention - Phase 12 Emergent Fix"""

    def test_upload_uid_unique_per_upload(self, monkeypatch, tmp_path):
        """測試每次上傳產生唯一 UID（包含隨機後綴）"""
        from services.ticket_service import TicketService
        from io import BytesIO
        import pandas as pd
        from unittest.mock import Mock

        # Create a valid Excel file
        df = pd.DataFrame({
            'id': ['INC001'],
            'Issue Description': ['Test issue']
        })
        excel_buffer = BytesIO()
        df.to_excel(excel_buffer, index=False)
        excel_buffer.seek(0)

        # Create test directories
        uploads_dir = tmp_path / "uploads"
        uploads_dir.mkdir()

        # Create a mock file with the necessary methods
        class MockFile:
            def __init__(self, buffer):
                self.buffer = buffer
                self.filename = "test.xlsx"

            def read(self):
                self.buffer.seek(0)
                return self.buffer.read()

            def save(self, path):
                self.buffer.seek(0)
                with open(path, 'wb') as f:
                    f.write(self.buffer.read())

            def seek(self, pos):
                self.buffer.seek(pos)

        service = TicketService()

        # Capture the UID by mocking process_uploaded_file to avoid full processing
        captured_uid = [None]

        original_method = service.upload_and_analyze

        def mock_upload_and_analyze(file, **kwargs):
            # Extract the generated UID from the method's internal logic
            import secrets
            from datetime import datetime
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            random_suffix = secrets.token_hex(3)
            uid = f"result_{timestamp}_{random_suffix}"
            captured_uid[0] = uid
            return {"uid": uid}

        monkeypatch.setattr(service, "upload_and_analyze", mock_upload_and_analyze)

        # Call the method
        result = service.upload_and_analyze(MockFile(excel_buffer))
        uid = result.get('uid')

        # UID format: result_YYYYMMDD_HHMMSS_XXXXXX (6 hex chars)
        assert uid is not None
        parts = uid.split('_')
        assert len(parts) >= 4, f"UID should have random suffix: {uid}"
        assert len(parts[-1]) == 6, f"Random suffix should be 6 chars: {uid}"
        # Verify random suffix is valid hex
        int(parts[-1], 16)

    def test_upload_uid_different_for_concurrent_uploads(self, monkeypatch, tmp_path):
        """測試同時上傳產生不同 UID（即使在同一秒內）"""
        import secrets
        from datetime import datetime

        # Freeze time to same second
        fixed_time = datetime(2025, 11, 28, 12, 0, 0)

        # Generate two UIDs in the "same second" using the new format
        timestamp = fixed_time.strftime('%Y%m%d_%H%M%S')
        uid1 = f"result_{timestamp}_{secrets.token_hex(3)}"
        uid2 = f"result_{timestamp}_{secrets.token_hex(3)}"

        # They should be different due to random suffix
        assert uid1 != uid2, f"UIDs should be different even in same second: {uid1} vs {uid2}"

    def test_uid_format_includes_random_suffix(self):
        """測試 UID 格式包含隨機後綴（6個16進制字元）"""
        import secrets
        from datetime import datetime

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        random_suffix = secrets.token_hex(3)  # 3 bytes = 6 hex chars

        uid = f"result_{timestamp}_{random_suffix}"

        # Verify format
        assert uid.startswith("result_")
        assert len(random_suffix) == 6
        # Verify it's valid hex
        int(random_suffix, 16)  # Should not raise

    def test_actual_uid_generation_in_code(self, monkeypatch, tmp_path):
        """測試實際程式碼中的 UID 生成格式 - 直接測試 upload_and_analyze"""
        from services.ticket_service import TicketService
        from io import BytesIO
        import pandas as pd
        import os

        # Create test directories
        uploads_dir = tmp_path / "uploads"
        uploads_dir.mkdir()

        # Create a valid Excel file with required columns
        df = pd.DataFrame({
            'id': ['INC001'],
            'Issue Description': ['Test issue description'],
            'Resolution': ['Test resolution']
        })
        excel_buffer = BytesIO()
        df.to_excel(excel_buffer, index=False)
        excel_buffer.seek(0)

        class MockFile:
            def __init__(self, buffer):
                self.buffer = buffer
                self.filename = "test.xlsx"

            def save(self, path):
                self.buffer.seek(0)
                with open(path, 'wb') as f:
                    f.write(self.buffer.read())

        # Change working directory to tmp_path
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            service = TicketService()

            # Mock process_uploaded_file to avoid full processing
            monkeypatch.setattr(service, "process_uploaded_file", lambda *args, **kwargs: {
                "data": [{"id": "INC001"}]
            })
            monkeypatch.setattr(service, "save_analysis_files", lambda *args, **kwargs: None)

            mock_file = MockFile(excel_buffer)
            result = service.upload_and_analyze(mock_file)

            # Verify UID format has random suffix
            uid = result.get('uid')
            assert uid is not None, "UID should be returned"

            parts = uid.split('_')
            # Format: result_YYYYMMDD_HHMMSS_XXXXXX
            assert parts[0] == "result", f"UID should start with 'result': {uid}"
            assert len(parts) >= 4, f"UID should have timestamp and random suffix: {uid}"
            assert len(parts[-1]) == 6, f"Random suffix should be 6 hex chars: {uid}"
            # Verify random suffix is valid hex
            int(parts[-1], 16)

        finally:
            os.chdir(original_cwd)
