"""
Configuration Loader
配置載入器

Following Linus philosophy:
- Simple: Load from .env and JSON files
- Practical: Validate configs on load
- No breaking changes: Keep existing config structure
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv


# ==================== Configuration Paths ====================

BASE_DIR = Path(__file__).parent.parent
CONFIG_DIR = BASE_DIR / "config"
STORAGE_DIR = BASE_DIR / "StorageAddress"


# ==================== Configuration Loader ====================

class ConfigLoader:
    """
    Centralized configuration loader

    Loads from:
    1. .env file (environment variables)
    2. JSON config files (weights, prompts, categories)
    3. StorageAddress/SyncAddress.json (SharePoint path)
    """

    def __init__(self):
        self._config_cache = {}
        self._load_env()

    def _load_env(self):
        """Load environment variables from .env"""
        env_path = BASE_DIR / ".env"
        if env_path.exists():
            load_dotenv(env_path)

    def get_flask_config(self):
        """
        Get Flask application configuration

        Returns dict with:
        - SECRET_KEY
        - MAX_CONTENT_LENGTH
        - POWERAUTOMATE_URL
        - etc.
        """
        if "flask_config" in self._config_cache:
            return self._config_cache["flask_config"]

        cache_dir = os.getenv("CACHE_DIR") or str(BASE_DIR / "cache")
        max_cache_size = int(os.getenv("MAX_CACHE_SIZE", "3000"))
        semantic_cache_threshold = float(
            os.getenv("SEMANTIC_CACHE_THRESHOLD", "0.92")
        )
        cache_file_resolution = os.getenv(
            "CACHE_FILE_RESOLUTION",
            str(Path(cache_dir) / "semantic_cache_resolution.json")
        )
        cache_file_summary = os.getenv(
            "CACHE_FILE_SUMMARY",
            str(Path(cache_dir) / "semantic_cache_summary.json")
        )
        upload_progress_file = os.getenv(
            "UPLOAD_PROGRESS_FILE",
            str(BASE_DIR / "upload_progress.json")
        )

        config = {
            # Flask settings
            "SECRET_KEY": os.getenv(
                "SECRET_KEY",
                "dev-secret-key-change-in-production"
            ),
            "MAX_CONTENT_LENGTH": 10 * 1024 * 1024,  # 10MB
            "SESSION_TYPE": "filesystem",

            # Power Automate endpoints
            "POWERAUTOMATE_URL": os.getenv(
                "POWERAUTOMATE_URL", ""
            ),
            "POWERAUTOMATE_CLASSIFY_URL": os.getenv(
                "POWERAUTOMATE_CLASSIFY_URL", ""
            ),
            "POWERAUTOMATE_SUMMARY_URL": os.getenv(
                "POWERAUTOMATE_SUMMARY_URL", ""
            ),
            "POWERAUTOMATEANALYSIS_URL": os.getenv(
                "POWERAUTOMATEANALYSIS_URL", ""
            ),

            # Cloud Ollama (primary AI endpoint)
            "OLLAMA_CLOUD_BASE_URL": os.getenv(
                "OLLAMA_CLOUD_BASE_URL", ""
            ).rstrip("/"),
            "OLLAMA_API_KEY": os.getenv(
                "OLLAMA_API_KEY", ""
            ),
            "OLLAMA_DEFAULT_MODEL": os.getenv(
                "OLLAMA_DEFAULT_MODEL",
                "deepseek-coder-v2:latest"
            ),
            "OLLAMA_TIMEOUT_SECONDS": int(
                os.getenv("OLLAMA_TIMEOUT_SECONDS", "60")
            ),
            # Local Ollama (on-prem fallback)
            "OLLAMA_LOCAL_BASE_URL": os.getenv(
                "OLLAMA_LOCAL_BASE_URL",
                "http://127.0.0.1:11434"
            ).rstrip("/"),
            "OLLAMA_LOCAL_MODEL": os.getenv(
                "OLLAMA_LOCAL_MODEL",
                "llama3.2:latest"
            ),
            "OLLAMA_LOCAL_TIMEOUT_SECONDS": int(
                os.getenv("OLLAMA_LOCAL_TIMEOUT_SECONDS", "60")
            ),

            # Database
            "DATABASE_PATH": str(BASE_DIR / "resultDB.db"),

            # FAISS
            "FAISS_INDEX_PATH": str(BASE_DIR / "kb_index.faiss"),
            "FAISS_METADATA_PATH": str(BASE_DIR / "kb_metadata.json"),
            "FAISS_TEXTS_PATH": str(BASE_DIR / "kb_texts.pkl"),

            # Cache
            "CACHE_DIR": cache_dir,
            "MAX_CACHE_SIZE": max_cache_size,
            "CACHE_FILE_RESOLUTION": cache_file_resolution,
            "CACHE_FILE_SUMMARY": cache_file_summary,
            "SEMANTIC_CACHE_THRESHOLD": semantic_cache_threshold,

            # Upload
            "UPLOAD_FOLDER": str(BASE_DIR / "uploads"),
            "ALLOWED_EXTENSIONS": {"xlsx"},
            "UPLOAD_PROGRESS_FILE": upload_progress_file,

            # Output
            "OUTPUT_CLUSTERED": str(BASE_DIR / "excel_result_Clustered"),
            "OUTPUT_UNCLUSTERED": str(BASE_DIR / "excel_result_Unclustered"),

            # Chat history
            "CHAT_HISTORY_DIR": str(BASE_DIR / "chat_history"),
            "MAX_CHAT_HISTORY_ROUNDS": 10,

            # KMeans clustering thresholds
            "KMEANS_MIN_COUNT": 4,          # 最少資料筆數
            "KMEANS_MIN_RANGE": 5.0,        # 分數最大最小值差
            "KMEANS_MIN_STDDEV": 3.0,       # 標準差下限

            # LLM character limits
            "CHAR_LIMIT_OLLAMA_RESOLUTION": 16000,
            "CHAR_LIMIT_OLLAMA_SUMMARY": 16000,
            # AI Builder limits
            "CHAR_LIMIT_AIBUILDER_RESOLUTION": 128000,
            "CHAR_LIMIT_AIBUILDER_SUMMARY": 128000,

            # Lock file
            "LOCK_FILE": "kb_building.lock",

            # Storage and sync
            "STORAGE_DIR": str(BASE_DIR / "StorageAddress"),
            "STORAGE_FILE": str(
                BASE_DIR / "StorageAddress" / "SyncAddress.json"
            ),
            "DEFAULT_SUBFOLDER": "IncidentAnalysis_Clustered_File",
            "DETAILS_FOLDER": "Details",

            # Temp files
            "TEMP_DIR": str(BASE_DIR / "temp_opened_files"),
            "TEMP_RECORD_PATH": str(
                BASE_DIR / "temp_opened_files" / "temp_open_files.json"
            ),

            # JSON data
            "JSON_DATA_DIR": str(BASE_DIR / "json_data"),

            # Cloud sync URL (optional, configurable)
            "CLOUD_SYNC_URL": os.getenv("CLOUD_SYNC_URL", ""),
        }

        self._config_cache["flask_config"] = config
        return config

    def get_cloud_ollama_config(self):
        """Return subset of configuration related to cloud Ollama."""
        if "ollama_cloud_config" in self._config_cache:
            return self._config_cache["ollama_cloud_config"]

        flask_config = self.get_flask_config()
        config = {
            "base_url": flask_config.get(
                "OLLAMA_CLOUD_BASE_URL", ""
            ),
            "api_key": flask_config.get("OLLAMA_API_KEY", ""),
            "default_model": flask_config.get(
                "OLLAMA_DEFAULT_MODEL",
                "deepseek-coder-v2:latest"
            ),
            "timeout_seconds": flask_config.get(
                "OLLAMA_TIMEOUT_SECONDS", 60
            ),
        }
        self._config_cache["ollama_cloud_config"] = config
        return config

    def get_local_ollama_config(self):
        """Return configuration for on-prem/local Ollama endpoint."""
        if "ollama_local_config" in self._config_cache:
            return self._config_cache["ollama_local_config"]

        flask_config = self.get_flask_config()
        config = {
            "base_url": (
                flask_config.get(
                    "OLLAMA_LOCAL_BASE_URL",
                    "http://127.0.0.1:11434"
                ).rstrip("/")
            ),
            "default_model": flask_config.get(
                "OLLAMA_LOCAL_MODEL",  # 優先使用本地專用模型配置
                flask_config.get(
                    "OLLAMA_DEFAULT_MODEL",  # 其次使用通用配置
                    "llama3.2:latest"  # 最後 fallback 到輕量級本地模型
                )
            ),
            "timeout_seconds": flask_config.get(
                "OLLAMA_LOCAL_TIMEOUT_SECONDS", 60
            ),
        }
        self._config_cache["ollama_local_config"] = config
        return config

    def get_ollama_config(self):
        """
        Backward-compatible accessor for cloud Ollama settings.

        Deprecated: prefer get_cloud_ollama_config or
                   get_local_ollama_config.
        """
        return self.get_cloud_ollama_config()

    def get_weight_config(self):
        """
        Get weight configuration for risk scoring

        Returns:
        {
            "severityWeight": 0.6,
            "frequencyWeight": 0.4,
            "total": 1.0
        }
        """
        config_path = CONFIG_DIR / "weight_config.json"

        if not config_path.exists():
            # Default weights
            default_config = {
                "severityWeight": 0.6,
                "frequencyWeight": 0.4,
                "total": 1.0
            }
            # Create default config file
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, ensure_ascii=False, indent=2)
            return default_config

        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        # Validate weight sum
        total = (
            config.get("severityWeight", 0) +
            config.get("frequencyWeight", 0)
        )
        if abs(total - 1.0) > 0.0001:
            raise ValueError(
                f"Weight sum {total} != 1.0. "
                "Please fix weight_config.json"
            )

        return config

    def save_weight_config(self, config):
        """
        Save weight configuration

        Validates:
        - severityWeight + frequencyWeight = 1.0
          (tolerance ±0.0001)
        """
        # Validate sum
        total = (
            config.get("severityWeight", 0) +
            config.get("frequencyWeight", 0)
        )
        if abs(total - 1.0) > 0.0001:
            raise ValueError(f"Weight sum {total} != 1.0")

        config["total"] = 1.0  # Ensure total is set

        config_path = CONFIG_DIR / "weight_config.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    def get_risk_weights_config(self):
        """
        Get risk component weights configuration

        Returns:
        {
            'keyword': 5.0,
            'multi_user': 3.0,
            'escalation': 2.0,
            'component_freq': 5.0,
            'entity_freq': 3.0,
            'time_cluster': 2.0
        }
        """
        config_path = CONFIG_DIR / "risk_weights.json"

        # Default component weights
        default_config = {
            'keyword': 5.0,
            'multi_user': 3.0,
            'escalation': 2.0,
            'component_freq': 5.0,
            'entity_freq': 3.0,
            'time_cluster': 2.0
        }

        if not config_path.exists():
            # Create default config file
            self.save_risk_weights_config(default_config)
            return default_config

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Support both flat and grouped formats
            if 'severity' in data and 'frequency' in data:
                # Grouped format (from JSON file)
                return {
                    'keyword': data.get('severity', {}).get('keyword', 5.0),
                    'multi_user': data.get('severity', {}).get('multi_user', 3.0),
                    'escalation': data.get('severity', {}).get('escalation', 2.0),
                    'component_freq': data.get('frequency', {}).get('component_freq', 5.0),
                    'entity_freq': data.get('frequency', {}).get('entity_freq', 3.0),
                    'time_cluster': data.get('frequency', {}).get('time_cluster', 2.0)
                }
            else:
                # Flat format (backward compatible)
                return {**default_config, **data}

        except Exception as e:
            from core import log_error
            log_error(f"Load risk weights config error: {e}")
            return default_config

    def save_risk_weights_config(self, weights):
        """
        Save risk component weights configuration

        Args:
            weights: Dict with component weights
                {
                    'keyword': 5.0,
                    'multi_user': 3.0,
                    'escalation': 2.0,
                    'component_freq': 5.0,
                    'entity_freq': 3.0,
                    'time_cluster': 2.0
                }

        Raises:
            ValueError: If any weight <= 0
        """
        # Validate weights
        for key, value in weights.items():
            if value <= 0:
                raise ValueError(
                    f"權重值必須大於 0：{key} = {value}"
                )

        # Save in grouped format for better organization
        config_data = {
            "severity": {
                "keyword": weights.get('keyword', 5.0),
                "multi_user": weights.get('multi_user', 3.0),
                "escalation": weights.get('escalation', 2.0)
            },
            "frequency": {
                "component_freq": weights.get('component_freq', 5.0),
                "entity_freq": weights.get('entity_freq', 3.0),
                "time_cluster": weights.get('time_cluster', 2.0)
            }
        }

        config_path = CONFIG_DIR / "risk_weights.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)

        from core import log_info
        log_info(f"Risk weights config saved: {config_data}")

    def get_prompt_config(self, prompt_type="default"):
        """
        Get prompt configuration

        Args:
            prompt_type: "summary", "solution", "cluster_name", etc.

        Returns:
            Prompt template string
        """
        config_path = CONFIG_DIR / "prompt_config.json"

        if not config_path.exists():
            # Default prompts
            default_config = {
                "summary": "請摘要以下問題描述：",
                "solution": "請提取可操作的解決方案：",
                "cluster_name": "請為以下工單群集命名（30字以內）：",
            }
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, ensure_ascii=False, indent=2)
            return default_config.get(prompt_type, "")

        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        return config.get(prompt_type, "")

    def save_prompt_config(self, prompt_type, content):
        """Save prompt configuration"""
        config_path = CONFIG_DIR / "prompt_config.json"

        # Load existing config
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            config = {}

        # Update
        config[prompt_type] = content

        # Save
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    def get_category_mapping(self):
        """Get category mapping configuration"""
        config_path = CONFIG_DIR / "category_mapping.json"

        if not config_path.exists():
            # Default empty mapping
            return {}

        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def get_sharepoint_path(self):
        """
        Get SharePoint sync path from StorageAddress/SyncAddress.json

        Returns:
            Path string or None if not configured
        """
        config_path = STORAGE_DIR / "SyncAddress.json"

        if not config_path.exists():
            return None

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            return config.get("path", None)
        except Exception:
            return None


# ==================== Global Instance ====================

_config_loader = None


def get_config_loader():
    """Get global ConfigLoader instance (singleton)"""
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader


# Phase 12 Emergent Fix: Production config validation
DEFAULT_SECRET_KEY = "dev-secret-key-change-in-production"


def validate_production_config(config: dict) -> None:
    """
    Validate configuration for production environment.

    Phase 12 Emergent Fix: Ensure SECRET_KEY is not the default in production.

    Args:
        config: Flask configuration dict

    Raises:
        ValueError: If configuration is invalid for production
    """
    flask_env = os.environ.get("FLASK_ENV", "development").lower()

    if flask_env == "production":
        secret_key = config.get("SECRET_KEY", "")

        # Check if SECRET_KEY is the default or empty
        if secret_key == DEFAULT_SECRET_KEY:
            raise ValueError(
                "SECURITY ERROR: Cannot use default SECRET_KEY in production. "
                "Set SECRET_KEY environment variable to a secure random value."
            )

        if not secret_key or len(secret_key) < 16:
            raise ValueError(
                "SECURITY ERROR: SECRET_KEY must be at least 16 characters in production. "
                "Set SECRET_KEY environment variable to a secure random value."
            )

        print("✅ [Security] Production config validated: SECRET_KEY is properly configured")


def load_config():
    """
    Load configuration for Flask app

    Returns:
        Flask configuration dict

    Raises:
        ValueError: If production configuration is invalid
    """
    loader = get_config_loader()
    config = loader.get_flask_config()

    # Phase 12 Emergent Fix: Validate production config
    validate_production_config(config)

    return config


# ==================== Helper Functions ====================

def ensure_directories():
    """Ensure all required directories exist and track creation status"""
    # Lazy import to avoid circular dependency
    try:
        from core.startup_tracker import record_directory_created, record_directory_existing
        tracking_enabled = True
    except ImportError:
        tracking_enabled = False

    loader = get_config_loader()
    config = loader.get_flask_config()

    dirs_to_create = [
        config["UPLOAD_FOLDER"],
        config["OUTPUT_CLUSTERED"],
        config["OUTPUT_UNCLUSTERED"],
        config["CACHE_DIR"],
        config["CHAT_HISTORY_DIR"],
        config["STORAGE_DIR"],
        config["TEMP_DIR"],
        config["JSON_DATA_DIR"],
        str(CONFIG_DIR),
        str(BASE_DIR / "backup"),
    ]

    for dir_path in dirs_to_create:
        path = Path(dir_path)
        existed = path.exists()
        path.mkdir(parents=True, exist_ok=True)

        if tracking_enabled:
            dirname = path.name
            if existed:
                record_directory_existing(dirname)
            else:
                record_directory_created(dirname)


def cleanup_lock_file():
    """Remove lock file if it exists (startup cleanup) and track removal"""
    # Lazy import to avoid circular dependency
    try:
        from core.startup_tracker import record_lock_cleanup
        tracking_enabled = True
    except ImportError:
        tracking_enabled = False

    loader = get_config_loader()
    config = loader.get_flask_config()
    lock_file = BASE_DIR / config["LOCK_FILE"]

    if lock_file.exists():
        lock_file.unlink()
        print("檢查到鎖定檔，已主動移除")
        if tracking_enabled:
            record_lock_cleanup(True)
    else:
        if tracking_enabled:
            record_lock_cleanup(False)


def cleanup_cache():
    """Clear all JSON files in cache directory (startup cleanup) and track count"""
    # Lazy import to avoid circular dependency
    try:
        from core.startup_tracker import record_cache_cleanup
        tracking_enabled = True
    except ImportError:
        tracking_enabled = False

    loader = get_config_loader()
    config = loader.get_flask_config()
    cache_dir = Path(config["CACHE_DIR"])

    removed_count = 0
    if cache_dir.exists():
        for file in cache_dir.iterdir():
            if file.suffix == ".json":
                try:
                    file.unlink()
                    removed_count += 1
                except Exception as e:
                    print(f"⚠️ 無法刪除 {file.name}：{e}")
        print(f"已清空 cache 目錄下 {removed_count} 個 JSON 檔案")
    else:
        cache_dir.mkdir(parents=True, exist_ok=True)
        print("cache 目錄不存在，已自動建立")

    if tracking_enabled:
        record_cache_cleanup(removed_count)


def initialize_app():
    """
    Initialize application on startup with status tracking

    Performs:
    1. Record startup begin time
    2. Ensure all directories exist (tracked)
    3. Cleanup lock file (tracked)
    4. Cleanup cache (tracked)
    5. Record config loaded status
    """
    # Lazy import to avoid circular dependency
    try:
        from core.startup_tracker import (
            record_startup_begin,
            record_config_loaded,
            record_error
        )
        tracking_enabled = True
    except ImportError:
        tracking_enabled = False

    # Record startup begin
    if tracking_enabled:
        record_startup_begin()

    try:
        ensure_directories()
        cleanup_lock_file()
        cleanup_cache()

        # Record successful config load
        if tracking_enabled:
            record_config_loaded(True, {
                "env_file": os.path.exists(BASE_DIR / ".env"),
                "flask_config": True,
                "ollama_config": bool(
                    os.getenv('OLLAMA_CLOUD_BASE_URL') or
                    os.getenv('OLLAMA_LOCAL_BASE_URL')
                )
            })

    except Exception as e:
        if tracking_enabled:
            record_error(str(e))
            record_config_loaded(False)
        raise
