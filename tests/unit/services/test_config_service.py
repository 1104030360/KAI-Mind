import os
from pathlib import Path

import pytest

from core import ValidationError
import services.config_service as config_service


@pytest.fixture
def service(monkeypatch, tmp_path):
    class DummyLoader:
        def __init__(self):
            self.weight = {"severityWeight": 0.6, "frequencyWeight": 0.4, "total": 1.0}
            self.prompt = {"key": "value"}

        def get_weight_config(self):
            return self.weight

        def save_weight_config(self, config):
            self.weight = config

        def get_prompt_config(self):
            return self.prompt

        def save_prompt_config(self, config):
            self.prompt = config

    loader = DummyLoader()
    monkeypatch.setattr(config_service, "get_config_loader", lambda: loader, raising=False)
    return config_service.ConfigService()


def test_get_weight_config_success(service):
    assert service.get_weight_config()["total"] == 1.0


def test_get_weight_config_error(monkeypatch):
    class BrokenLoader:
        def get_weight_config(self):
            raise RuntimeError("boom")

    monkeypatch.setattr(config_service, "get_config_loader", lambda: BrokenLoader(), raising=False)
    svc = config_service.ConfigService()
    with pytest.raises(ValidationError):
        svc.get_weight_config()


def test_update_weight_config_validation_error(service):
    with pytest.raises(ValidationError):
        service.update_weight_config(0.7, 0.2)


def test_update_weight_config_save_error(monkeypatch, service):
    def broken(config):
        raise RuntimeError("boom")

    monkeypatch.setattr(service.config_loader, "save_weight_config", broken)
    with pytest.raises(ValidationError):
        service.update_weight_config(0.5, 0.5)


def test_update_weight_config_success(service):
    updated = service.update_weight_config(0.55, 0.45)
    assert updated["severityWeight"] == 0.55


def test_prompt_config_methods(service, monkeypatch):
    assert service.get_prompt_config() == {"key": "value"}
    assert service.update_prompt_config({"a": 1}) == {"a": 1}

    def broken(config):
        raise RuntimeError("boom")

    monkeypatch.setattr(service.config_loader, "save_prompt_config", broken)
    with pytest.raises(ValidationError):
        service.update_prompt_config({"b": 2})


def test_storage_address(monkeypatch, service, tmp_path):
    target = tmp_path / "storage"
    target.mkdir()
    monkeypatch.setattr(config_service, "read_sync_path", lambda: str(target), raising=False)
    monkeypatch.setattr(config_service, "validate_path_writable", lambda path: True, raising=False)

    info = service.get_storage_address()
    assert info["exists"] is True

    monkeypatch.setattr(config_service, "write_sync_path", lambda path: None, raising=False)
    result = service.update_storage_address(str(target))
    assert result["writable"] is True

    with pytest.raises(ValidationError):
        service.update_storage_address("")

    monkeypatch.setattr(config_service, "validate_path_writable", lambda path: False, raising=False)
    with pytest.raises(ValidationError):
        service.update_storage_address(str(target))


def test_validate_path(monkeypatch, service, tmp_path):
    monkeypatch.setattr(config_service, "validate_path_writable", lambda path: True, raising=False)
    assert service.validate_path(str(tmp_path))["valid"] is True
    assert service.validate_path("")["valid"] is False


def test_sentence_crud(monkeypatch, service):
    sentences = {"risk": ["a", "b"]}

    def fake_save(sentence, category):
        sentences.setdefault(category, []).append(sentence)

    def fake_delete(sentence, category):
        sentences.setdefault(category, [])
        if sentence in sentences[category]:
            sentences[category].remove(sentence)
            return True
        return False

    def fake_edit(old, new, category):
        idx = sentences[category].index(old)
        sentences[category][idx] = new

    monkeypatch.setattr(config_service, "get_all_sentences", lambda category: sentences.get(category, []), raising=False)
    monkeypatch.setattr(config_service, "save_sentence", fake_save, raising=False)
    monkeypatch.setattr(config_service, "delete_sentence", fake_delete, raising=False)
    monkeypatch.setattr(config_service, "edit_sentence", fake_edit, raising=False)

    assert service.get_all_sentences("risk") == ["a", "b"]
    assert service.add_sentence("risk", " c ")["status"] == "success"
    assert service.delete_sentence("risk", "a")["status"] == "success"

    with pytest.raises(ValidationError):
        service.add_sentence("risk", " ")

    monkeypatch.setattr(config_service, "edit_sentence", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")), raising=False)
    with pytest.raises(ValidationError):
        service.update_sentence("risk", "b", "new")


def test_prompt_crud(monkeypatch, service):
    prompts = []
    monkeypatch.setattr(config_service, "get_all_prompts", lambda: prompts, raising=False)
    monkeypatch.setattr(config_service, "save_prompt", lambda name, text: (True, "ok", prompts.append({"name": name, "text": text})), raising=False)
    monkeypatch.setattr(config_service, "delete_prompt", lambda name: (True, "ok", prompts.clear()), raising=False)

    assert service.get_all_prompts() == []
    assert service.add_prompt("demo", "content")["status"] == "success"
    assert service.delete_prompt("demo")["status"] == "success"

    with pytest.raises(ValidationError):
        service.add_prompt("", "text")
    with pytest.raises(ValidationError):
        service.add_prompt("name", "")


def test_prompt_map(monkeypatch, service):
    monkeypatch.setattr(config_service, "get_prompt_map", lambda: {"a": 1}, raising=False)
    assert service.get_prompt_map() == {"a": 1}

    monkeypatch.setattr(config_service, "save_prompt_map", lambda data: None, raising=False)
    assert service.update_prompt_map({"b": 2})["status"] == "success"

    monkeypatch.setattr(config_service, "save_prompt_map", lambda data: (_ for _ in ()).throw(RuntimeError("boom")), raising=False)
    with pytest.raises(ValidationError):
        service.update_prompt_map({"c": 3})


def test_clear_folder(monkeypatch, service, tmp_path):
    import core.config_loader

    # Mock BASE_DIR to tmp_path so whitelisted folders within it are allowed
    monkeypatch.setattr(core.config_loader, "BASE_DIR", tmp_path)

    # Use a whitelisted folder name ('uploads' is in ALLOWED_DELETE_FOLDERS)
    folder = tmp_path / "uploads"
    folder.mkdir()
    (folder / "file1.txt").write_text("x")
    (folder / "file2.txt").write_text("y")

    result = service.clear_folder(str(folder))
    assert result["deleted_count"] == 2

    with pytest.raises(ValidationError):
        service.clear_folder("")

    # 不存在的資料夾會被建立並回傳成功 (use whitelisted 'cache' folder)
    missing_result = service.clear_folder("cache")
    assert missing_result["status"] == "success"
    assert missing_result["deleted_count"] == 0


class TestClearFolderSecurity:
    """Test clear_folder security validation - Phase 12 Emergent Fix"""

    def test_clear_folder_rejects_absolute_path_outside_project(self, monkeypatch, tmp_path):
        """測試拒絕專案外的絕對路徑"""
        from services.config_service import ConfigService

        service = ConfigService()

        # Dangerous paths that should be rejected
        dangerous_paths = [
            "/tmp",
            "/etc",
            "/var",
            "/home",
            os.path.expanduser("~"),
            "/Users",
        ]

        for dangerous_path in dangerous_paths:
            with pytest.raises(ValidationError, match="不允許清空此資料夾"):
                service.clear_folder(dangerous_path)

    def test_clear_folder_rejects_path_traversal(self, monkeypatch, tmp_path):
        """測試拒絕路徑穿越攻擊"""
        from services.config_service import ConfigService

        service = ConfigService()

        # Path traversal attempts
        traversal_paths = [
            "../../../etc/passwd",
            "uploads/../../../tmp",
            "cache/../../..",
            "json_data/../../sensitive",
        ]

        for traversal_path in traversal_paths:
            with pytest.raises(ValidationError, match="不允許清空此資料夾"):
                service.clear_folder(traversal_path)

    def test_clear_folder_accepts_whitelisted_folder_names(self, tmp_path, monkeypatch):
        """測試接受白名單內的資料夾名稱（使用相對路徑）"""
        from services.config_service import ConfigService
        import core.config_loader

        # Mock BASE_DIR to tmp_path so absolute paths within it are allowed
        monkeypatch.setattr(core.config_loader, "BASE_DIR", tmp_path)

        service = ConfigService()

        # Create test folders using whitelisted names
        whitelisted = ['uploads', 'cache', 'json_data', 'chat_history']

        for folder_name in whitelisted:
            test_folder = tmp_path / folder_name
            test_folder.mkdir(exist_ok=True)
            (test_folder / "test.txt").write_text("test")

            # Test with relative folder name (this is what the API actually receives)
            result = service.clear_folder(folder_name)
            assert result["status"] == "success"

    def test_clear_folder_rejects_non_whitelisted_folder(self, monkeypatch):
        """測試拒絕非白名單內的資料夾"""
        from services.config_service import ConfigService

        service = ConfigService()

        # Non-whitelisted folder names
        non_whitelisted = [
            'sensitive_data',
            'private',
            'secrets',
            'config',
            '.git',
            '__pycache__',
        ]

        for folder_name in non_whitelisted:
            with pytest.raises(ValidationError, match="不允許清空此資料夾"):
                service.clear_folder(folder_name)
