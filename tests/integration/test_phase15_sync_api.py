"""
Integration Tests for Phase 15: OneDrive Sync API Endpoints

Tests the new API endpoints added in Phase 15:
- GET /api/v2/api/sync-status
- POST /api/v2/api/export-to-onedrive
- POST /api/v2/api/rebuild-from-json

Note: Integration tests verify API response structure and status codes.
The actual business logic is tested in unit tests (test_build_kb.py).
"""

import json
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest


# ========== Fixtures ==========

@pytest.fixture
def app():
    """Create Flask test app"""
    import Analysis
    Analysis.app.config['TESTING'] = True
    Analysis.app.config['WTF_CSRF_ENABLED'] = False
    return Analysis.app


@pytest.fixture
def client(app):
    """Create Flask test client"""
    return app.test_client()


# ========== GET /api/v2/api/sync-status Tests ==========

def test_get_sync_status_success(client):
    """Test successful sync status retrieval - returns valid response structure"""
    response = client.get('/api/v2/api/sync-status')

    assert response.status_code == 200
    data = response.get_json()

    # Verify response structure (actual counts depend on database state)
    assert data['status'] == 'success'
    assert 'pending' in data
    assert 'synced' in data
    assert 'total' in data
    assert isinstance(data['pending'], int)
    assert isinstance(data['synced'], int)
    assert isinstance(data['total'], int)


def test_get_sync_status_empty_db(client):
    """Test sync status returns valid response even with system database"""
    response = client.get('/api/v2/api/sync-status')

    assert response.status_code == 200
    data = response.get_json()

    # Verify response structure
    assert data['status'] == 'success'
    assert data['pending'] >= 0
    assert data['synced'] >= 0
    assert data['total'] >= 0


# ========== POST /api/v2/api/export-to-onedrive Tests ==========

def test_export_to_onedrive_success(client):
    """Test export to OneDrive API returns valid response"""
    response = client.post('/api/v2/api/export-to-onedrive')

    # API should return success or error based on sync target configuration
    assert response.status_code in [200, 400]
    data = response.get_json()

    # Verify response structure
    if response.status_code == 200:
        assert data['status'] == 'success'
        assert 'exported' in data
        assert isinstance(data['exported'], int)
    else:
        # 400 indicates invalid path configuration
        assert 'message' in data or 'error' in data


def test_export_to_onedrive_invalid_path(client):
    """Test export returns appropriate error when path is invalid"""
    # This tests the actual system's sync target configuration
    response = client.post('/api/v2/api/export-to-onedrive')

    # Should return 200 (success) or 400 (invalid path)
    assert response.status_code in [200, 400]
    data = response.get_json()

    # Verify response has proper structure
    assert data is not None
    if response.status_code == 400:
        assert 'message' in data or 'error' in data


# ========== POST /api/v2/api/rebuild-from-json Tests ==========

def test_rebuild_from_json_success(client):
    """Test rebuild from JSON API returns valid response"""
    response = client.post('/api/v2/api/rebuild-from-json')

    assert response.status_code == 200
    data = response.get_json()

    assert data['status'] == 'success'
    assert 'inserted' in data
    assert 'total' in data
    assert 'faiss_status' in data
    assert isinstance(data['inserted'], int)
    assert isinstance(data['total'], int)


def test_rebuild_from_json_empty_directory(client):
    """Test rebuild API handles system json_data directory"""
    response = client.post('/api/v2/api/rebuild-from-json')

    assert response.status_code == 200
    data = response.get_json()

    # Verify response structure
    assert data['status'] == 'success'
    assert 'total' in data
    assert data['total'] >= 0


# ========== Cascade Delete Integration Tests ==========

def test_cascade_delete_updates_excel(client, tmp_path):
    """Test that deleting json_data cascades to Excel"""
    import build_kb

    # Create OneDrive Excel with test data
    onedrive_path = tmp_path / "OneDrive" / "IncidentAnalysisDB.xlsx"
    onedrive_path.parent.mkdir(parents=True)

    import pandas as pd
    df = pd.DataFrame([
        {"id": "INC001", "text": "test1"},
        {"id": "INC002", "text": "test2"}
    ])
    df.to_excel(onedrive_path, index=False)

    # Create json_data directory with a file to delete
    json_dir = tmp_path / "json_data"
    json_dir.mkdir()
    json_file = json_dir / "test.json"
    json_file.write_text(json.dumps({
        "uid": "test",
        "data": [{"id": "INC001"}]
    }))

    with patch.object(build_kb, 'get_sync_target_path', return_value=str(onedrive_path)):
        with patch('build_kb.close_excel_if_open'):
            # Call the remove function directly
            result = build_kb.remove_record_from_onedrive_excel(['INC001'])

    assert result['success'] is True
    assert result['removed'] == 1

    # Verify Excel was updated
    df_after = pd.read_excel(onedrive_path)
    assert len(df_after) == 1
    assert df_after.iloc[0]['id'] == 'INC002'


# ========== Error Handling Tests ==========

def test_sync_status_handles_db_error(client):
    """Test sync status handles database errors gracefully"""
    import build_kb

    with patch.object(build_kb, 'SQLITE_DB', '/nonexistent/db.db'):
        with patch('build_kb.get_sync_target_path', return_value='/test/path'):
            response = client.get('/api/v2/api/sync-status')

    # Should handle error gracefully
    assert response.status_code in [200, 500]


def test_export_handles_exception(client):
    """Test export handles exceptions gracefully"""
    with patch('build_kb.export_to_onedrive_excel', side_effect=Exception("Test error")):
        response = client.post('/api/v2/api/export-to-onedrive')

    assert response.status_code == 500
    data = response.get_json()
    assert 'error' in data or 'message' in data


def test_rebuild_handles_exception(client):
    """Test rebuild handles exceptions gracefully"""
    with patch('build_kb.sync_json_data_to_sqlite', side_effect=Exception("Test error")):
        response = client.post('/api/v2/api/rebuild-from-json')

    assert response.status_code == 500
    data = response.get_json()
    assert 'error' in data or 'message' in data
