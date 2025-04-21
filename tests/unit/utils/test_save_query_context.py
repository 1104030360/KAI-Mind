"""
Test utils/save_query_context.py
測試查詢上下文儲存

Tests for:
- save_query_context() - Save query context to chat history
"""

import pytest
import json
from pathlib import Path


class TestSaveQueryContext:
    """Test save_query_context() function"""

    def test_save_query_context_new_file(self, tmp_path, monkeypatch):
        """測試創建新聊天歷史檔案"""
        from utils.save_query_context import save_query_context

        chat_dir = tmp_path / "chat_history"
        chat_dir.mkdir()

        # Change working directory
        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            save_query_context(
                chat_id="test_session_001",
                query="測試查詢",
                result_type="semantic",
                filter_info={"category": "硬體故障"},
                result_summary="找到3筆相關工單"
            )

            chat_file = chat_dir / "test_session_001.json"
            assert chat_file.exists()

            # Verify content
            content = json.loads(chat_file.read_text(encoding='utf-8'))
            assert isinstance(content, list)
            assert len(content) == 1
            assert content[0]["role"] == "user"
            assert content[0]["content"] == "測試查詢"
            assert "context" in content[0]

        finally:
            os.chdir(original_cwd)

    def test_save_query_context_append_to_existing(self, tmp_path, monkeypatch):
        """測試追加到已存在的聊天歷史"""
        from utils.save_query_context import save_query_context

        chat_dir = tmp_path / "chat_history"
        chat_dir.mkdir()

        # Create existing chat history
        chat_file = chat_dir / "test_session_002.json"
        existing_history = [
            {"role": "user", "content": "第一個查詢"},
            {"role": "assistant", "content": "第一個回應"}
        ]
        chat_file.write_text(json.dumps(existing_history, ensure_ascii=False), encoding='utf-8')

        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            save_query_context(
                chat_id="test_session_002",
                query="第二個查詢",
                result_type="sql",
                filter_info=None,
                result_summary="查詢結果"
            )

            # Verify context added to last message
            content = json.loads(chat_file.read_text(encoding='utf-8'))
            assert len(content) == 2
            assert "context" in content[-1]
            assert content[-1]["context"]["query"] == "第二個查詢"

        finally:
            os.chdir(original_cwd)

    def test_save_query_context_with_all_params(self, tmp_path):
        """測試包含所有參數"""
        from utils.save_query_context import save_query_context

        chat_dir = tmp_path / "chat_history"
        chat_dir.mkdir()

        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            save_query_context(
                chat_id="test_session_003",
                query="如何解決藍屏問題？",
                result_type="hybrid",
                filter_info={"subcategory": "硬體故障", "location": "台北"},
                result_summary="找到5筆相似工單，平均相似度0.92"
            )

            chat_file = chat_dir / "test_session_003.json"
            content = json.loads(chat_file.read_text(encoding='utf-8'))

            context = content[0]["context"]
            assert context["type"] == "hybrid"
            assert context["query"] == "如何解決藍屏問題？"
            assert context["filters"]["subcategory"] == "硬體故障"
            assert context["summary"] == "找到5筆相似工單，平均相似度0.92"

        finally:
            os.chdir(original_cwd)

    def test_save_query_context_creates_directory(self, tmp_path):
        """測試自動創建目錄"""
        from utils.save_query_context import save_query_context

        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            # chat_history directory doesn't exist yet
            save_query_context(
                chat_id="test_session_004",
                query="測試",
                result_type="semantic"
            )

            chat_dir = tmp_path / "chat_history"
            assert chat_dir.exists()

        finally:
            os.chdir(original_cwd)

    def test_save_query_context_invalid_existing_format(self, tmp_path):
        """測試現有檔案格式錯誤時重新初始化"""
        from utils.save_query_context import save_query_context

        chat_dir = tmp_path / "chat_history"
        chat_dir.mkdir()

        # Create file with invalid format (not a list)
        chat_file = chat_dir / "test_session_005.json"
        chat_file.write_text(json.dumps({"invalid": "format"}, ensure_ascii=False), encoding='utf-8')

        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            save_query_context(
                chat_id="test_session_005",
                query="測試",
                result_type="semantic"
            )

            # Should reinitialize with valid format
            content = json.loads(chat_file.read_text(encoding='utf-8'))
            assert isinstance(content, list)

        finally:
            os.chdir(original_cwd)


class TestEdgeCases:
    """Test edge cases"""

    def test_save_query_context_unicode(self, tmp_path):
        """測試 Unicode 字元"""
        from utils.save_query_context import save_query_context

        chat_dir = tmp_path / "chat_history"
        chat_dir.mkdir()

        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            save_query_context(
                chat_id="unicode_test",
                query="測試中文查詢📊💻",
                result_type="semantic",
                filter_info={"類別": "硬體故障"},
                result_summary="找到結果"
            )

            chat_file = chat_dir / "unicode_test.json"
            content = json.loads(chat_file.read_text(encoding='utf-8'))

            assert "測試中文查詢📊💻" in content[0]["content"]

        finally:
            os.chdir(original_cwd)

    def test_save_query_context_none_optional_params(self, tmp_path):
        """測試可選參數為 None"""
        from utils.save_query_context import save_query_context

        chat_dir = tmp_path / "chat_history"
        chat_dir.mkdir()

        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            save_query_context(
                chat_id="minimal_test",
                query="測試",
                result_type="semantic",
                filter_info=None,
                result_summary=None
            )

            chat_file = chat_dir / "minimal_test.json"
            content = json.loads(chat_file.read_text(encoding='utf-8'))

            context = content[0]["context"]
            assert context["filters"] is None
            assert context["summary"] is None

        finally:
            os.chdir(original_cwd)
