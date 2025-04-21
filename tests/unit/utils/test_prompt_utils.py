"""
Test utils/prompt_utils.py
測試 GPT 提示詞管理工具

Tests for:
- ensure_gpt_data_dir() - Ensure data directory exists
- read_json() - Read JSON with default fallback
- write_json() - Write object to JSON
- get_all_prompts() - Get all prompts
- save_prompt() - Save new prompt
- delete_prompt() - Delete prompt or category
- get_prompt_map() - Get prompt mapping
- save_prompt_map() - Save prompt mapping
- get_prompt_for_use() - Get prompt by use type
"""

import pytest
import json
from pathlib import Path


class TestEnsureGptDataDir:
    """Test ensure_gpt_data_dir() function"""

    def test_ensure_gpt_data_dir_creates_directory(self, tmp_path, monkeypatch):
        """測試創建 GPT 資料目錄"""
        from utils.prompt_utils import ensure_gpt_data_dir

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        ensure_gpt_data_dir()

        assert gpt_dir.exists()

    def test_ensure_gpt_data_dir_idempotent(self, tmp_path, monkeypatch):
        """測試多次調用不會出錯"""
        from utils.prompt_utils import ensure_gpt_data_dir

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        ensure_gpt_data_dir()
        ensure_gpt_data_dir()  # Should not raise error

        assert gpt_dir.exists()


class TestReadJson:
    """Test read_json() function"""

    def test_read_json_existing_file(self, tmp_path):
        """測試讀取已存在的 JSON 檔案"""
        from utils.prompt_utils import read_json

        test_file = tmp_path / "test.json"
        test_data = {"key": "value", "number": 42}
        test_file.write_text(json.dumps(test_data), encoding='utf-8')

        result = read_json(str(test_file))

        assert result == test_data

    def test_read_json_nonexistent_file_default_dict(self, tmp_path):
        """測試讀取不存在的檔案返回預設空字典"""
        from utils.prompt_utils import read_json

        result = read_json(str(tmp_path / "nonexistent.json"))

        assert result == {}

    def test_read_json_nonexistent_file_custom_default(self, tmp_path):
        """測試自訂預設值"""
        from utils.prompt_utils import read_json

        custom_default = {"default": "data"}
        result = read_json(str(tmp_path / "nonexistent.json"), default=custom_default)

        assert result == custom_default

    def test_read_json_unicode_content(self, tmp_path):
        """測試讀取 Unicode 內容"""
        from utils.prompt_utils import read_json

        test_file = tmp_path / "test.json"
        test_data = {"prompt": "請摘要以下內容", "category": "測試"}
        test_file.write_text(json.dumps(test_data, ensure_ascii=False), encoding='utf-8')

        result = read_json(str(test_file))

        assert result["prompt"] == "請摘要以下內容"
        assert result["category"] == "測試"


class TestWriteJson:
    """Test write_json() function"""

    def test_write_json_creates_file(self, tmp_path, monkeypatch):
        """測試創建 JSON 檔案"""
        from utils.prompt_utils import write_json

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        test_file = gpt_dir / "test.json"
        test_data = {"key": "value"}

        write_json(str(test_file), test_data)

        assert test_file.exists()

    def test_write_json_correct_content(self, tmp_path, monkeypatch):
        """測試寫入正確內容"""
        from utils.prompt_utils import write_json, read_json

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        test_file = gpt_dir / "test.json"
        test_data = {"prompts": ["prompt1", "prompt2"], "category": "test"}

        write_json(str(test_file), test_data)

        # Read back and verify
        read_data = read_json(str(test_file))
        assert read_data == test_data

    def test_write_json_unicode_content(self, tmp_path, monkeypatch):
        """測試寫入 Unicode 內容"""
        from utils.prompt_utils import write_json, read_json

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        test_file = gpt_dir / "test.json"
        test_data = {"prompt": "請分析工單內容並提供解決方案"}

        write_json(str(test_file), test_data)

        read_data = read_json(str(test_file))
        assert read_data["prompt"] == "請分析工單內容並提供解決方案"


class TestGetAllPrompts:
    """Test get_all_prompts() function"""

    def test_get_all_prompts_empty(self, tmp_path, monkeypatch):
        """測試空提示詞返回空字典"""
        from utils.prompt_utils import get_all_prompts

        prompt_file = tmp_path / "gpt_prompts.json"
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        result = get_all_prompts()

        assert result == {}

    def test_get_all_prompts_wrapped_structure(self, tmp_path, monkeypatch):
        """測試返回包裝結構"""
        from utils.prompt_utils import get_all_prompts

        prompt_file = tmp_path / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({
            "summary": ["請摘要", "請總結"],
            "solution": ["請提供解決方案"]
        }), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        result = get_all_prompts()

        # Should be wrapped in {"prompts": [...]}
        assert "summary" in result
        assert "prompts" in result["summary"]
        assert result["summary"]["prompts"] == ["請摘要", "請總結"]


class TestSavePrompt:
    """Test save_prompt() function"""

    def test_save_prompt_new_task(self, tmp_path, monkeypatch):
        """測試儲存新任務的提示詞"""
        from utils.prompt_utils import save_prompt

        gpt_dir = tmp_path / "gpt_data"
        prompt_file = gpt_dir / "gpt_prompts.json"

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        success, message, all_prompts = save_prompt("summary", "請摘要以下內容")

        assert success is True
        assert message == 'success'
        assert "summary" in all_prompts
        assert "請摘要以下內容" in all_prompts["summary"]

    def test_save_prompt_append_to_existing(self, tmp_path, monkeypatch):
        """測試追加到已存在的任務"""
        from utils.prompt_utils import save_prompt

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()
        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({"summary": ["已存在的提示詞"]}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        success, message, all_prompts = save_prompt("summary", "新的提示詞")

        assert success is True
        assert len(all_prompts["summary"]) == 2
        assert "已存在的提示詞" in all_prompts["summary"]
        assert "新的提示詞" in all_prompts["summary"]

    def test_save_prompt_duplicate_rejected(self, tmp_path, monkeypatch):
        """測試重複提示詞被拒絕"""
        from utils.prompt_utils import save_prompt

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()
        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({"summary": ["已存在"]}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        success, message, all_prompts = save_prompt("summary", "已存在")

        assert success is False
        assert "已存在" in message

    def test_save_prompt_empty_task(self, tmp_path, monkeypatch):
        """測試空任務名稱"""
        from utils.prompt_utils import save_prompt

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        success, message, all_prompts = save_prompt("", "提示詞")

        assert success is False
        assert "缺少" in message

    def test_save_prompt_empty_prompt_text(self, tmp_path, monkeypatch):
        """測試空提示詞內容"""
        from utils.prompt_utils import save_prompt

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        success, message, all_prompts = save_prompt("summary", "")

        assert success is False


class TestDeletePrompt:
    """Test delete_prompt() function"""

    def test_delete_prompt_specific(self, tmp_path, monkeypatch):
        """測試刪除特定提示詞"""
        from utils.prompt_utils import delete_prompt

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()
        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({"summary": ["提示1", "提示2"]}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))
        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(gpt_dir / "map.json"))

        success, message, all_prompts = delete_prompt("summary", "提示1")

        assert success is True
        assert "提示1" not in all_prompts["summary"]
        assert "提示2" in all_prompts["summary"]

    def test_delete_prompt_entire_category(self, tmp_path, monkeypatch):
        """測試刪除整個類別"""
        from utils.prompt_utils import delete_prompt

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()
        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({"summary": ["提示1", "提示2"], "solution": ["提示3"]}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))
        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(gpt_dir / "map.json"))

        success, message, all_prompts = delete_prompt("summary", prompt_text=None)

        assert success is True
        assert "summary" not in all_prompts
        assert "solution" in all_prompts

    def test_delete_prompt_nonexistent_category(self, tmp_path, monkeypatch):
        """測試刪除不存在的類別"""
        from utils.prompt_utils import delete_prompt

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()
        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        success, message, all_prompts = delete_prompt("nonexistent")

        assert success is False
        assert "找不到" in message


class TestGetPromptMap:
    """Test get_prompt_map() function"""

    def test_get_prompt_map_existing(self, tmp_path, monkeypatch):
        """測試獲取已存在的映射"""
        from utils.prompt_utils import get_prompt_map

        map_file = tmp_path / "map.json"
        map_data = {"summary": "summarize", "solution": "solve"}
        map_file.write_text(json.dumps(map_data), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(map_file))

        result = get_prompt_map()

        assert result == map_data

    def test_get_prompt_map_empty(self, tmp_path, monkeypatch):
        """測試空映射返回空字典"""
        from utils.prompt_utils import get_prompt_map

        map_file = tmp_path / "nonexistent.json"
        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(map_file))

        result = get_prompt_map()

        assert result == {}


class TestSavePromptMap:
    """Test save_prompt_map() function"""

    def test_save_prompt_map_success(self, tmp_path, monkeypatch):
        """測試儲存映射成功"""
        from utils.prompt_utils import save_prompt_map

        gpt_dir = tmp_path / "gpt_data"
        map_file = gpt_dir / "map.json"

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(map_file))

        mapping_data = {"summary": "summarize", "solution": "solve"}
        success, message = save_prompt_map(mapping_data)

        assert success is True
        assert message == 'success'

    def test_save_prompt_map_empty_data(self, tmp_path, monkeypatch):
        """測試空資料"""
        from utils.prompt_utils import save_prompt_map

        gpt_dir = tmp_path / "gpt_data"
        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))

        success, message = save_prompt_map(None)

        assert success is False


class TestGetPromptForUse:
    """Test get_prompt_for_use() function"""

    def test_get_prompt_for_use_direct_match(self, tmp_path, monkeypatch):
        """測試直接匹配"""
        from utils.prompt_utils import get_prompt_for_use

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()

        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({"summary": ["請摘要內容"]}), encoding='utf-8')

        map_file = gpt_dir / "map.json"
        map_file.write_text(json.dumps({}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))
        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(map_file))

        result = get_prompt_for_use("summary")

        assert result["prompt"] == "請摘要內容"

    def test_get_prompt_for_use_with_mapping(self, tmp_path, monkeypatch):
        """測試通過映射獲取"""
        from utils.prompt_utils import get_prompt_for_use

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()

        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({"summarize": ["請摘要"]}), encoding='utf-8')

        map_file = gpt_dir / "map.json"
        map_file.write_text(json.dumps({"summary": "summarize"}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))
        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(map_file))

        result = get_prompt_for_use("summary")

        assert result["prompt"] == "請摘要"

    def test_get_prompt_for_use_nonexistent(self, tmp_path, monkeypatch):
        """測試不存在的類型返回空提示"""
        from utils.prompt_utils import get_prompt_for_use

        gpt_dir = tmp_path / "gpt_data"
        gpt_dir.mkdir()

        prompt_file = gpt_dir / "gpt_prompts.json"
        prompt_file.write_text(json.dumps({}), encoding='utf-8')

        map_file = gpt_dir / "map.json"
        map_file.write_text(json.dumps({}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))
        monkeypatch.setattr("utils.prompt_utils.MAP_FILE", str(map_file))

        result = get_prompt_for_use("nonexistent")

        assert result["prompt"] == ""


class TestEdgeCases:
    """Test edge cases"""

    def test_save_prompt_unicode(self, tmp_path, monkeypatch):
        """測試儲存 Unicode 提示詞"""
        from utils.prompt_utils import save_prompt

        gpt_dir = tmp_path / "gpt_data"
        prompt_file = gpt_dir / "gpt_prompts.json"

        monkeypatch.setattr("utils.prompt_utils.GPT_DATA_DIR", str(gpt_dir))
        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        success, _, all_prompts = save_prompt("test", "請分析工單並提供解決方案📊")

        assert success is True
        assert "請分析工單並提供解決方案📊" in all_prompts["test"]

    def test_get_all_prompts_single_string_converted_to_list(self, tmp_path, monkeypatch):
        """測試單一字串轉換為列表"""
        from utils.prompt_utils import get_all_prompts

        prompt_file = tmp_path / "gpt_prompts.json"
        # Store as single string instead of list
        prompt_file.write_text(json.dumps({"summary": "單一提示"}), encoding='utf-8')

        monkeypatch.setattr("utils.prompt_utils.PROMPT_FILE", str(prompt_file))

        result = get_all_prompts()

        # Should be wrapped as list
        assert isinstance(result["summary"]["prompts"], list)
