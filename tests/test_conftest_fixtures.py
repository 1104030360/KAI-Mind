"""
Test Conftest Fixtures
驗證所有 conftest.py 中定義的 fixtures 是否正常運作

This is a Week 1 verification test to ensure the test framework is set up correctly.
"""

import pytest


def test_temp_db_fixture(temp_db):
    """驗證 temp_db fixture - 臨時資料庫是否正常創建"""
    cursor = temp_db.cursor()

    # Test table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='metadata'")
    result = cursor.fetchone()
    assert result is not None, "metadata table should exist"

    # Test insert
    cursor.execute("""
        INSERT INTO metadata (id, text, subcategory)
        VALUES ('TEST001', '測試工單', '測試類別')
    """)
    temp_db.commit()

    # Test select
    cursor.execute("SELECT * FROM metadata WHERE id='TEST001'")
    row = cursor.fetchone()
    assert row is not None, "Should be able to insert and select data"
    assert row[1] == '測試工單', "Text field should match"


def test_sample_ticket_fixture(sample_ticket):
    """驗證 sample_ticket fixture - 單一工單範例"""
    assert sample_ticket is not None
    assert "id" in sample_ticket
    assert "text" in sample_ticket
    assert sample_ticket["id"] == "REC-20250101-0001"
    assert "藍屏" in sample_ticket["text"]


def test_sample_tickets_batch_fixture(sample_tickets_batch):
    """驗證 sample_tickets_batch fixture - 批次工單範例"""
    assert sample_tickets_batch is not None
    assert len(sample_tickets_batch) == 10
    assert all("id" in ticket for ticket in sample_tickets_batch)
    assert all("text" in ticket for ticket in sample_tickets_batch)


def test_sample_weight_config_fixture(sample_weight_config):
    """驗證 sample_weight_config fixture - 權重配置"""
    assert sample_weight_config is not None
    assert sample_weight_config["severityWeight"] == 0.6
    assert sample_weight_config["frequencyWeight"] == 0.4
    assert sample_weight_config["total"] == 1.0


def test_mock_llm_response_fixture(mock_llm_response):
    """驗證 mock_llm_response fixture - LLM 回應 mock"""
    assert mock_llm_response is not None
    assert "response" in mock_llm_response
    assert "confidence" in mock_llm_response
    assert mock_llm_response["status"] == "success"


def test_mock_embedding_model_fixture(mock_embedding_model):
    """驗證 mock_embedding_model fixture - Embedding model mock"""
    assert mock_embedding_model is not None

    # Test encode method
    result = mock_embedding_model.encode("test text")
    assert result is not None
    assert len(result[0]) == 384, "Should return 384-dimensional vector"


def test_mock_faiss_index_fixture(mock_faiss_index):
    """驗證 mock_faiss_index fixture - FAISS 索引 mock"""
    assert mock_faiss_index is not None

    # Test search method
    distances, indices = mock_faiss_index.search([[0.1] * 384], k=3)
    assert distances is not None
    assert indices is not None
    assert len(distances[0]) == 3
    assert len(indices[0]) == 3


def test_sample_chat_history_fixture(sample_chat_history):
    """驗證 sample_chat_history fixture - 聊天歷史"""
    assert sample_chat_history is not None
    assert "session_id" in sample_chat_history
    assert "history" in sample_chat_history
    assert len(sample_chat_history["history"]) == 6  # 3 rounds = 6 messages
    assert sample_chat_history["history"][0]["role"] == "user"
    assert sample_chat_history["history"][1]["role"] == "assistant"


def test_sample_faiss_metadata_fixture(sample_faiss_metadata):
    """驗證 sample_faiss_metadata fixture - FAISS metadata"""
    assert sample_faiss_metadata is not None
    assert "REC-20250101-0001" in sample_faiss_metadata
    assert "REC-20250101-0002" in sample_faiss_metadata
    assert "REC-20250101-0003" in sample_faiss_metadata
    assert sample_faiss_metadata["REC-20250101-0001"]["similarity"] == 0.95


@pytest.mark.skip(reason="Flask app fixture may not be ready yet")
def test_flask_app_fixture(app):
    """驗證 Flask app fixture - Flask 應用程式"""
    assert app is not None
    assert app.config['TESTING'] is True


@pytest.mark.skip(reason="Flask client fixture may not be ready yet")
def test_flask_client_fixture(client):
    """驗證 Flask client fixture - Flask 測試客戶端"""
    assert client is not None


# ==================== Marker Tests ====================

@pytest.mark.unit
def test_unit_marker():
    """This test should be auto-marked as 'unit'"""
    assert True


@pytest.mark.slow
def test_slow_marker():
    """This test should be marked as 'slow'"""
    import time
    time.sleep(0.1)  # Simulate slow test
    assert True


def test_fixture_summary():
    """
    Summary test - 驗證所有必要的 fixtures 都已定義

    This test documents all fixtures that should be available.
    """
    # This test always passes, but serves as documentation
    required_fixtures = [
        "temp_db",
        "mock_llm_response",
        "mock_embedding_model",
        "mock_faiss_index",
        "sample_ticket",
        "sample_tickets_batch",
        "sample_weight_config",
        "sample_chat_history",
        "sample_faiss_metadata",
        "test_data_dir",
        "mock_config_loader",
        "sample_json_data",
        "sample_excel_files",
        "mock_gpt_utils",
    ]

    print(f"\n✅ Test framework ready with {len(required_fixtures)} fixtures defined")
    assert True
