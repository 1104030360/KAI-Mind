"""
Test core/config_loader.py
測試配置載入器

Tests for:
- load_config() - Load Flask configuration
- get_config_loader() - Singleton instance
- ensure_directories() - Directory creation
- initialize_app() - App initialization
- ConfigLoader.get_flask_config() - Flask config dict
- ConfigLoader.get_weight_config() - Weight configuration
"""

import pytest
import json
from pathlib import Path


class TestConfigLoader:
    """Test ConfigLoader class"""

    def test_get_config_loader_singleton(self):
        """測試 get_config_loader() 返回單例"""
        from core.config_loader import get_config_loader

        loader1 = get_config_loader()
        loader2 = get_config_loader()

        assert loader1 is loader2, "Should return same instance (singleton)"

    def test_load_config_returns_dict(self):
        """測試 load_config() 返回配置字典"""
        from core.config_loader import load_config

        config = load_config()

        assert isinstance(config, dict), "Should return a dictionary"
        assert "SECRET_KEY" in config
        assert "MAX_CONTENT_LENGTH" in config
        assert "UPLOAD_FOLDER" in config

    def test_flask_config_structure(self):
        """測試 Flask 配置結構完整性"""
        from core.config_loader import get_config_loader

        loader = get_config_loader()
        config = loader.get_flask_config()

        # Required Flask settings
        assert "SECRET_KEY" in config
        assert "MAX_CONTENT_LENGTH" in config
        assert "SESSION_TYPE" in config

        # Power Automate URLs
        assert "POWERAUTOMATE_URL" in config
        assert "POWERAUTOMATE_CLASSIFY_URL" in config
        assert "POWERAUTOMATE_SUMMARY_URL" in config

        # Paths
        assert "DATABASE_PATH" in config
        assert "UPLOAD_FOLDER" in config
        assert "CACHE_DIR" in config

        # KMeans thresholds
        assert "KMEANS_MIN_COUNT" in config
        assert "KMEANS_MIN_RANGE" in config
        assert "KMEANS_MIN_STDDEV" in config

    def test_kmeans_thresholds_values(self):
        """測試 KMeans 聚類閾值的預設值"""
        from core.config_loader import get_config_loader

        loader = get_config_loader()
        config = loader.get_flask_config()

        assert config["KMEANS_MIN_COUNT"] == 4
        assert config["KMEANS_MIN_RANGE"] == 5.0
        assert config["KMEANS_MIN_STDDEV"] == 3.0

    def test_get_weight_config_default(self, tmp_path, monkeypatch):
        """測試權重配置預設值（當配置檔不存在時）"""
        from core.config_loader import ConfigLoader, CONFIG_DIR

        # Mock CONFIG_DIR to tmp_path
        test_config_dir = tmp_path / "config"
        monkeypatch.setattr("core.config_loader.CONFIG_DIR", test_config_dir)

        loader = ConfigLoader()
        config = loader.get_weight_config()

        # Check default values
        assert config["severityWeight"] == 0.6
        assert config["frequencyWeight"] == 0.4
        assert config["total"] == 1.0

        # Check that file was created
        weight_file = test_config_dir / "weight_config.json"
        assert weight_file.exists(), "Default config file should be created"

    def test_get_weight_config_from_file(self, tmp_path, monkeypatch):
        """測試從檔案載入權重配置"""
        from core.config_loader import ConfigLoader

        # Create test config directory
        test_config_dir = tmp_path / "config"
        test_config_dir.mkdir()

        # Create test weight config file
        weight_file = test_config_dir / "weight_config.json"
        test_config = {
            "severityWeight": 0.7,
            "frequencyWeight": 0.3,
            "total": 1.0
        }
        weight_file.write_text(json.dumps(test_config, ensure_ascii=False))

        # Mock CONFIG_DIR
        monkeypatch.setattr("core.config_loader.CONFIG_DIR", test_config_dir)

        loader = ConfigLoader()
        config = loader.get_weight_config()

        assert config["severityWeight"] == 0.7
        assert config["frequencyWeight"] == 0.3

    def test_save_weight_config_valid(self, tmp_path, monkeypatch):
        """測試儲存有效的權重配置"""
        from core.config_loader import ConfigLoader

        test_config_dir = tmp_path / "config"
        test_config_dir.mkdir()
        monkeypatch.setattr("core.config_loader.CONFIG_DIR", test_config_dir)

        loader = ConfigLoader()
        new_config = {
            "severityWeight": 0.8,
            "frequencyWeight": 0.2
        }

        # Should not raise exception
        loader.save_weight_config(new_config)

        # Verify file was created with correct values
        weight_file = test_config_dir / "weight_config.json"
        assert weight_file.exists()

        saved_config = json.loads(weight_file.read_text())
        assert saved_config["severityWeight"] == 0.8
        assert saved_config["frequencyWeight"] == 0.2
        assert saved_config["total"] == 1.0

    def test_save_weight_config_invalid_sum(self, tmp_path, monkeypatch):
        """測試儲存權重總和不為 1.0 的配置（應該失敗）"""
        from core.config_loader import ConfigLoader

        test_config_dir = tmp_path / "config"
        test_config_dir.mkdir()
        monkeypatch.setattr("core.config_loader.CONFIG_DIR", test_config_dir)

        loader = ConfigLoader()
        invalid_config = {
            "severityWeight": 0.7,
            "frequencyWeight": 0.4  # Sum = 1.1 (invalid)
        }

        with pytest.raises(ValueError, match="Weight sum"):
            loader.save_weight_config(invalid_config)

    def test_ensure_directories(self, tmp_path, monkeypatch):
        """測試 ensure_directories() 創建所有必要目錄"""
        from core.config_loader import ensure_directories, BASE_DIR

        # Mock BASE_DIR
        test_base_dir = tmp_path / "test_app"
        monkeypatch.setattr("core.config_loader.BASE_DIR", test_base_dir)

        # Mock get_flask_config to return test paths
        def mock_get_flask_config():
            return {
                "UPLOAD_FOLDER": str(test_base_dir / "uploads"),
                "OUTPUT_CLUSTERED": str(test_base_dir / "output_clustered"),
                "OUTPUT_UNCLUSTERED": str(test_base_dir / "output_unclustered"),
                "CACHE_DIR": str(test_base_dir / "cache"),
                "CHAT_HISTORY_DIR": str(test_base_dir / "chat_history"),
                "STORAGE_DIR": str(test_base_dir / "storage"),
                "TEMP_DIR": str(test_base_dir / "temp"),
                "JSON_DATA_DIR": str(test_base_dir / "json_data"),
            }

        from core.config_loader import ConfigLoader
        monkeypatch.setattr(ConfigLoader, "get_flask_config", lambda self: mock_get_flask_config())

        # Call ensure_directories
        ensure_directories()

        # Verify directories were created
        assert (test_base_dir / "uploads").exists()
        assert (test_base_dir / "cache").exists()
        assert (test_base_dir / "chat_history").exists()

    def test_cleanup_lock_file(self, tmp_path, monkeypatch):
        """測試 cleanup_lock_file() 移除鎖定檔案"""
        from core.config_loader import cleanup_lock_file, BASE_DIR

        test_base_dir = tmp_path / "test_app"
        test_base_dir.mkdir()
        monkeypatch.setattr("core.config_loader.BASE_DIR", test_base_dir)

        # Create a mock lock file
        lock_file = test_base_dir / "kb_building.lock"
        lock_file.write_text("lock")

        assert lock_file.exists(), "Lock file should exist before cleanup"

        # Mock get_flask_config
        def mock_get_flask_config():
            return {"LOCK_FILE": "kb_building.lock"}

        from core.config_loader import ConfigLoader
        monkeypatch.setattr(ConfigLoader, "get_flask_config", lambda self: mock_get_flask_config())

        # Call cleanup
        cleanup_lock_file()

        # Verify lock file was removed
        assert not lock_file.exists(), "Lock file should be removed"

    def test_cleanup_cache(self, tmp_path, monkeypatch):
        """測試 cleanup_cache() 清空快取目錄中的 JSON 檔案"""
        from core.config_loader import cleanup_cache, BASE_DIR

        test_base_dir = tmp_path / "test_app"
        cache_dir = test_base_dir / "cache"
        cache_dir.mkdir(parents=True)

        # Create some mock cache files
        (cache_dir / "cache1.json").write_text("{}")
        (cache_dir / "cache2.json").write_text("{}")
        (cache_dir / "other_file.txt").write_text("text")  # Should NOT be deleted

        monkeypatch.setattr("core.config_loader.BASE_DIR", test_base_dir)

        def mock_get_flask_config():
            return {"CACHE_DIR": str(cache_dir)}

        from core.config_loader import ConfigLoader
        monkeypatch.setattr(ConfigLoader, "get_flask_config", lambda self: mock_get_flask_config())

        # Call cleanup
        cleanup_cache()

        # Verify JSON files were removed but txt file remains
        assert not (cache_dir / "cache1.json").exists()
        assert not (cache_dir / "cache2.json").exists()
        assert (cache_dir / "other_file.txt").exists(), "Non-JSON files should not be deleted"

    def test_initialize_app_integration(self, tmp_path, monkeypatch):
        """測試 initialize_app() 完整流程"""
        from core.config_loader import initialize_app, BASE_DIR

        test_base_dir = tmp_path / "test_app"
        test_base_dir.mkdir()
        monkeypatch.setattr("core.config_loader.BASE_DIR", test_base_dir)

        # Create lock file and cache files
        lock_file = test_base_dir / "kb_building.lock"
        lock_file.write_text("lock")

        cache_dir = test_base_dir / "cache"
        cache_dir.mkdir()
        (cache_dir / "test_cache.json").write_text("{}")

        # Mock get_flask_config
        def mock_get_flask_config():
            return {
                "LOCK_FILE": "kb_building.lock",
                "CACHE_DIR": str(cache_dir),
                "UPLOAD_FOLDER": str(test_base_dir / "uploads"),
                "OUTPUT_CLUSTERED": str(test_base_dir / "output"),
                "OUTPUT_UNCLUSTERED": str(test_base_dir / "output"),
                "CHAT_HISTORY_DIR": str(test_base_dir / "chat"),
                "STORAGE_DIR": str(test_base_dir / "storage"),
                "TEMP_DIR": str(test_base_dir / "temp"),
                "JSON_DATA_DIR": str(test_base_dir / "json"),
            }

        from core.config_loader import ConfigLoader
        monkeypatch.setattr(ConfigLoader, "get_flask_config", lambda self: mock_get_flask_config())

        # Call initialize_app (should run ensure_directories, cleanup_lock_file, cleanup_cache)
        initialize_app()

        # Verify results
        assert not lock_file.exists(), "Lock file should be removed"
        assert not (cache_dir / "test_cache.json").exists(), "Cache should be cleared"
        assert (test_base_dir / "uploads").exists(), "Directories should be created"


class TestSecurityValidation:
    """Test security-related configuration validation - Phase 12 Emergent Fix"""

    def test_secret_key_production_validation_fails_with_default(self, monkeypatch):
        """測試生產環境使用預設 SECRET_KEY 應該失敗"""
        from core.config_loader import validate_production_config, DEFAULT_SECRET_KEY

        # Set production environment with the default (insecure) key
        monkeypatch.setenv("FLASK_ENV", "production")
        monkeypatch.setenv("SECRET_KEY", DEFAULT_SECRET_KEY)  # Explicitly use default key

        # Create a config dict with the default key (simulates loading)
        config = {"SECRET_KEY": DEFAULT_SECRET_KEY}

        # Should raise ValueError in production with default key
        with pytest.raises(ValueError, match="SECRET_KEY"):
            validate_production_config(config)

    def test_secret_key_production_validation_passes_with_custom_key(self, monkeypatch):
        """測試生產環境使用自訂 SECRET_KEY 應該通過"""
        from core.config_loader import ConfigLoader, validate_production_config

        # Set production environment with custom key
        monkeypatch.setenv("FLASK_ENV", "production")
        monkeypatch.setenv("SECRET_KEY", "my-secure-production-key-32chars!")

        loader = ConfigLoader()
        loader._config_cache = {}  # Clear cache

        config = loader.get_flask_config()

        # Should not raise
        validate_production_config(config)
        assert config["SECRET_KEY"] == "my-secure-production-key-32chars!"

    def test_secret_key_dev_mode_allows_default(self, monkeypatch):
        """測試開發環境允許使用預設 SECRET_KEY"""
        from core.config_loader import ConfigLoader, validate_production_config

        # Set development environment
        monkeypatch.setenv("FLASK_ENV", "development")
        monkeypatch.delenv("SECRET_KEY", raising=False)

        loader = ConfigLoader()
        loader._config_cache = {}

        config = loader.get_flask_config()

        # Should not raise in development
        validate_production_config(config)  # No error expected

    def test_secret_key_no_env_defaults_to_dev(self, monkeypatch):
        """測試沒有 FLASK_ENV 時預設為開發模式（允許預設 key）"""
        from core.config_loader import ConfigLoader, validate_production_config

        # Clear environment
        monkeypatch.delenv("FLASK_ENV", raising=False)
        monkeypatch.delenv("SECRET_KEY", raising=False)

        loader = ConfigLoader()
        loader._config_cache = {}

        config = loader.get_flask_config()

        # Should not raise when FLASK_ENV is not set (defaults to dev)
        validate_production_config(config)


class TestPromptConfig:
    """Test prompt configuration methods"""

    def test_get_prompt_config_default(self, tmp_path, monkeypatch):
        """測試 prompt 配置預設值"""
        from core.config_loader import ConfigLoader

        test_config_dir = tmp_path / "config"
        monkeypatch.setattr("core.config_loader.CONFIG_DIR", test_config_dir)

        loader = ConfigLoader()
        prompt = loader.get_prompt_config("summary")

        assert prompt == "請摘要以下問題描述："

    def test_save_and_load_prompt_config(self, tmp_path, monkeypatch):
        """測試儲存和載入 prompt 配置"""
        from core.config_loader import ConfigLoader

        test_config_dir = tmp_path / "config"
        test_config_dir.mkdir()
        monkeypatch.setattr("core.config_loader.CONFIG_DIR", test_config_dir)

        loader = ConfigLoader()

        # Save
        loader.save_prompt_config("test_prompt", "測試提示詞內容")

        # Load
        loaded_prompt = loader.get_prompt_config("test_prompt")
        assert loaded_prompt == "測試提示詞內容"
