"""
Test Configuration and Fixtures
测试配置和通用 Fixtures

Provides:
- Flask app test client
- Database fixtures
- Mock fixtures for external dependencies
- Test data generators
"""

import json
import os
import sys
import tempfile
import shutil
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def _install_sentence_transformers_stub():
    """Provide lightweight sentence_transformers stub for test environment."""
    if "sentence_transformers" in sys.modules:
        return

    module = ModuleType("sentence_transformers")

    class _DummySentenceTransformer:
        def __init__(self, *args, **kwargs):
            pass

        def encode(self, texts, **kwargs):
            arr = np.atleast_1d(texts)
            vectors = []
            for value in arr:
                text = str(value)
                vectors.append(
                    np.array(
                        [len(text), sum(ord(c) for c in text) % 97, hash(text) % 101],
                        dtype=np.float32,
                    )
                )
            return np.vstack(vectors)

    class _DummyCrossEncoder:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, pairs):
            if not pairs:
                return np.array([], dtype=np.float32)
            return np.linspace(0.9, 0.1, num=len(pairs), dtype=np.float32)

    def _cos_sim(a, b):
        a = np.atleast_2d(np.asarray(a, dtype=np.float32))
        b = np.atleast_2d(np.asarray(b, dtype=np.float32))
        a_norm = np.linalg.norm(a, axis=1, keepdims=True)
        b_norm = np.linalg.norm(b, axis=1, keepdims=True)
        a_norm[a_norm == 0] = 1e-8
        b_norm[b_norm == 0] = 1e-8
        return (a @ b.T) / (a_norm * b_norm)

    module.SentenceTransformer = _DummySentenceTransformer
    module.CrossEncoder = _DummyCrossEncoder
    module.util = SimpleNamespace(cos_sim=_cos_sim)

    sys.modules["sentence_transformers"] = module


_install_sentence_transformers_stub()


@pytest.fixture(scope="session")
def test_data_dir():
    """Create temporary directory for test data"""
    temp_dir = tempfile.mkdtemp(prefix="test_data_")
    yield temp_dir
    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_config_loader(monkeypatch, test_data_dir):
    """Mock ConfigLoader for testing"""
    from core.config_loader import ConfigLoader

    # Create test config files
    config_dir = Path(test_data_dir) / "config"
    config_dir.mkdir(exist_ok=True)

    # Create test weight config
    weight_config_path = config_dir / "weight_config.json"
    weight_config_path.write_text('{"severity_weight": 0.6, "frequency_weight": 0.4}')

    # Create test prompt config
    prompt_config_path = config_dir / "prompt_config.json"
    prompt_config_path.write_text('{"test_prompt": "test value"}')

    # Create test storage address
    storage_path = config_dir / "SyncAddress.json"
    storage_path.write_text('{"address": "/test/path"}')

    # Monkey patch config paths
    def mock_init(self):
        self.weight_config_path = str(weight_config_path)
        self.prompt_config_path = str(prompt_config_path)
        self.storage_address_path = str(storage_path)
        self.sentence_db_path = str(config_dir / "sentence_db.json")
        self.gpt_prompts_path = str(config_dir / "gpt_prompts.json")
        self.prompt_map_path = str(config_dir / "prompt_map.json")

    monkeypatch.setattr(ConfigLoader, "__init__", mock_init)

    return ConfigLoader()


@pytest.fixture
def mock_flask_app():
    """Create a minimal Flask app for testing"""
    from flask import Flask

    app = Flask(__name__)
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'

    return app


@pytest.fixture
def flask_client(mock_flask_app):
    """Create Flask test client"""
    return mock_flask_app.test_client()


@pytest.fixture
def sample_json_data(test_data_dir):
    """Create sample JSON data files for testing"""
    json_dir = Path(test_data_dir) / "json_data"
    json_dir.mkdir(exist_ok=True)

    # Create sample result file
    result_file = json_dir / "result_20251105_120000.json"
    result_file.write_text('''
    {
        "file": "test.xlsx",
        "analysisTime": "2025-11-05 12:00:00",
        "data": [
            {"id": "REC-20251105-0001", "description": "Test ticket 1"},
            {"id": "REC-20251105-0002", "description": "Test ticket 2"}
        ]
    }
    ''')

    return {
        "json_dir": str(json_dir),
        "result_uid": "result_20251105_120000",
        "result_path": str(result_file)
    }


@pytest.fixture
def sample_excel_files(test_data_dir):
    """Create sample Excel result files for testing"""
    unclustered_dir = Path(test_data_dir) / "excel_result_Unclustered"
    unclustered_dir.mkdir(exist_ok=True)

    uploads_dir = Path(test_data_dir) / "uploads"
    uploads_dir.mkdir(exist_ok=True)

    # Create dummy files
    result_file = unclustered_dir / "result_20251105_120000_Unclustered.xlsx"
    result_file.write_text("dummy excel content")

    original_file = uploads_dir / "original_20251105_120000.xlsx"
    original_file.write_text("dummy original content")

    return {
        "unclustered_dir": str(unclustered_dir),
        "uploads_dir": str(uploads_dir),
        "result_file": str(result_file),
        "original_file": str(original_file)
    }


@pytest.fixture
def ticket_repository(tmp_path):
    """Temporary TicketRepository wired to isolated progress檔案."""
    from repositories.ticket_repository import TicketRepository

    return TicketRepository(progress_file=str(tmp_path / "upload_progress.json"))


@pytest.fixture
def chat_repository(tmp_path):
    """Temporary ChatRepository 指向測試資料夾。"""
    from repositories.chat_repository import ChatRepository

    return ChatRepository(history_dir=tmp_path / "chat_history")


@pytest.fixture
def faiss_repository(tmp_path, monkeypatch):
    """Provide FAISSRepository with fake metadata/index paths."""
    metadata = tmp_path / "kb_metadata.json"
    metadata.write_text(json.dumps([{"id": "REC-20250101-0001", "text": "dummy"}], ensure_ascii=False), encoding="utf-8")
    index = tmp_path / "kb_index.faiss"
    index.write_bytes(b"faiss")
    texts = tmp_path / "kb_texts.pkl"
    texts.write_bytes(b"pickle")
    db = tmp_path / "result.db"
    db.write_bytes(b"db")

    fake_config = {
        "FAISS_INDEX_PATH": str(index),
        "FAISS_METADATA_PATH": str(metadata),
        "FAISS_TEXTS_PATH": str(texts),
        "DATABASE_PATH": str(db),
    }

    monkeypatch.setattr(
        "repositories.faiss_repository.load_config",
        lambda: fake_config,
    )

    from repositories.faiss_repository import FAISSRepository

    return FAISSRepository()


@pytest.fixture(autouse=True)
def reset_dependencies():
    """Reset dependency injection between tests"""
    from core.dependencies import reset_dependencies
    yield
    reset_dependencies()


@pytest.fixture
def mock_gpt_utils(monkeypatch):
    """Mock GPT utilities to avoid real API calls"""
    def mock_call_gpt(prompt, **kwargs):
        return "Mocked GPT response"

    def mock_call_gpt_with_cache(prompt, **kwargs):
        return "Mocked cached response"

    monkeypatch.setattr("gpt_utils.call_gpt", mock_call_gpt)
    monkeypatch.setattr("gpt_utils.call_gpt_with_cache", mock_call_gpt_with_cache)


# ==================== Additional Fixtures for Phase 2 ====================

@pytest.fixture
def mock_ticket_service(monkeypatch):
    """Mock TicketService for integration tests"""
    from unittest.mock import Mock
    from core.dependencies import _services

    mock_service = Mock()
    mock_service.process_uploaded_file.return_value = {
        "status": "success",
        "results": [
            {
                "id": "REC-20250101-0001",
                "problem_summary": "Mock problem",
                "solution_summary": "Mock solution",
                "risk_level": "low",
                "risk_score": 1.5
            }
        ]
    }
    mock_service.upload_and_analyze.return_value = {
        "status": "success",
        "uid": "test_uid",
        "results": [
            {
                "id": f"REC-20250101-{i:04d}",
                "problem_summary": f"Mock problem {i}",
                "solution_summary": f"Mock solution {i}",
                "risk_level": "low",
                "risk_score": 1.5 + i * 0.1
            }
            for i in range(1, 6)  # Generate 5 mock results
        ]
    }
    mock_service.analyze_batch.return_value = {"status": "success", "processed": 10}

    # Register mock service directly in the service registry
    _services["ticket"] = mock_service

    yield mock_service

    # Cleanup - remove mock service after test
    _services.pop("ticket", None)


@pytest.fixture
def mock_cluster_service(monkeypatch):
    """Mock ClusterService for integration tests"""
    from unittest.mock import Mock
    from core.dependencies import _services

    mock_service = Mock()
    mock_service.generate_clusters.return_value = {
        "status": "success",
        "clusters": 2,
        "file_path": "/mock/path/clustered.xlsx"
    }
    mock_service.export_clustered_excel.return_value = {
        "status": "success",
        "file_path": "/mock/path/export.xlsx"
    }

    # Register mock service directly in the service registry
    _services["cluster"] = mock_service

    yield mock_service

    # Cleanup - remove mock service after test
    _services.pop("cluster", None)


@pytest.fixture
def mock_risk_service(monkeypatch):
    """Mock RiskService for integration tests"""
    from unittest.mock import Mock
    from core.dependencies import _services

    mock_service = Mock()
    mock_service.calculate_risk_score.return_value = 2.5
    mock_service.get_risk_level.side_effect = lambda score: (
        "high" if score >= 5.0 else "medium" if score >= 3.0 else "low"
    )

    # Register mock service directly in the service registry
    _services["risk"] = mock_service

    yield mock_service

    # Cleanup - remove mock service after test
    _services.pop("risk", None)

@pytest.fixture
def benchmark():
    """
    Fallback benchmark fixture if pytest-benchmark is not installed.
    If pytest-benchmark is available, it will take precedence.
    """
    class MockBenchmark:
        def __call__(self, func, *args, **kwargs):
            """Execute function without benchmarking"""
            return func(*args, **kwargs)

    return MockBenchmark()


@pytest.fixture
def temp_db():
    """臨時 SQLite 資料庫 - 用於測試資料庫操作"""
    import sqlite3

    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create metadata table (matching actual schema in core/database.py)
    cursor.execute("""
        CREATE TABLE metadata (
            id TEXT PRIMARY KEY,
            text TEXT,
            subcategory TEXT,
            component TEXT,
            affected_entity TEXT,
            location TEXT,
            opened TEXT,
            analysisTime TEXT,
            problemSummary TEXT,
            solution TEXT,
            riskScore REAL,
            riskLevel TEXT
        )
    """)
    conn.commit()

    yield conn

    # Cleanup
    conn.close()
    try:
        os.unlink(db_path)
    except:
        pass


@pytest.fixture
def mock_llm_response():
    """Mock LLM API 回應 - 模擬 Power Automate / Ollama 回應"""
    return {
        "status": "success",
        "response": "這是模擬的 LLM 回應，用於測試目的。包含問題分析和解決建議。",
        "confidence": 0.92,
        "sources": [
            {"id": "REC-20250101-0001", "similarity": 0.95},
            {"id": "REC-20250101-0002", "similarity": 0.88}
        ]
    }


@pytest.fixture
def mock_embedding_model():
    """Mock Sentence Transformer - 模擬 384 維度向量"""
    from unittest.mock import MagicMock

    mock = MagicMock()
    # Return 384-dimensional vector (all-MiniLM-L6-v2 compatible)
    mock.encode.return_value = [[0.1] * 384]
    return mock


@pytest.fixture
def mock_faiss_index():
    """Mock FAISS 索引 - 模擬向量搜尋結果"""
    from unittest.mock import MagicMock

    mock = MagicMock()
    # Mock search returns (distances, indices)
    mock.search.return_value = (
        [[0.1, 0.2, 0.3]],  # distances (lower is better)
        [[1, 2, 3]]          # indices
    )
    mock.ntotal = 100  # Total vectors in index
    return mock


@pytest.fixture
def sample_ticket():
    """單一工單範例 - 包含所有必要欄位"""
    return {
        "id": "REC-20250101-0001",
        "text": "電腦無法開機，顯示藍屏錯誤 0x0000007B，懷疑是硬碟或驅動程式問題",
        "subcategory": "硬體故障",
        "component": "Desktop PC",
        "affected_entity": "IT Support",
        "location": "Taipei Office",
        "opened": "2025-01-01 10:00:00",
        "analysisTime": "2025-01-01 10:05:00",
        "riskLevel": "medium",
        "riskScore": 65.5  # Changed from impactScore to match schema
    }


@pytest.fixture
def sample_tickets_batch():
    """批次工單範例 (10 筆) - 使用 Faker 生成多樣化資料"""
    from faker import Faker
    fake = Faker('zh_TW')

    tickets = []
    categories = ["硬體故障", "軟體問題", "網路問題", "權限問題", "效能問題"]
    items = ["Desktop PC", "Laptop", "Server", "Printer", "Network Switch"]

    for i in range(10):
        tickets.append({
            "id": f"REC-2025{(i//12)+1:02d}{(i%12)+1:02d}-{i+1:04d}",
            "text": fake.text(max_nb_chars=100),
            "subcategory": fake.random_element(categories),
            "component": fake.random_element(items),
            "affected_entity": "IT Support",
            "location": fake.city(),
            "opened": fake.date_time_this_year().isoformat(),
            "analysisTime": fake.date_time_this_year().isoformat()
        })
    return tickets


@pytest.fixture
def sample_weight_config():
    """權重配置範例 - severityWeight: 0.6, frequencyWeight: 0.4"""
    return {
        "severityWeight": 0.6,
        "frequencyWeight": 0.4,
        "total": 1.0
    }


@pytest.fixture
def sample_chat_history():
    """聊天歷史範例 - 3 輪對話"""
    return {
        "session_id": "test_session_001",
        "title": "測試會話：如何解決藍屏問題",
        "history": [
            {"role": "user", "content": "如何解決藍屏問題？", "timestamp": "2025-01-01 10:00:00"},
            {"role": "assistant", "content": "藍屏問題（BSOD）通常與驅動程式或硬體故障有關。建議先檢查：\n1. 最近是否安裝新硬體或更新驅動程式\n2. 記錄藍屏錯誤代碼\n3. 執行記憶體診斷工具", "timestamp": "2025-01-01 10:00:08"},
            {"role": "user", "content": "錯誤代碼是 0x0000007B", "timestamp": "2025-01-01 10:01:00"},
            {"role": "assistant", "content": "錯誤代碼 0x0000007B 通常表示硬碟控制器驅動程式問題。請嘗試：\n1. 進入 BIOS 檢查 SATA 模式（AHCI vs IDE）\n2. 更新或重新安裝硬碟控制器驅動程式\n3. 檢查硬碟連接線是否鬆脫", "timestamp": "2025-01-01 10:01:12"},
            {"role": "user", "content": "謝謝！我先試試看", "timestamp": "2025-01-01 10:02:00"},
            {"role": "assistant", "content": "不客氣！如果問題持續，請提供更多硬體配置資訊，我可以進一步協助分析。", "timestamp": "2025-01-01 10:02:03"}
        ],
        "created_at": "2025-01-01 10:00:00",
        "updated_at": "2025-01-01 10:02:03"
    }


@pytest.fixture
def sample_faiss_metadata():
    """FAISS metadata 範例 - ID 與文本對應"""
    return {
        "REC-20250101-0001": {
            "text": "電腦無法開機，顯示藍屏錯誤 0x0000007B",
            "subcategory": "硬體故障",
            "similarity": 0.95
        },
        "REC-20250101-0002": {
            "text": "網路連線不穩定，經常斷線重連",
            "subcategory": "網路問題",
            "similarity": 0.88
        },
        "REC-20250101-0003": {
            "text": "印表機無法列印，顯示錯誤訊息 'Printer offline'",
            "subcategory": "硬體故障",
            "similarity": 0.82
        }
    }


@pytest.fixture
def app():
    """Flask 應用程式 fixture - 用於整合測試"""
    from Analysis import app as flask_app

    flask_app.config['TESTING'] = True
    flask_app.config['WTF_CSRF_ENABLED'] = False

    yield flask_app


@pytest.fixture
def client(app):
    """Flask 測試客戶端 - 用於 API 測試"""
    return app.test_client()


@pytest.fixture
def ci_helper(monkeypatch, tmp_path):
    """
    Configure必備環境變數，方便在 CI 中快速複用。
    """
    env = {
        "OLLAMA_API_KEY": "ci-test-key",
        "POWERAUTOMATE_URL": "https://example.com/pa",
        "POWERAUTOMATEANALYSIS_URL": "https://example.com/analysis",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)

    scripts = {
        "tests": "pytest -m 'not slow' -q",
        "coverage": "pytest --maxfail=1 --cov=api --cov=agents --cov=core --cov=services --cov=utils",
    }

    return SimpleNamespace(env=env, scripts=scripts, workspace=str(tmp_path))


# ==================== Pytest Configuration ====================

def pytest_configure(config):
    """配置 pytest markers"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )


def pytest_collection_modifyitems(config, items):
    """自動標記測試"""
    for item in items:
        # Auto-mark based on path
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        elif "unit" in str(item.fspath):
            item.add_marker(pytest.mark.unit)
        elif "performance" in str(item.fspath):
            item.add_marker(pytest.mark.performance)
            item.add_marker(pytest.mark.slow)
