"""
Test utils/sentence_utils.py
測試句子資料庫管理

Tests for:
- ensure_sentence_dir() - Ensure directory exists
- get_file_path() - Get file path for tag
- get_all_sentences() - Retrieve all sentences
- save_sentence() - Save new sentence
- delete_sentence() - Delete sentence
- edit_sentence() - Edit existing sentence
"""

import pytest
import json
from pathlib import Path


class TestEnsureSentenceDir:
    """Test ensure_sentence_dir() function"""

    def test_ensure_sentence_dir_creates_directory(self, tmp_path, monkeypatch):
        """測試創建句子目錄"""
        from utils.sentence_utils import ensure_sentence_dir

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        ensure_sentence_dir()

        assert sentence_dir.exists()

    def test_ensure_sentence_dir_idempotent(self, tmp_path, monkeypatch):
        """測試多次調用不會出錯"""
        from utils.sentence_utils import ensure_sentence_dir

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        ensure_sentence_dir()
        ensure_sentence_dir()  # Should not raise error

        assert sentence_dir.exists()


class TestGetFilePath:
    """Test get_file_path() function"""

    def test_get_file_path_high_risk(self, tmp_path, monkeypatch):
        """測試高風險標籤路徑"""
        from utils.sentence_utils import get_file_path

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        path = get_file_path("high_risk")

        assert path == str(sentence_dir / "high_risk.json")

    def test_get_file_path_escalate(self, tmp_path, monkeypatch):
        """測試升級標籤路徑"""
        from utils.sentence_utils import get_file_path

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        path = get_file_path("escalate")

        assert path == str(sentence_dir / "escalate.json")

    def test_get_file_path_multi_user(self, tmp_path, monkeypatch):
        """測試多用戶標籤路徑"""
        from utils.sentence_utils import get_file_path

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        path = get_file_path("multi_user")

        assert path == str(sentence_dir / "multi_user.json")


class TestGetAllSentences:
    """Test get_all_sentences() function"""

    def test_get_all_sentences_empty(self, tmp_path, monkeypatch):
        """測試空句子庫返回空列表"""
        from utils.sentence_utils import get_all_sentences

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        result = get_all_sentences()

        assert result == []

    def test_get_all_sentences_with_data(self, tmp_path, monkeypatch):
        """測試有資料時正確返回"""
        from utils.sentence_utils import get_all_sentences

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create test data files
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([
            {"text": "火災"},
            {"text": "爆炸"}
        ], ensure_ascii=False), encoding='utf-8')

        escalate_file = sentence_dir / "escalate.json"
        escalate_file.write_text(json.dumps([
            {"text": "全公司無法連線"}
        ], ensure_ascii=False), encoding='utf-8')

        result = get_all_sentences()

        assert len(result) == 3
        assert {"text": "火災", "tag": "high_risk"} in result
        assert {"text": "爆炸", "tag": "high_risk"} in result
        assert {"text": "全公司無法連線", "tag": "escalate"} in result

    def test_get_all_sentences_missing_files(self, tmp_path, monkeypatch):
        """測試部分檔案不存在"""
        from utils.sentence_utils import get_all_sentences

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Only create one file
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([{"text": "測試"}], ensure_ascii=False), encoding='utf-8')

        result = get_all_sentences()

        # Should only return data from existing file
        assert len(result) == 1
        assert result[0]["text"] == "測試"


class TestSaveSentence:
    """Test save_sentence() function"""

    def test_save_sentence_new_file(self, tmp_path, monkeypatch):
        """測試儲存到新檔案"""
        from utils.sentence_utils import save_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        success, message, data = save_sentence("火災", "high_risk")

        assert success is True
        assert message == "success"
        assert (sentence_dir / "high_risk.json").exists()

    def test_save_sentence_append_to_existing(self, tmp_path, monkeypatch):
        """測試追加到已存在檔案"""
        from utils.sentence_utils import save_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create existing file
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([{"text": "爆炸"}], ensure_ascii=False), encoding='utf-8')

        success, message, data = save_sentence("火災", "high_risk")

        assert success is True

        # Verify both sentences exist
        saved_data = json.loads(high_risk_file.read_text(encoding='utf-8'))
        assert len(saved_data) == 2
        assert {"text": "爆炸"} in saved_data
        assert {"text": "火災"} in saved_data

    def test_save_sentence_duplicate_rejected(self, tmp_path, monkeypatch):
        """測試拒絕重複句子"""
        from utils.sentence_utils import save_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create existing file
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([{"text": "火災"}], ensure_ascii=False), encoding='utf-8')

        success, message, data = save_sentence("火災", "high_risk")

        assert success is False
        assert message == "duplicate"

    def test_save_sentence_invalid_tag(self, tmp_path, monkeypatch):
        """測試無效標籤"""
        from utils.sentence_utils import save_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        success, message, data = save_sentence("測試", "invalid_tag")

        assert success is False
        assert message == "invalid tag"

    def test_save_sentence_unicode(self, tmp_path, monkeypatch):
        """測試儲存 Unicode 字元"""
        from utils.sentence_utils import save_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        success, message, data = save_sentence("測試中文句子📊", "high_risk")

        assert success is True

        # Verify saved correctly
        high_risk_file = sentence_dir / "high_risk.json"
        saved_data = json.loads(high_risk_file.read_text(encoding='utf-8'))
        assert saved_data[0]["text"] == "測試中文句子📊"


class TestDeleteSentence:
    """Test delete_sentence() function"""

    def test_delete_sentence_success(self, tmp_path, monkeypatch):
        """測試成功刪除句子"""
        from utils.sentence_utils import delete_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create file with multiple sentences
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([
            {"text": "火災"},
            {"text": "爆炸"}
        ], ensure_ascii=False), encoding='utf-8')

        success, message, data = delete_sentence("火災", "high_risk")

        assert success is True
        assert message == "success"

        # Verify deleted
        saved_data = json.loads(high_risk_file.read_text(encoding='utf-8'))
        assert len(saved_data) == 1
        assert saved_data[0]["text"] == "爆炸"

    def test_delete_sentence_not_found(self, tmp_path, monkeypatch):
        """測試刪除不存在的句子"""
        from utils.sentence_utils import delete_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create file
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([{"text": "火災"}], ensure_ascii=False), encoding='utf-8')

        success, message, data = delete_sentence("不存在", "high_risk")

        assert success is True  # Still succeeds (no-op)

    def test_delete_sentence_invalid_tag(self, tmp_path, monkeypatch):
        """測試無效標籤"""
        from utils.sentence_utils import delete_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        success, message, data = delete_sentence("測試", "invalid_tag")

        assert success is False
        assert message == "invalid input"

    def test_delete_sentence_file_not_exists(self, tmp_path, monkeypatch):
        """測試檔案不存在"""
        from utils.sentence_utils import delete_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        success, message, data = delete_sentence("測試", "high_risk")

        assert success is False
        assert message == "not found"


class TestEditSentence:
    """Test edit_sentence() function"""

    def test_edit_sentence_success(self, tmp_path, monkeypatch):
        """測試成功編輯句子"""
        from utils.sentence_utils import edit_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create file
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([{"text": "舊句子"}], ensure_ascii=False), encoding='utf-8')

        success, message, data = edit_sentence("舊句子", "新句子", "high_risk")

        assert success is True
        assert message == "success"

        # Verify edited
        saved_data = json.loads(high_risk_file.read_text(encoding='utf-8'))
        assert saved_data[0]["text"] == "新句子"

    def test_edit_sentence_not_found(self, tmp_path, monkeypatch):
        """測試編輯不存在的句子"""
        from utils.sentence_utils import edit_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        sentence_dir.mkdir(parents=True)
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create file
        high_risk_file = sentence_dir / "high_risk.json"
        high_risk_file.write_text(json.dumps([{"text": "存在"}], ensure_ascii=False), encoding='utf-8')

        success, message, data = edit_sentence("不存在", "新句子", "high_risk")

        assert success is False
        assert message == "not found"

    def test_edit_sentence_invalid_tag(self, tmp_path, monkeypatch):
        """測試無效標籤"""
        from utils.sentence_utils import edit_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        success, message, data = edit_sentence("舊", "新", "invalid_tag")

        assert success is False
        assert message == "invalid input"

    def test_edit_sentence_empty_inputs(self, tmp_path, monkeypatch):
        """測試空輸入"""
        from utils.sentence_utils import edit_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        success1, _, _ = edit_sentence("", "新", "high_risk")
        success2, _, _ = edit_sentence("舊", "", "high_risk")

        assert success1 is False
        assert success2 is False


class TestIntegrationScenarios:
    """Test real-world scenarios"""

    def test_full_crud_workflow(self, tmp_path, monkeypatch):
        """測試完整 CRUD 流程"""
        from utils.sentence_utils import save_sentence, get_all_sentences, edit_sentence, delete_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        # Create
        save_sentence("火災", "high_risk")
        save_sentence("爆炸", "high_risk")

        # Read
        sentences = get_all_sentences()
        assert len(sentences) == 2

        # Update
        edit_sentence("火災", "火災警報", "high_risk")
        sentences = get_all_sentences()
        assert any(s["text"] == "火災警報" for s in sentences)

        # Delete
        delete_sentence("爆炸", "high_risk")
        sentences = get_all_sentences()
        assert len(sentences) == 1

    def test_multiple_tags(self, tmp_path, monkeypatch):
        """測試多個標籤"""
        from utils.sentence_utils import save_sentence, get_all_sentences

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        save_sentence("火災", "high_risk")
        save_sentence("全公司斷網", "escalate")
        save_sentence("影響100人", "multi_user")

        sentences = get_all_sentences()

        assert len(sentences) == 3
        assert any(s["tag"] == "high_risk" for s in sentences)
        assert any(s["tag"] == "escalate" for s in sentences)
        assert any(s["tag"] == "multi_user" for s in sentences)


class TestEdgeCases:
    """Test edge cases"""

    def test_save_sentence_very_long_text(self, tmp_path, monkeypatch):
        """測試超長文本"""
        from utils.sentence_utils import save_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        long_text = "測試" * 1000
        success, _, _ = save_sentence(long_text, "high_risk")

        assert success is True

    def test_save_sentence_special_characters(self, tmp_path, monkeypatch):
        """測試特殊字元"""
        from utils.sentence_utils import save_sentence

        sentence_dir = tmp_path / "data" / "sentences"
        monkeypatch.setattr("utils.sentence_utils.SENTENCE_DIR", str(sentence_dir))

        special_text = "測試 \n\t\r 特殊字元 & < > \" '"
        success, _, _ = save_sentence(special_text, "high_risk")

        assert success is True
