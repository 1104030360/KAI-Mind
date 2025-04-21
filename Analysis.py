# ==================== Standard Library Imports ====================
import asyncio
import glob
import hashlib
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path

# ==================== Third-Party Library Imports ====================
import aiohttp
import hdbscan
import numpy as np
import openpyxl
import pandas as pd
import requests
import umap
from flask import Flask, jsonify, render_template, request, send_file, session
from jsonschema import validate, ValidationError
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from sentence_transformers import util
from sklearn.cluster import KMeans
from tqdm import tqdm
from typer import prompt
from werkzeug.utils import secure_filename

# ==================== Phase 1-2: COM 依賴已完全移除 ====================
# Phase 1-2 (2025-11-19):
# - 移除 win32com.client 和 pythoncom imports
# - 移除 HAS_WIN32 capability flag
# - 移除 kill_all_excel_processes (已從 build_kb.py 刪除)
# - 所有 Excel 操作改用 OpenPyXL (via utils.excel_client)

# ==================== Local Module Imports ====================
from gpt_utils import (
    analyze_with_ai_builder_then_fallback,
    extract_problem_with_custom_prompt,
    extract_resolution_suggestion,
)
from gptChat import run_offline_gpt
from SmartScoring import (
    extract_cluster_name,
    extract_keywords,
    is_actionable_resolution,
    is_escalated,
    is_high_risk,
    is_multi_user,
    load_embeddings,
    load_examples_from_json,
    recommend_solution,
)
from utils.cluster_utils import apply_excel_formatting_summary
# Phase 1-4: Removed unused COM helper imports (save_and_close_excel, is_file_locked)
from utils.config_utils import read_sync_path
from utils.prompt_utils import read_json, MAP_FILE, PROMPT_FILE

# ==================== Phase 1: New Architecture Imports ====================
# Import core infrastructure
from core import (
    register_error_handlers,
    setup_logger,
)
from core.config_loader import load_config, initialize_app

# Import blueprints
from api import (
    upload_bp,
    chat_bp,
    cluster_bp,
    config_bp,
    history_bp,
    page_bp,
    health_bp,
)

# ==================== Configuration ====================
# Note: Model warmup has been moved to SmartScoring.py (executed on import)
# Note: All configuration has been centralized to core/config_loader.py

# Load configuration
config = load_config()

# Initialize application (directories, cache cleanup, lock file cleanup)
initialize_app()

# Create Flask app
app = Flask(__name__)

# Configure Flask app from centralized config
app.secret_key = config['SECRET_KEY']
app.config['SESSION_TYPE'] = config['SESSION_TYPE']
app.config['UPLOAD_FOLDER'] = config['UPLOAD_FOLDER']
app.config['MAX_CONTENT_LENGTH'] = config['MAX_CONTENT_LENGTH']

# Global configuration values (loaded from centralized config)
# Note: These are kept for backward compatibility with existing code
POWERAUTOMATE_CLASSIFY_URL = config['POWERAUTOMATE_CLASSIFY_URL']
POWERAUTOMATE_SUMMARY_URL = config['POWERAUTOMATE_SUMMARY_URL']
KMEANS_MIN_COUNT = config['KMEANS_MIN_COUNT']
KMEANS_MIN_RANGE = config['KMEANS_MIN_RANGE']
KMEANS_MIN_STDDEV = config['KMEANS_MIN_STDDEV']

# ==================== Utility Functions ====================
# Note: Utility functions have been migrated to utils/
# - _write_sync_path() → utils/config_utils.py (as write_sync_path)
# - _validate_path_writable() → utils/config_utils.py (as validate_path_writable)
# - get_custom_export_dir() → utils/config_utils.py
# - get_sync_path() → utils/config_utils.py (as read_sync_path)
# - allowed_file() → utils/validation_utils.py (as is_allowed_file)

# ==================== Phase 1: Blueprint & Error Handler Registration ===
# Setup logger
setup_logger(app)

# Register error handlers
register_error_handlers(app)

# Note: ensure_directories() is already called in initialize_app() above
# (line 97)

# Register blueprints with /api/v2 prefix (避免與舊路由衝突)
# No prefix for page routes (backward compatibility)
app.register_blueprint(upload_bp, url_prefix='/api/v2')
app.register_blueprint(chat_bp, url_prefix='/api/v2')
app.register_blueprint(cluster_bp, url_prefix='/api/v2')
app.register_blueprint(config_bp, url_prefix='/api/v2')
app.register_blueprint(history_bp, url_prefix='/api/v2')
app.register_blueprint(health_bp, url_prefix='/api/v2')  # Health check endpoints
app.register_blueprint(page_bp)  # No prefix for static pages

# Track blueprint registration for startup status
try:
    from core.startup_tracker import record_blueprint_registered
    for bp_name in ['upload', 'chat', 'cluster', 'config', 'history', 'health', 'page']:
        record_blueprint_registered(bp_name)
except ImportError:
    pass  # Tracker not available during initial imports


# ==================== Template Context Processor ====================
@app.context_processor
def inject_config():
    """Inject config into all templates for global access"""
    return {'config': config}


# ==================== Original Routes (Legacy - to be migrated) =========
# Note: These routes will gradually be removed as blueprints take over
# DO NOT DELETE yet - keep for backward compatibility during Phase 1

# 定義函數：處理特殊值（如 NaN、None 等）
# ==================== MIGRATED TO utils/data_utils.py ====================
# This function has been migrated to utils/data_utils.py
# Can be safely removed after testing
# def safe_value(val):
#     if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
#         return 0
#     elif val is None:
#         return None
#     elif isinstance(val, str):
#         return val
#     else:
#         return val
# =========================================================================

# Note: append_progress() has been migrated to services/ticket_service.py
# See TicketService._update_progress()
# Note: close_excel_if_open() has been migrated to utils/excel_utils.py
# Note: get_risk_level() has been migrated to services/risk_service.py
# Note: set_kmeans_thresholds_from_centroids() deprecated (no longer needed)

# Note: classify_summary_with_ai() has been migrated to services/cluster_service.py
# See ClusterService._classify_summary_with_ai()

# Note: write_summary_to_existing_details() has been migrated to utils/excel_utils.py
# See write_summary_sheet()

# 用於同步 Flask 路由呼叫 async 分析邏輯
# Note: analyze_excel(), analyze_excel_async(), and analyze_row_async()
# have been migrated to services/ticket_service.py
# See TicketService._process_uploaded_file_async() and _analyze_row_async()

# Note: Directory creation for SENTENCE_DIR and GPT_DATA_DIR is now handled by:
# - utils/sentence_utils.py: ensure_sentence_dir() (called automatically)
# - utils/prompt_utils.py: ensure_gpt_data_dir() (called automatically)
# Note: get_prompt_for_use() has been migrated to utils/prompt_utils.py

# ==================== Application Routes ====================
# Note: All routes have been migrated to Blueprints
# - Entry flow (/, /status, /main) → api/page_routes.py
# - Static pages → api/page_routes.py
# - KB status → api/cluster_routes.py
# - Health check → api/health_routes.py (except /ping kept here for startup)


@app.route('/ping')
def ping():
    """Health check endpoint"""
    return jsonify({"status": "ok", "message": "Server is running"}), 200


def is_flask_running():
    """檢查 Flask (127.0.0.1:3333) 是否已啟動"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect(("127.0.0.1", 3333))
        s.shutdown(socket.SHUT_RDWR)
        return True
    except BaseException:
        return False
    finally:
        s.close()


if __name__ == "__main__":
    # 判斷 Flask 是否已經有服務
    if not is_flask_running():
        webbrowser.open("http://127.0.0.1:3333")
    else:
        pass

    # Phase 12 Emergent Fix: Environment-based debug mode
    # Only enable debug/reloader if NOT in production
    flask_env = os.environ.get("FLASK_ENV", "development").lower()
    is_production = flask_env == "production"

    if is_production:
        # 生產環境：禁用 debug 和 reloader
        print("🔒 Production mode: debug and reloader disabled")
        app.run(host="0.0.0.0", debug=False, use_reloader=False, port=3333)
    else:
        # 開發模式：啟用熱重載 (debug=True, use_reloader=True)
        # - Python 檔案修改後會自動重啟伺服器
        # - 前端 JS/CSS 修改後需要強制刷新瀏覽器 (Cmd+Shift+R)
        # - host="0.0.0.0" 允許 Docker 容器外部訪問
        print("🔧 Development mode: debug and reloader enabled")
        app.run(host="0.0.0.0", debug=True, use_reloader=True, port=3333)
