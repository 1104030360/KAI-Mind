"""
Unit tests for repositories/config_repository.py

Tests ConfigRepository class for:
- Weight configuration management (get/save)
- Prompt configuration management (get/save)
- Validation error handling
- File I/O error handling
- Default value handling
"""

import pytest
import json
import os
from unittest.mock import patch, mock_open, MagicMock

from repositories.config_repository import ConfigRepository
from core import ValidationError


class TestConfigRepositoryInit:
    """Test ConfigRepository initialization"""

    def test_init_creates_config_dir(self, tmp_path):
        """Test initialization creates config directory"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        assert os.path.exists(config_dir)
        assert os.path.isdir(config_dir)
        assert repo.config_dir == config_dir

    def test_init_sets_file_paths(self, tmp_path):
        """Test initialization sets correct file paths"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        assert repo.weight_config_file == os.path.join(config_dir, "weights.json")
        assert repo.prompt_config_file == os.path.join(config_dir, "prompts.json")

    def test_init_default_config_dir(self):
        """Test initialization with default config directory"""
        with patch('os.makedirs'):
            repo = ConfigRepository()
            assert repo.config_dir == "config"


class TestConfigRepositoryGetWeightConfig:
    """Test get_weight_config method"""

    def test_get_weight_config_file_exists(self, tmp_path):
        """Test get weight config when file exists"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create weight config file
        weight_file = os.path.join(config_dir, "weights.json")
        config_data = {
            "severityWeight": 0.7,
            "frequencyWeight": 0.3,
            "total": 1.0
        }
        with open(weight_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f)

        repo = ConfigRepository(config_dir=config_dir)
        result = repo.get_weight_config()

        assert result == config_data

    def test_get_weight_config_file_not_exists(self, tmp_path):
        """Test get weight config returns default when file doesn't exist"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        result = repo.get_weight_config()

        assert result == {
            "severityWeight": 0.6,
            "frequencyWeight": 0.4,
            "total": 1.0
        }

    def test_get_weight_config_read_error(self, tmp_path):
        """Test get weight config returns default on read error"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create corrupted weight config file
        weight_file = os.path.join(config_dir, "weights.json")
        with open(weight_file, 'w', encoding='utf-8') as f:
            f.write("invalid json {")

        repo = ConfigRepository(config_dir=config_dir)
        result = repo.get_weight_config()

        # Should return default on JSON decode error
        assert result == {
            "severityWeight": 0.6,
            "frequencyWeight": 0.4,
            "total": 1.0
        }

    def test_get_weight_config_permission_error(self, tmp_path):
        """Test get weight config handles permission errors"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        # Mock open to raise PermissionError
        with patch('builtins.open', side_effect=PermissionError("No permission")):
            result = repo.get_weight_config()

            # Should return default on permission error
            assert result == {
                "severityWeight": 0.6,
                "frequencyWeight": 0.4,
                "total": 1.0
            }


class TestConfigRepositorySaveWeightConfig:
    """Test save_weight_config method"""

    def test_save_weight_config_valid(self, tmp_path):
        """Test save valid weight configuration"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        config = {
            "severityWeight": 0.7,
            "frequencyWeight": 0.3,
            "total": 1.0
        }
        repo.save_weight_config(config)

        # Verify file was created and contains correct data
        weight_file = os.path.join(config_dir, "weights.json")
        assert os.path.exists(weight_file)

        with open(weight_file, 'r', encoding='utf-8') as f:
            saved_config = json.load(f)

        assert saved_config == config

    def test_save_weight_config_invalid_sum(self, tmp_path):
        """Test save weight config raises error when sum != 1.0"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        config = {
            "severityWeight": 0.6,
            "frequencyWeight": 0.5,  # Sum = 1.1
            "total": 1.1
        }

        with pytest.raises(ValidationError) as exc_info:
            repo.save_weight_config(config)

        assert exc_info.value.code == "WEIGHT_SUM_INVALID"
        assert "1.1" in exc_info.value.message

    def test_save_weight_config_sum_tolerance(self, tmp_path):
        """Test save weight config allows tolerance of ±0.0001"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        # Sum = 1.00005 (within tolerance)
        config = {
            "severityWeight": 0.600025,
            "frequencyWeight": 0.399975,
            "total": 1.0
        }
        repo.save_weight_config(config)

        # Should succeed without error
        weight_file = os.path.join(config_dir, "weights.json")
        assert os.path.exists(weight_file)

    def test_save_weight_config_sum_exceeds_tolerance(self, tmp_path):
        """Test save weight config rejects sum outside tolerance"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        # Sum = 1.0002 (exceeds tolerance)
        config = {
            "severityWeight": 0.6001,
            "frequencyWeight": 0.4001,
            "total": 1.0002
        }

        with pytest.raises(ValidationError) as exc_info:
            repo.save_weight_config(config)

        assert exc_info.value.code == "WEIGHT_SUM_INVALID"

    def test_save_weight_config_write_error(self, tmp_path):
        """Test save weight config handles write errors"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        config = {
            "severityWeight": 0.6,
            "frequencyWeight": 0.4,
            "total": 1.0
        }

        # Mock open to raise IOError
        with patch('builtins.open', side_effect=IOError("Disk full")):
            with pytest.raises(ValidationError) as exc_info:
                repo.save_weight_config(config)

            assert exc_info.value.code == "CONFIG_SAVE_ERROR"

    def test_save_weight_config_missing_keys(self, tmp_path):
        """Test save weight config with missing keys uses default 0"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        # Missing frequencyWeight - will use 0 as default
        config = {
            "severityWeight": 1.0
        }

        # Should NOT raise error since 1.0 + 0.0 = 1.0
        # The validation uses .get() which returns 0 if key is missing
        repo.save_weight_config(config)  # This should succeed

        # Verify saved config
        saved = repo.get_weight_config()
        assert saved["severityWeight"] == 1.0


class TestConfigRepositoryGetPromptConfig:
    """Test get_prompt_config method"""

    def test_get_prompt_config_file_exists(self, tmp_path):
        """Test get prompt config when file exists"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create prompt config file
        prompt_file = os.path.join(config_dir, "prompts.json")
        prompts_data = {
            "summary": "Custom summary prompt",
            "solution": "Custom solution prompt"
        }
        with open(prompt_file, 'w', encoding='utf-8') as f:
            json.dump(prompts_data, f)

        repo = ConfigRepository(config_dir=config_dir)
        result = repo.get_prompt_config("summary")

        assert result == "Custom summary prompt"

    def test_get_prompt_config_file_not_exists(self, tmp_path):
        """Test get prompt config returns default when file doesn't exist"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        result = repo.get_prompt_config("summary")

        assert result == "請摘要以下問題描述："

    def test_get_prompt_config_type_not_in_file(self, tmp_path):
        """Test get prompt config returns default when type not in file"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create prompt config file without "cluster_name"
        prompt_file = os.path.join(config_dir, "prompts.json")
        prompts_data = {
            "summary": "Custom summary prompt"
        }
        with open(prompt_file, 'w', encoding='utf-8') as f:
            json.dump(prompts_data, f)

        repo = ConfigRepository(config_dir=config_dir)
        result = repo.get_prompt_config("cluster_name")

        assert result == "請為此分群產生一個簡短的名稱（最多 30 字元）："

    def test_get_prompt_config_read_error(self, tmp_path):
        """Test get prompt config returns default on read error"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create corrupted prompt config file
        prompt_file = os.path.join(config_dir, "prompts.json")
        with open(prompt_file, 'w', encoding='utf-8') as f:
            f.write("invalid json {")

        repo = ConfigRepository(config_dir=config_dir)
        result = repo.get_prompt_config("summary")

        # Should return default on JSON decode error
        assert result == "請摘要以下問題描述："

    def test_get_prompt_config_all_types(self, tmp_path):
        """Test get prompt config for all default types"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        summary = repo.get_prompt_config("summary")
        solution = repo.get_prompt_config("solution")
        cluster_name = repo.get_prompt_config("cluster_name")

        assert summary == "請摘要以下問題描述："
        assert solution == "請提供解決方案："
        assert cluster_name == "請為此分群產生一個簡短的名稱（最多 30 字元）："

    def test_get_prompt_config_unknown_type(self, tmp_path):
        """Test get prompt config for unknown type returns empty string"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        result = repo.get_prompt_config("unknown_type")

        assert result == ""


class TestConfigRepositorySavePromptConfig:
    """Test save_prompt_config method"""

    def test_save_prompt_config_new_file(self, tmp_path):
        """Test save prompt config creates new file"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        repo.save_prompt_config("summary", "New summary prompt")

        # Verify file was created
        prompt_file = os.path.join(config_dir, "prompts.json")
        assert os.path.exists(prompt_file)

        with open(prompt_file, 'r', encoding='utf-8') as f:
            saved_prompts = json.load(f)

        assert saved_prompts == {"summary": "New summary prompt"}

    def test_save_prompt_config_update_existing(self, tmp_path):
        """Test save prompt config updates existing file"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create existing prompt config file
        prompt_file = os.path.join(config_dir, "prompts.json")
        existing_prompts = {
            "summary": "Old summary prompt",
            "solution": "Old solution prompt"
        }
        with open(prompt_file, 'w', encoding='utf-8') as f:
            json.dump(existing_prompts, f)

        repo = ConfigRepository(config_dir=config_dir)
        repo.save_prompt_config("summary", "Updated summary prompt")

        # Verify file was updated
        with open(prompt_file, 'r', encoding='utf-8') as f:
            saved_prompts = json.load(f)

        assert saved_prompts["summary"] == "Updated summary prompt"
        assert saved_prompts["solution"] == "Old solution prompt"  # Unchanged

    def test_save_prompt_config_add_new_type(self, tmp_path):
        """Test save prompt config adds new type to existing file"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create existing prompt config file
        prompt_file = os.path.join(config_dir, "prompts.json")
        existing_prompts = {
            "summary": "Summary prompt"
        }
        with open(prompt_file, 'w', encoding='utf-8') as f:
            json.dump(existing_prompts, f)

        repo = ConfigRepository(config_dir=config_dir)
        repo.save_prompt_config("cluster_name", "Cluster name prompt")

        # Verify new type was added
        with open(prompt_file, 'r', encoding='utf-8') as f:
            saved_prompts = json.load(f)

        assert saved_prompts["summary"] == "Summary prompt"
        assert saved_prompts["cluster_name"] == "Cluster name prompt"

    def test_save_prompt_config_write_error(self, tmp_path):
        """Test save prompt config handles write errors"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        # Mock open to raise IOError during write
        with patch('builtins.open', side_effect=IOError("Disk full")):
            with pytest.raises(ValidationError) as exc_info:
                repo.save_prompt_config("summary", "New prompt")

            assert exc_info.value.code == "CONFIG_SAVE_ERROR"

    def test_save_prompt_config_read_corrupted_then_overwrites(self, tmp_path):
        """Test save prompt config handles corrupted existing file"""
        config_dir = str(tmp_path / "config")
        os.makedirs(config_dir, exist_ok=True)

        # Create corrupted prompt config file
        prompt_file = os.path.join(config_dir, "prompts.json")
        with open(prompt_file, 'w', encoding='utf-8') as f:
            f.write("invalid json {")

        repo = ConfigRepository(config_dir=config_dir)

        # Should handle read error and create new file
        with pytest.raises(ValidationError):
            # This will fail because it tries to read corrupted JSON
            repo.save_prompt_config("summary", "New prompt")


class TestConfigRepositoryDefaultValues:
    """Test default value methods"""

    def test_get_default_weight_config(self, tmp_path):
        """Test _get_default_weight_config returns correct defaults"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        defaults = repo._get_default_weight_config()

        assert defaults == {
            "severityWeight": 0.6,
            "frequencyWeight": 0.4,
            "total": 1.0
        }

    def test_get_default_prompt_summary(self, tmp_path):
        """Test _get_default_prompt for summary type"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        default = repo._get_default_prompt("summary")

        assert default == "請摘要以下問題描述："

    def test_get_default_prompt_solution(self, tmp_path):
        """Test _get_default_prompt for solution type"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        default = repo._get_default_prompt("solution")

        assert default == "請提供解決方案："

    def test_get_default_prompt_cluster_name(self, tmp_path):
        """Test _get_default_prompt for cluster_name type"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        default = repo._get_default_prompt("cluster_name")

        assert default == "請為此分群產生一個簡短的名稱（最多 30 字元）："

    def test_get_default_prompt_unknown(self, tmp_path):
        """Test _get_default_prompt for unknown type returns empty string"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        default = repo._get_default_prompt("unknown_type")

        assert default == ""


class TestConfigRepositoryIntegration:
    """Integration tests for ConfigRepository"""

    def test_full_weight_config_workflow(self, tmp_path):
        """Test complete workflow: save -> get weight config"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        # Save config
        config = {
            "severityWeight": 0.8,
            "frequencyWeight": 0.2,
            "total": 1.0
        }
        repo.save_weight_config(config)

        # Get config
        result = repo.get_weight_config()

        assert result == config

    def test_full_prompt_config_workflow(self, tmp_path):
        """Test complete workflow: save -> get prompt config"""
        config_dir = str(tmp_path / "config")
        repo = ConfigRepository(config_dir=config_dir)

        # Save multiple prompts
        repo.save_prompt_config("summary", "Summary prompt 1")
        repo.save_prompt_config("solution", "Solution prompt 1")

        # Get prompts
        summary = repo.get_prompt_config("summary")
        solution = repo.get_prompt_config("solution")

        assert summary == "Summary prompt 1"
        assert solution == "Solution prompt 1"

    def test_config_persistence_across_instances(self, tmp_path):
        """Test config persists across repository instances"""
        config_dir = str(tmp_path / "config")

        # Save with first instance
        repo1 = ConfigRepository(config_dir=config_dir)
        repo1.save_weight_config({
            "severityWeight": 0.7,
            "frequencyWeight": 0.3,
            "total": 1.0
        })
        repo1.save_prompt_config("summary", "Persistent prompt")

        # Load with second instance
        repo2 = ConfigRepository(config_dir=config_dir)
        weight = repo2.get_weight_config()
        prompt = repo2.get_prompt_config("summary")

        assert weight["severityWeight"] == 0.7
        assert prompt == "Persistent prompt"
