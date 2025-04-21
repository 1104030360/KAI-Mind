"""
Config Service
配置管理服務

Handles:
- Weight configuration
- Prompt configuration
- Sentence database CRUD
- Storage path configuration
- System settings

Following Linus philosophy:
- Simple: Wrap existing utils functions
- Validated: Ensure data integrity
- No breaking changes: Keep same behavior
"""

import os
import json
import sqlite3
import hashlib
import pickle
from typing import Dict, List, Optional, Set

import numpy as np

from core import ValidationError, log_info, log_error, get_config_loader
from utils.config_utils import (
    read_sync_path, write_sync_path,
    validate_path_writable, get_sync_target_path
)
from utils.sentence_utils import (
    get_all_sentences, save_sentence,
    delete_sentence, edit_sentence
)
from utils.prompt_utils import (
    get_all_prompts, save_prompt,
    delete_prompt, get_prompt_map, save_prompt_map
)


class ConfigService:
    """
    Configuration management service

    Responsibilities:
    - Manage weight configuration
    - Manage prompt configuration
    - CRUD operations for sentence database
    - CRUD operations for GPT prompts
    - Storage path configuration
    - Folder cleanup operations
    """

    def __init__(self):
        """Initialize ConfigService"""
        self.config_loader = get_config_loader()
        # Base directory for the project (where Analysis.py is located)
        self.base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

    # ==================== Overall Weight Configuration ====================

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
            config = self.config_loader.get_weight_config()
            log_info(f"Retrieved weight config: {config}")
            return config
        except Exception as e:
            log_error(f"Get weight config error: {str(e)}")
            raise ValidationError("CONFIG_NOT_FOUND", "取得權重配置失敗")

    def update_weight_config(
        self,
        severity_weight: float,
        frequency_weight: float
    ) -> Dict:
        """
        Update weight configuration with validation

        Args:
            severity_weight: Severity weight (0.0 - 1.0)
            frequency_weight: Frequency weight (0.0 - 1.0)

        Returns:
            Updated configuration

        Raises:
            ValidationError: If weights don't sum to 1.0
        """
        # Validate weight sum
        total = severity_weight + frequency_weight
        if abs(total - 1.0) > 0.0001:
            raise ValidationError(
                "WEIGHT_SUM_INVALID",
                f"權重總和 {total:.4f} ≠ 1.0 (容忍誤差 ±0.0001)",
                details={
                    "severity": severity_weight,
                    "frequency": frequency_weight,
                    "total": total
                }
            )

        # Save configuration
        config = {
            "severityWeight": severity_weight,
            "frequencyWeight": frequency_weight,
            "total": 1.0
        }

        try:
            self.config_loader.save_weight_config(config)
            log_info(f"Updated weight config: {config}")
            return config
        except Exception as e:
            log_error(f"Update weight config error: {str(e)}")
            raise ValidationError("CONFIG_UPDATE_ERROR", f"更新權重配置失敗: {str(e)}")

    # ==================== Risk Weights Configuration ====================

    def get_risk_weights(self) -> Dict:
        """
        Get risk component weights configuration

        Returns:
            {
                "severity": {
                    "keyword": 5.0,
                    "multi_user": 3.0,
                    "escalation": 2.0
                },
                "frequency": {
                    "component_freq": 5.0,
                    "entity_freq": 3.0,
                    "time_cluster": 2.0
                }
            }
        """
        try:
            # Get flat config from config_loader
            flat_config = self.config_loader.get_risk_weights_config()

            # Convert to grouped format for API response
            grouped_config = {
                "severity": {
                    "keyword": flat_config.get("keyword", 5.0),
                    "multi_user": flat_config.get("multi_user", 3.0),
                    "escalation": flat_config.get("escalation", 2.0)
                },
                "frequency": {
                    "component_freq": flat_config.get("component_freq", 5.0),
                    "entity_freq": flat_config.get("entity_freq", 3.0),
                    "time_cluster": flat_config.get("time_cluster", 2.0)
                }
            }

            log_info(f"Retrieved risk weights config: {grouped_config}")
            return grouped_config
        except Exception as e:
            log_error(f"Get risk weights config error: {str(e)}")
            raise ValidationError("CONFIG_NOT_FOUND", "取得細項權重配置失敗")

    def update_risk_weights(
        self,
        keyword: float,
        multi_user: float,
        escalation: float,
        component_freq: float,
        entity_freq: float,
        time_cluster: float
    ) -> Dict:
        """
        Update risk component weights with validation

        Args:
            keyword: High-risk keyword weight (must be > 0)
            multi_user: Multi-user impact weight (must be > 0)
            escalation: Escalation weight (must be > 0)
            component_freq: Component frequency weight (must be > 0)
            entity_freq: Entity frequency weight (must be > 0)
            time_cluster: Time cluster weight (must be > 0)

        Returns:
            Updated configuration in grouped format

        Raises:
            ValidationError: If any weight <= 0
        """
        # Prepare flat config
        weights = {
            'keyword': keyword,
            'multi_user': multi_user,
            'escalation': escalation,
            'component_freq': component_freq,
            'entity_freq': entity_freq,
            'time_cluster': time_cluster
        }

        try:
            # Validate and save (config_loader will validate all > 0)
            self.config_loader.save_risk_weights_config(weights)

            # Return grouped format
            grouped_config = {
                "severity": {
                    "keyword": keyword,
                    "multi_user": multi_user,
                    "escalation": escalation
                },
                "frequency": {
                    "component_freq": component_freq,
                    "entity_freq": entity_freq,
                    "time_cluster": time_cluster
                }
            }

            log_info(f"Updated risk weights config: {grouped_config}")
            return grouped_config
        except ValueError as e:
            # Re-raise validation errors from config_loader
            raise ValidationError("WEIGHT_INVALID", str(e))
        except Exception as e:
            log_error(f"Update risk weights config error: {str(e)}")
            raise ValidationError("CONFIG_UPDATE_ERROR", f"更新細項權重配置失敗: {str(e)}")

    # ==================== Prompt Configuration ====================

    def get_prompt_config(self) -> Dict:
        """
        Get prompt configuration

        Returns:
            Prompt configuration dict
        """
        try:
            config = self.config_loader.get_prompt_config()
            log_info("Retrieved prompt config")
            return config
        except Exception as e:
            log_error(f"Get prompt config error: {str(e)}")
            raise ValidationError("CONFIG_NOT_FOUND", "取得 Prompt 配置失敗")

    def update_prompt_config(self, prompt_config: Dict) -> Dict:
        """
        Update prompt configuration

        Args:
            prompt_config: Prompt configuration dict

        Returns:
            Updated configuration
        """
        try:
            self.config_loader.save_prompt_config(prompt_config)
            log_info("Updated prompt config")
            return prompt_config
        except Exception as e:
            log_error(f"Update prompt config error: {str(e)}")
            raise ValidationError("CONFIG_UPDATE_ERROR", f"更新 Prompt 配置失敗: {str(e)}")

    # ==================== Storage Path Configuration ====================

    def get_storage_address(self) -> Dict:
        """
        Get storage address configuration

        Returns:
            {
                "path": "/path/to/storage",
                "exists": true,
                "writable": true
            }
        """
        try:
            path = read_sync_path()
            
            # validate_path_writable 回傳 (bool, str)，取第一個元素
            is_writable = False
            if path:
                result = validate_path_writable(path)
                is_writable = result[0] if isinstance(result, tuple) else bool(result)

            return {
                "path": path,
                "exists": os.path.exists(path) if path else False,
                "writable": is_writable
            }
        except Exception as e:
            log_error(f"Get storage address error: {str(e)}")
            return {"path": "", "exists": False, "writable": False}

    def update_storage_address(self, path: str) -> Dict:
        """
        Update storage address with validation

        Args:
            path: File path to set

        Returns:
            {
                "status": "success",
                "path": "/path/to/storage",
                "writable": true
            }

        Raises:
            ValidationError: If path is not writable
        """
        if not path or not path.strip():
            raise ValidationError("INVALID_PARAMETER", "路徑不能為空")

        # Validate path writability - validate_path_writable 回傳 (bool, str)
        validation_result = validate_path_writable(path)
        is_valid = validation_result[0] if isinstance(validation_result, tuple) else bool(validation_result)
        if not is_valid:
            error_msg = validation_result[1] if isinstance(validation_result, tuple) else "路徑無法寫入"
            raise ValidationError(
                "PATH_NOT_WRITABLE",
                f"路徑無法寫入: {path} - {error_msg}",
                details={"path": path}
            )

        try:
            write_sync_path(path)
            log_info(f"Updated storage address: {path}")

            return {
                "status": "success",
                "path": path,
                "writable": True
            }
        except Exception as e:
            log_error(f"Update storage address error: {str(e)}")
            raise ValidationError("CONFIG_UPDATE_ERROR", f"更新儲存路徑失敗: {str(e)}")

    def validate_path(self, path: str) -> Dict:
        """
        Validate if path is writable

        Args:
            path: Path to validate

        Returns:
            {
                "valid": true/false,
                "message": "..."
            }
        """
        if not path or not path.strip():
            return {"valid": False, "message": "路徑不能為空"}

        # validate_path_writable 回傳 (bool, str)
        result = validate_path_writable(path)
        is_valid = result[0] if isinstance(result, tuple) else bool(result)
        msg = result[1] if isinstance(result, tuple) and len(result) > 1 else ""

        return {
            "valid": is_valid,
            "message": "路徑可寫入" if is_valid else (msg or "路徑無法寫入或不存在")
        }

    # ==================== Sentence Database CRUD ====================

    def get_all_sentences(self, category: str) -> List[str]:
        """
        Get all sentences for a category

        Args:
            category: Category name (e.g., "high_risk", "escalate")

        Returns:
            List of sentences
        """
        try:
            sentences = get_all_sentences(category)
            log_info(f"Retrieved {len(sentences)} sentences for category: {category}")
            return sentences
        except Exception as e:
            log_error(f"Get sentences error: {str(e)}")
            return []

    def add_sentence(self, category: str, sentence: str) -> Dict:
        """
        Add sentence to category

        Args:
            category: Category name
            sentence: Sentence to add

        Returns:
            {"status": "success", "message": "..."}
        """
        if not sentence or not sentence.strip():
            raise ValidationError("INVALID_PARAMETER", "句子不能為空")

        try:
            save_sentence(sentence.strip(), category)  # 修正參數順序：(text, tag)
            log_info(f"Added sentence to {category}: {sentence[:50]}...")
            return {"status": "success", "message": "句子已新增"}
        except Exception as e:
            log_error(f"Add sentence error: {str(e)}")
            raise ValidationError("SENTENCE_ADD_ERROR", f"新增句子失敗: {str(e)}")

    def delete_sentence(self, category: str, sentence: str) -> Dict:
        """
        Delete sentence from category

        Args:
            category: Category name
            sentence: Sentence to delete

        Returns:
            {"status": "success", "message": "..."}
        """
        try:
            delete_sentence(sentence, category)  # 修正參數順序：(text, tag)
            log_info(f"Deleted sentence from {category}: {sentence[:50]}...")
            return {"status": "success", "message": "句子已刪除"}
        except Exception as e:
            log_error(f"Delete sentence error: {str(e)}")
            raise ValidationError("SENTENCE_DELETE_ERROR", f"刪除句子失敗: {str(e)}")

    def update_sentence(
        self,
        category: str,
        old_sentence: str,
        new_sentence: str
    ) -> Dict:
        """
        Update sentence in category

        Args:
            category: Category name
            old_sentence: Old sentence
            new_sentence: New sentence

        Returns:
            {"status": "success", "message": "..."}
        """
        if not new_sentence or not new_sentence.strip():
            raise ValidationError("INVALID_PARAMETER", "新句子不能為空")

        try:
            edit_sentence(old_sentence, new_sentence.strip(), category)  # 修正參數順序：(old_text, new_text, tag)
            log_info(f"Updated sentence in {category}")
            return {"status": "success", "message": "句子已更新"}
        except Exception as e:
            log_error(f"Update sentence error: {str(e)}")
            raise ValidationError("SENTENCE_UPDATE_ERROR", f"更新句子失敗: {str(e)}")

    # ==================== GPT Prompts CRUD ====================

    def get_all_prompts(self) -> List[Dict]:
        """
        Get all GPT prompts

        Returns:
            List of prompt dicts
        """
        try:
            prompts = get_all_prompts()
            log_info(f"Retrieved {len(prompts)} prompts")
            return prompts
        except Exception as e:
            log_error(f"Get prompts error: {str(e)}")
            return []

    def add_prompt(self, prompt_name: str, prompt_text: str) -> Dict:
        """
        Add new GPT prompt

        Args:
            prompt_name: Prompt name
            prompt_text: Prompt text

        Returns:
            {"status": "success", "message": "..."}
        """
        if not prompt_name or not prompt_name.strip():
            raise ValidationError("INVALID_PARAMETER", "Prompt 名稱不能為空")

        if not prompt_text or not prompt_text.strip():
            raise ValidationError("INVALID_PARAMETER", "Prompt 內容不能為空")

        try:
            success, message, _ = save_prompt(prompt_name.strip(), prompt_text.strip())
            if not success:
                raise ValidationError("PROMPT_ADD_ERROR", message)
            log_info(f"Added prompt: {prompt_name}")
            return {"status": "success", "message": "Prompt 已新增"}
        except ValidationError:
            raise
        except Exception as e:
            log_error(f"Add prompt error: {str(e)}")
            raise ValidationError("PROMPT_ADD_ERROR", f"新增 Prompt 失敗: {str(e)}")

    def delete_prompt(self, prompt_name: str) -> Dict:
        """
        Delete GPT prompt

        Args:
            prompt_name: Prompt name to delete

        Returns:
            {"status": "success", "message": "..."}
        """
        try:
            success, message, _ = delete_prompt(prompt_name)
            if not success:
                raise ValidationError("PROMPT_DELETE_ERROR", message)
            log_info(f"Deleted prompt: {prompt_name}")
            return {"status": "success", "message": "Prompt 已刪除"}
        except ValidationError:
            raise
        except Exception as e:
            log_error(f"Delete prompt error: {str(e)}")
            raise ValidationError("PROMPT_DELETE_ERROR", f"刪除 Prompt 失敗: {str(e)}")

    # ==================== GPT Prompt Map ====================

    def get_prompt_map(self) -> Dict:
        """
        Get GPT prompt mapping

        Returns:
            Prompt map dict
        """
        try:
            prompt_map = get_prompt_map()
            log_info("Retrieved prompt map")
            return prompt_map
        except Exception as e:
            log_error(f"Get prompt map error: {str(e)}")
            return {}

    def update_prompt_map(self, prompt_map: Dict) -> Dict:
        """
        Update GPT prompt mapping

        Args:
            prompt_map: New prompt map

        Returns:
            {"status": "success", "message": "..."}
        """
        try:
            save_prompt_map(prompt_map)
            log_info("Updated prompt map")
            return {"status": "success", "message": "Prompt 映射已更新"}
        except Exception as e:
            log_error(f"Update prompt map error: {str(e)}")
            raise ValidationError("PROMPT_MAP_UPDATE_ERROR", f"更新 Prompt 映射失敗: {str(e)}")

    # ==================== Folder Management ====================

    def clear_folder(self, folder_name: str) -> Dict:
        """
        Clear folder contents

        Args:
            folder_name: Folder name to clear (must be whitelisted)

        Returns:
            {
                "status": "success",
                "message": "...",
                "deleted_count": 123
            }

        Raises:
            ValidationError: If folder not allowed, doesn't exist, or operation fails

        Phase 12 Emergent Fix: Added whitelist validation to prevent arbitrary deletion
        Phase 13 Fix: Use self.base_dir to construct absolute path
        """
        import shutil
        from pathlib import Path

        if not folder_name or not folder_name.strip():
            raise ValidationError("INVALID_PARAMETER", "資料夾名稱不能為空")

        folder_name_clean = folder_name.strip()

        # Phase 12 Security Fix: Validate folder path against whitelist
        if not self._is_folder_allowed(folder_name_clean):
            log_error(f"Clear folder rejected - not in whitelist: {folder_name_clean}")
            raise ValidationError(
                "FOLDER_NOT_ALLOWED",
                f"不允許清空此資料夾: {folder_name_clean}。只能清空白名單內的資料夾。"
            )

        # Phase 13 Fix: Always use absolute path based on base_dir
        # Handle both relative folder names and absolute paths
        if os.path.isabs(folder_name_clean):
            folder_path = folder_name_clean
        else:
            folder_path = os.path.join(self.base_dir, folder_name_clean)

        try:
            if not os.path.exists(folder_path):
                os.makedirs(folder_path, exist_ok=True)
                log_info(f"Folder not found, created empty folder: {folder_path}")
                return {
                    "status": "success",
                    "message": "資料夾不存在，已建立空資料夾",
                    "deleted_count": 0
                }

            # Count files before deletion
            file_count = len([f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))])

            # Remove and recreate folder
            shutil.rmtree(folder_path)
            os.makedirs(folder_path, exist_ok=True)

            log_info(f"Cleared folder {folder_path}, deleted {file_count} files")

            return {
                "status": "success",
                "message": f"已清空資料夾，刪除 {file_count} 個檔案",
                "deleted_count": file_count
            }
        except Exception as e:
            log_error(f"Clear folder error: {str(e)}")
            raise ValidationError("FOLDER_CLEAR_ERROR", f"清空資料夾失敗: {str(e)}")

    def _is_folder_allowed(self, folder_path: str) -> bool:
        """
        Check if folder path is allowed for deletion.

        Phase 12 Emergent Fix: Security validation for clear_folder

        Rules:
        1. Path must not contain path traversal (..)
        2. Path must be either:
           a. A whitelisted folder name (e.g., 'uploads', 'cache')
           b. An absolute path within the project directory to a whitelisted folder

        Args:
            folder_path: Path to validate

        Returns:
            True if path is allowed, False otherwise
        """
        from pathlib import Path

        # Reject path traversal
        if '..' in folder_path:
            return False

        # Get project base directory
        try:
            from core.config_loader import BASE_DIR
            project_base = Path(BASE_DIR).resolve()
        except ImportError:
            project_base = Path(__file__).parent.parent.resolve()

        # Normalize the folder path
        folder_path_obj = Path(folder_path)

        # Check if it's a relative path (just folder name)
        if not folder_path_obj.is_absolute():
            folder_name = folder_path_obj.name if folder_path_obj.name else str(folder_path_obj)
            return folder_name in self.ALLOWED_DELETE_FOLDERS

        # For absolute paths, check:
        # 1. Must be within project directory
        # 2. The folder name must be whitelisted
        try:
            resolved_path = folder_path_obj.resolve()

            # Must be within project directory
            if not str(resolved_path).startswith(str(project_base)):
                return False

            # Folder name must be in whitelist
            folder_name = resolved_path.name
            return folder_name in self.ALLOWED_DELETE_FOLDERS

        except Exception:
            return False

    # ==================== Selective Delete ====================

    # Allowed folders for selective delete (security whitelist)
    # Phase 13 Fix: Use actual file names with extensions for all KB/DB files
    ALLOWED_DELETE_FOLDERS = [
        'json_data', 'uploads', 'excel_result_Unclustered',
        'excel_result_Clustered', 'cache', 'chat_history',
        'backup', 'category_memory', 'cluster_excels',
        'clustered_details', 'clustered_summaries',
        'clustered_root_files', 'data', 'knowledge_base',
        'results', 'temp_opened_files', 'processed_files',
        # KB files with actual extensions
        'kb_index.faiss', 'kb_log.txt', 'kb_metadata.json', 'kb_texts.pkl',
        # DB files with actual extensions
        'resultDB.db', 'IncidentAnalysisDB.db'
    ]

    def delete_items(self, items: List[Dict]) -> Dict:
        """
        Delete selected files and folders

        Args:
            items: List of items to delete
                   [{"type": "file"|"directory", "path": "relative/path"}]

        Returns:
            {
                "status": "success",
                "deleted_count": int,
                "failed_count": int,
                "backup_deleted_count": int,  # Phase 13: Count of .bak files deleted
                "details": [{"path": str, "status": str}]
            }
        """
        import shutil
        import glob

        deleted = []
        failed = []
        backup_deleted_count = 0
        # Phase 15: Added excel_deleted tracking
        cascade_stats = {"sqlite_deleted": 0, "faiss_deleted": 0, "excel_deleted": 0}

        for item in items:
            rel_path = item.get('path', '')
            item_type = item.get('type', 'file')

            # Security validation: only allow paths within predefined folders
            if not self._is_safe_path(rel_path):
                failed.append({"path": rel_path, "error": "Invalid path - security violation"})
                log_error(f"Blocked unsafe delete path: {rel_path}")
                continue

            # Convert relative path to absolute path
            abs_path = os.path.join(self.base_dir, rel_path)
            log_info(f"Attempting to delete: {abs_path} (type: {item_type})")

            try:
                if item_type == 'directory' and os.path.isdir(abs_path):
                    # Phase 14: Cascade delete for json_data directory
                    if rel_path == 'json_data' or rel_path.startswith('json_data/'):
                        cascade_result = self._cascade_delete_directory(abs_path)
                        cascade_stats["sqlite_deleted"] += cascade_result.get("sqlite_deleted", 0)
                        cascade_stats["faiss_deleted"] += cascade_result.get("faiss_deleted", 0)
                        cascade_stats["excel_deleted"] += cascade_result.get("excel_deleted", 0)

                    shutil.rmtree(abs_path)
                    deleted.append({"path": rel_path, "status": "deleted"})
                    log_info(f"Deleted directory: {abs_path}")

                elif item_type == 'file' and os.path.isfile(abs_path):
                    # Phase 14: Cascade delete for json_data files
                    if rel_path.startswith('json_data/') and rel_path.endswith('.json'):
                        cascade_result = self._cascade_delete_json_data(abs_path)
                        cascade_stats["sqlite_deleted"] += cascade_result.get("sqlite_deleted", 0)
                        cascade_stats["faiss_deleted"] += cascade_result.get("faiss_deleted", 0)
                        cascade_stats["excel_deleted"] += cascade_result.get("excel_deleted", 0)

                    os.unlink(abs_path)
                    deleted.append({"path": rel_path, "status": "deleted"})
                    log_info(f"Deleted file: {abs_path}")

                    # Phase 13: Also delete associated .bak files
                    backup_deleted_count += self._delete_backup_files(abs_path)

                elif os.path.exists(abs_path):
                    # Type mismatch - try to detect and delete anyway
                    if os.path.isdir(abs_path):
                        # Phase 14: Cascade delete for json_data directory
                        if rel_path == 'json_data' or rel_path.startswith('json_data/'):
                            cascade_result = self._cascade_delete_directory(abs_path)
                            cascade_stats["sqlite_deleted"] += cascade_result.get("sqlite_deleted", 0)
                            cascade_stats["faiss_deleted"] += cascade_result.get("faiss_deleted", 0)
                            cascade_stats["excel_deleted"] += cascade_result.get("excel_deleted", 0)

                        shutil.rmtree(abs_path)
                        deleted.append({"path": rel_path, "status": "deleted"})
                        log_info(f"Deleted (auto-detected directory): {abs_path}")
                    else:
                        # Phase 14: Cascade delete for json_data files
                        if rel_path.startswith('json_data/') and rel_path.endswith('.json'):
                            cascade_result = self._cascade_delete_json_data(abs_path)
                            cascade_stats["sqlite_deleted"] += cascade_result.get("sqlite_deleted", 0)
                            cascade_stats["faiss_deleted"] += cascade_result.get("faiss_deleted", 0)
                            cascade_stats["excel_deleted"] += cascade_result.get("excel_deleted", 0)

                        os.unlink(abs_path)
                        deleted.append({"path": rel_path, "status": "deleted"})
                        log_info(f"Deleted (auto-detected file): {abs_path}")
                        # Phase 13: Also delete associated .bak files
                        backup_deleted_count += self._delete_backup_files(abs_path)
                else:
                    failed.append({"path": rel_path, "error": "Not found"})
                    log_info(f"Path not found: {abs_path}")
            except PermissionError:
                failed.append({"path": rel_path, "error": "Permission denied"})
                log_error(f"Permission denied deleting: {abs_path}")
            except Exception as e:
                failed.append({"path": rel_path, "error": str(e)})
                log_error(f"Delete error for {abs_path}: {str(e)}")

        result = {
            "status": "success",
            "deleted_count": len(deleted),
            "failed_count": len(failed),
            "details": deleted + failed
        }

        # Phase 13: Include backup count if any were deleted
        if backup_deleted_count > 0:
            result["backup_deleted_count"] = backup_deleted_count
            log_info(f"Also deleted {backup_deleted_count} associated .bak files")

        # Phase 14/15: Include cascade delete stats (including Excel)
        if cascade_stats["sqlite_deleted"] > 0 or cascade_stats["faiss_deleted"] > 0 or cascade_stats["excel_deleted"] > 0:
            result["cascade_delete"] = cascade_stats
            log_info(f"Cascade delete: SQLite={cascade_stats['sqlite_deleted']}, FAISS={cascade_stats['faiss_deleted']}, Excel={cascade_stats['excel_deleted']}")

        return result

    def _delete_backup_files(self, file_path: str) -> int:
        """
        Delete all .bak backup files associated with a file.

        Phase 13 Fix: When deleting kb_metadata.json, also delete
        kb_metadata.json.*.bak files.

        Args:
            file_path: Absolute path to the main file

        Returns:
            Number of backup files deleted
        """
        import glob

        deleted_count = 0
        # Pattern: file_path.*.bak (e.g., kb_metadata.json.20251127_012801.bak)
        backup_pattern = f"{file_path}.*.bak"

        for backup_file in glob.glob(backup_pattern):
            try:
                os.unlink(backup_file)
                deleted_count += 1
                log_info(f"Deleted backup file: {backup_file}")
            except Exception as e:
                log_error(f"Failed to delete backup {backup_file}: {e}")

        return deleted_count

    # ==================== Cascade Delete (json_data → SQLite → FAISS) ====================

    # Database paths
    SQLITE_DB = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resultDB.db')
    KB_INDEX = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'kb_index.faiss')
    KB_METADATA = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'kb_metadata.json')
    KB_TEXTS = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'kb_texts.pkl')

    def _id_to_int64(self, uid: str) -> int:
        """Convert string ID to int64 for FAISS (same as build_kb.py)"""
        return int(hashlib.sha256(uid.encode('utf-8')).hexdigest(), 16) % (1 << 63)

    def _extract_ids_from_json(self, json_path: str) -> List[str]:
        """
        Extract record IDs from a json_data file before deletion.

        Args:
            json_path: Absolute path to the JSON file

        Returns:
            List of record IDs found in the file
        """
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Handle both formats: {"data": [...]} and [...]
            items = data.get("data", data) if isinstance(data, dict) else data
            if not isinstance(items, list):
                items = [items]

            ids = []
            for item in items:
                record_id = item.get("id")
                if record_id:
                    ids.append(str(record_id))

            log_info(f"Extracted {len(ids)} IDs from {json_path}")
            return ids

        except Exception as e:
            log_error(f"Failed to extract IDs from {json_path}: {e}")
            return []

    def _delete_from_sqlite(self, ids: List[str]) -> int:
        """
        Delete records from SQLite database by ID.

        Args:
            ids: List of record IDs to delete

        Returns:
            Number of records deleted
        """
        if not ids or not os.path.exists(self.SQLITE_DB):
            return 0

        try:
            conn = sqlite3.connect(self.SQLITE_DB)
            cursor = conn.cursor()

            # Delete records matching the IDs
            placeholders = ','.join('?' * len(ids))
            cursor.execute(f"DELETE FROM metadata WHERE id IN ({placeholders})", ids)

            deleted_count = cursor.rowcount
            conn.commit()
            conn.close()

            log_info(f"Deleted {deleted_count} records from SQLite")
            return deleted_count

        except Exception as e:
            log_error(f"Failed to delete from SQLite: {e}")
            return 0

    def _delete_from_faiss(self, ids: List[str]) -> int:
        """
        Remove IDs from FAISS index and update metadata/texts.

        Args:
            ids: List of record IDs to remove

        Returns:
            Number of entries removed
        """
        if not ids:
            return 0

        try:
            import faiss

            # Check if FAISS files exist
            if not os.path.exists(self.KB_INDEX):
                log_info("FAISS index not found, skipping FAISS deletion")
                return 0

            # Convert string IDs to int64
            int64_ids = np.array([self._id_to_int64(uid) for uid in ids], dtype=np.int64)

            # Load and update FAISS index
            index = faiss.read_index(self.KB_INDEX)

            # Check if index supports removal (IndexIDMap does)
            if hasattr(index, 'remove_ids'):
                # Create selector for IDs to remove
                removed = index.remove_ids(int64_ids)
                log_info(f"Removed {removed} vectors from FAISS index")

                # Save updated index
                faiss.write_index(index, self.KB_INDEX)
            else:
                log_info("FAISS index type does not support remove_ids")
                return 0

            # Update metadata JSON
            removed_metadata = 0
            if os.path.exists(self.KB_METADATA):
                with open(self.KB_METADATA, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)

                original_count = len(metadata)
                # Filter out records with matching IDs
                ids_set = set(ids)
                metadata = [m for m in metadata if m.get("id") not in ids_set]
                removed_metadata = original_count - len(metadata)

                with open(self.KB_METADATA, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, ensure_ascii=False, indent=2)

                log_info(f"Removed {removed_metadata} entries from kb_metadata.json")

            # Update texts pickle
            removed_texts = 0
            if os.path.exists(self.KB_TEXTS):
                with open(self.KB_TEXTS, 'rb') as f:
                    texts = pickle.load(f)

                # texts is a list aligned with metadata, remove same indices
                # Since we can't easily map IDs to indices, we rebuild from metadata
                if os.path.exists(self.KB_METADATA):
                    with open(self.KB_METADATA, 'r', encoding='utf-8') as f:
                        updated_metadata = json.load(f)
                    # Extract texts from metadata
                    updated_texts = [m.get("text", "") for m in updated_metadata]
                    removed_texts = len(texts) - len(updated_texts)

                    with open(self.KB_TEXTS, 'wb') as f:
                        pickle.dump(updated_texts, f)

                    log_info(f"Updated kb_texts.pkl, removed {removed_texts} entries")

            return removed_metadata

        except ImportError:
            log_error("FAISS not installed, skipping FAISS deletion")
            return 0
        except Exception as e:
            log_error(f"Failed to delete from FAISS: {e}")
            return 0

    def _cascade_delete_json_data(self, json_path: str) -> Dict:
        """
        Perform cascade deletion when a json_data file is deleted.
        Removes corresponding records from SQLite, FAISS, and OneDrive Excel.

        Phase 15: Added Excel cascade delete for OneDrive sync.

        Args:
            json_path: Absolute path to the JSON file

        Returns:
            {
                "ids_found": int,
                "sqlite_deleted": int,
                "faiss_deleted": int,
                "excel_deleted": int
            }
        """
        result = {
            "ids_found": 0,
            "sqlite_deleted": 0,
            "faiss_deleted": 0,
            "excel_deleted": 0
        }

        # Extract IDs before the file is deleted
        ids = self._extract_ids_from_json(json_path)
        result["ids_found"] = len(ids)

        if not ids:
            return result

        # Delete from SQLite
        result["sqlite_deleted"] = self._delete_from_sqlite(ids)

        # Delete from FAISS
        result["faiss_deleted"] = self._delete_from_faiss(ids)

        # Phase 15: Delete from OneDrive Excel
        result["excel_deleted"] = self._delete_from_onedrive_excel(ids)

        log_info(f"Cascade delete completed: {result}")
        return result

    def _delete_from_onedrive_excel(self, ids: List[str]) -> int:
        """
        Phase 15: Delete records from OneDrive Excel file.

        Args:
            ids: List of record IDs to delete

        Returns:
            Number of records deleted from Excel
        """
        if not ids:
            return 0

        try:
            from build_kb import remove_record_from_onedrive_excel

            result = remove_record_from_onedrive_excel(ids)
            if result.get("success"):
                removed = result.get("removed", 0)
                if removed > 0:
                    log_info(f"Deleted {removed} records from OneDrive Excel")
                return removed
            else:
                log_info(f"Excel delete skipped: {result.get('message', 'Unknown')}")
                return 0
        except ImportError:
            log_error("Could not import remove_record_from_onedrive_excel from build_kb")
            return 0
        except Exception as e:
            log_error(f"Failed to delete from OneDrive Excel: {e}")
            return 0

    def _cascade_delete_directory(self, dir_path: str) -> Dict:
        """
        Perform cascade deletion for all JSON files in a directory.
        Used when deleting the entire json_data folder.

        Phase 15: Added excel_deleted tracking.

        Args:
            dir_path: Absolute path to the directory

        Returns:
            {
                "files_processed": int,
                "sqlite_deleted": int,
                "faiss_deleted": int,
                "excel_deleted": int
            }
        """
        import glob

        result = {
            "files_processed": 0,
            "sqlite_deleted": 0,
            "faiss_deleted": 0,
            "excel_deleted": 0
        }

        # Find all JSON files in the directory
        json_pattern = os.path.join(dir_path, "**", "*.json")
        json_files = glob.glob(json_pattern, recursive=True)

        for json_file in json_files:
            cascade_result = self._cascade_delete_json_data(json_file)
            result["files_processed"] += 1
            result["sqlite_deleted"] += cascade_result.get("sqlite_deleted", 0)
            result["faiss_deleted"] += cascade_result.get("faiss_deleted", 0)
            result["excel_deleted"] += cascade_result.get("excel_deleted", 0)

        log_info(f"Directory cascade delete: processed {result['files_processed']} files")
        return result

    def _is_safe_path(self, path: str) -> bool:
        """
        Validate if path is safe for deletion (prevents path traversal attacks)

        Args:
            path: Relative path to validate

        Returns:
            True if path is within allowed folders
        """
        if not path:
            return False

        # Block path traversal attempts
        if '..' in path:
            return False

        # Block absolute paths
        if path.startswith('/') or (len(path) > 1 and path[1] == ':'):
            return False

        # Extract first directory component
        first_part = path.split('/')[0].split('\\')[0]

        # Check against whitelist
        return first_part in self.ALLOWED_DELETE_FOLDERS

    # ==================== Folder Tree Structure ====================

    # Predefined folder keys mapping (used by delete confirmation)
    # Phase 13 Fix: Use actual file names with extensions for all KB/DB files
    FOLDER_KEYS = {
        'cache': 'cache',
        'excel_result_Unclustered': 'excel_result_Unclustered',
        'excel_result_Clustered': 'excel_result_Clustered',
        'json_data': 'json_data',
        'uploads': 'uploads',
        'backup': 'backup',
        'chat_history': 'chat_history',
        'category_memory': 'category_memory',
        'cluster_excels': 'cluster_excels',
        'clustered_details': 'clustered_details',
        'clustered_summaries': 'clustered_summaries',
        'clustered_root_files': 'clustered_root_files',
        'processed_files': 'processed_files',
        # KB files with actual extensions
        'kb_index.faiss': 'kb_index.faiss',
        'kb_log.txt': 'kb_log.txt',
        'kb_metadata.json': 'kb_metadata.json',
        'kb_texts.pkl': 'kb_texts.pkl',
        # DB files with actual extensions
        'resultDB.db': 'resultDB.db',
        'IncidentAnalysisDB.db': 'IncidentAnalysisDB.db'
    }

    def get_folder_structure(self, folder_path: str, depth: int = 1) -> Dict:
        """
        Get folder or file structure as tree node for display

        Args:
            folder_path: Absolute or relative path to folder or file
            depth: How many levels deep to expand (default 1, only for directories)

        Returns:
            For directories:
            {
                "name": "folder_name",
                "type": "directory",
                "children": [
                    {"name": "file.txt", "type": "file", "size": 1024},
                    {"name": "subfolder", "type": "directory", "expandable": True, "children": []}
                ]
            }
            For files (Phase 13 Fix: Support .db files):
            {
                "name": "resultDB.db",
                "type": "file",
                "size": 12345
            }

        Raises:
            ValidationError: If path doesn't exist
        """
        # Convert relative path to absolute path if needed
        if not os.path.isabs(folder_path):
            abs_path = os.path.join(self.base_dir, folder_path)
        else:
            abs_path = folder_path

        if not os.path.exists(abs_path):
            raise ValidationError("PATH_NOT_FOUND", f"路徑不存在: {folder_path}", status_code=404)

        # Phase 13 Fix: Handle both files and directories
        if os.path.isfile(abs_path):
            # Return file node directly
            return {
                "name": os.path.basename(abs_path),
                "type": "file",
                "size": os.path.getsize(abs_path),
                "path": folder_path  # Keep original path for delete operation
            }

        return self._build_tree_node(abs_path, depth)

    def _build_tree_node(self, path: str, remaining_depth: int) -> Dict:
        """
        Recursively build tree node structure

        Args:
            path: Current path
            remaining_depth: Remaining depth to expand

        Returns:
            Tree node dict
        """
        name = os.path.basename(path) or path

        if os.path.isfile(path):
            return {
                "name": name,
                "type": "file",
                "size": os.path.getsize(path)
            }

        # It's a directory
        node = {
            "name": name,
            "type": "directory",
            "children": []
        }

        try:
            entries = sorted(os.listdir(path))
        except PermissionError:
            node["error"] = "Permission denied"
            return node

        if remaining_depth <= 0:
            # Don't expand further, but mark if expandable
            has_contents = len(entries) > 0
            node["expandable"] = has_contents
            return node

        # Build children
        for entry in entries:
            entry_path = os.path.join(path, entry)
            child_node = self._build_tree_node(entry_path, remaining_depth - 1)
            node["children"].append(child_node)

        # Mark as expandable if has subdirectories
        has_subdirs = any(
            os.path.isdir(os.path.join(path, e)) for e in entries
        )
        if has_subdirs and remaining_depth <= 1:
            node["expandable"] = True

        return node

    def get_folder_structure_by_key(self, folder_key: str, depth: int = 1) -> Dict:
        """
        Get folder structure using predefined folder key

        Args:
            folder_key: Predefined folder key (e.g., 'json_data', 'uploads')
            depth: How many levels deep to expand

        Returns:
            Folder structure dict

        Raises:
            ValidationError: If folder key is invalid or folder doesn't exist
        """
        if folder_key not in self.FOLDER_KEYS:
            raise ValidationError(
                "INVALID_FOLDER_KEY",
                f"無效的資料夾鍵值: {folder_key}"
            )

        folder_path = self.FOLDER_KEYS[folder_key]
        return self.get_folder_structure(folder_path, depth)
