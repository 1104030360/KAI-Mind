"""
Config Repository
配置資料庫存取

Handles:
- Weight configuration storage and retrieval
- Prompt configuration management
- System settings persistence

Following Linus philosophy:
- Simple: File-based storage (JSON)
- Practical: Wrap core.config_loader functionality
- No breaking changes: Maintain same config format
"""

import os
import json
from typing import Dict, Optional

from core import ValidationError, log_info, log_error


class ConfigRepository:
    """
    Configuration repository

    Responsibilities:
    - Load and save weight configuration
    - Load and save prompt configuration
    - Validate configuration data
    """

    def __init__(self, config_dir: str = "config"):
        """
        Initialize ConfigRepository

        Args:
            config_dir: Configuration directory path
        """
        self.config_dir = config_dir
        os.makedirs(config_dir, exist_ok=True)

        self.weight_config_file = os.path.join(config_dir, "weights.json")
        self.prompt_config_file = os.path.join(config_dir, "prompts.json")

    # ==================== Weight Configuration ====================

    def get_weight_config(self) -> Dict:
        """
        Get weight configuration

        Returns:
            {
                "severityWeight": 0.6,
                "frequencyWeight": 0.4,
                "total": 1.0
            }
        """
        try:
            if not os.path.exists(self.weight_config_file):
                return self._get_default_weight_config()

            with open(self.weight_config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)

            return config

        except Exception as e:
            log_error(f"Failed to load weight config: {str(e)}")
            return self._get_default_weight_config()

    def save_weight_config(self, config: Dict):
        """
        Save weight configuration

        Args:
            config: Weight configuration dict

        Raises:
            ValidationError: If validation fails
        """
        # Validate weight sum
        severity = config.get("severityWeight", 0)
        frequency = config.get("frequencyWeight", 0)
        total = severity + frequency

        if abs(total - 1.0) > 0.0001:
            raise ValidationError(
                "WEIGHT_SUM_INVALID",
                f"權重總和 {total:.4f} ≠ 1.0 (容忍誤差 ±0.0001)",
                details={"severity": severity, "frequency": frequency, "total": total}
            )

        try:
            with open(self.weight_config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)

            log_info("Saved weight configuration")

        except Exception as e:
            log_error(f"Failed to save weight config: {str(e)}")
            raise ValidationError("CONFIG_SAVE_ERROR", "儲存權重配置失敗")

    def _get_default_weight_config(self) -> Dict:
        """Get default weight configuration"""
        return {
            "severityWeight": 0.6,
            "frequencyWeight": 0.4,
            "total": 1.0
        }

    # ==================== Prompt Configuration ====================

    def get_prompt_config(self, prompt_type: str) -> str:
        """
        Get prompt configuration

        Args:
            prompt_type: Prompt type ("summary", "solution", "cluster_name")

        Returns:
            Prompt text
        """
        try:
            if not os.path.exists(self.prompt_config_file):
                return self._get_default_prompt(prompt_type)

            with open(self.prompt_config_file, 'r', encoding='utf-8') as f:
                prompts = json.load(f)

            return prompts.get(prompt_type, self._get_default_prompt(prompt_type))

        except Exception as e:
            log_error(f"Failed to load prompt config: {str(e)}")
            return self._get_default_prompt(prompt_type)

    def save_prompt_config(self, prompt_type: str, content: str):
        """
        Save prompt configuration

        Args:
            prompt_type: Prompt type
            content: Prompt content
        """
        try:
            # Load existing prompts
            if os.path.exists(self.prompt_config_file):
                with open(self.prompt_config_file, 'r', encoding='utf-8') as f:
                    prompts = json.load(f)
            else:
                prompts = {}

            # Update prompt
            prompts[prompt_type] = content

            # Save
            with open(self.prompt_config_file, 'w', encoding='utf-8') as f:
                json.dump(prompts, f, indent=2, ensure_ascii=False)

            log_info(f"Saved prompt configuration for {prompt_type}")

        except Exception as e:
            log_error(f"Failed to save prompt config: {str(e)}")
            raise ValidationError("CONFIG_SAVE_ERROR", "儲存提示詞配置失敗")

    def _get_default_prompt(self, prompt_type: str) -> str:
        """Get default prompt for type"""
        defaults = {
            "summary": "請摘要以下問題描述：",
            "solution": "請提供解決方案：",
            "cluster_name": "請為此分群產生一個簡短的名稱（最多 30 字元）："
        }
        return defaults.get(prompt_type, "")
