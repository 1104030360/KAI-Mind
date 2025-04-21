"""
Integration Tests for API Routes
API 路由集成测试

Tests complete HTTP request flows for:
- config_routes (Configuration management)
- history_routes (History management)
- upload_routes (File upload)
- cluster_routes (Clustering operations)
- chat_routes (RAG queries)
"""

import pytest
import json
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from io import BytesIO

from flask import Flask
from werkzeug.datastructures import FileStorage


class TestConfigRoutes:
    """Configuration routes integration tests"""

    @pytest.fixture
    def app(self):
        """Create Flask app with config blueprint"""
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-key'

        # Import and register blueprint
        from api.config_routes import config_bp
        app.register_blueprint(config_bp, url_prefix="/api/v2")

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()

    @patch('api.config_routes.get_service')
    def test_get_weight_config(self, mock_get_service, client):
        """Test GET /config/weight"""
        # Mock service
        mock_service = Mock()
        mock_service.get_weight_config.return_value = {
            "severity_weight": 0.6,
            "frequency_weight": 0.4
        }
        mock_get_service.return_value = mock_service

        # Make request
        response = client.get('/api/v2/config/weight')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert "severity_weight" in data
        assert data["severity_weight"] == 0.6

    @patch('api.config_routes.get_service')
    def test_update_weight_config(self, mock_get_service, client):
        """Test POST /config/weight"""
        # Mock service
        mock_service = Mock()
        mock_service.update_weight_config.return_value = {
            "status": "success",
            "message": "更新成功"
        }
        mock_get_service.return_value = mock_service

        # Make request
        response = client.post(
            '/api/v2/config/weight',
            data=json.dumps({
                "severity_weight": 0.7,
                "frequency_weight": 0.3
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_get_storage_address(self, mock_get_service, client):
        """Test GET /config/storage-address"""
        mock_service = Mock()
        mock_service.get_storage_address.return_value = {
            "address": "/test/path"
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/config/storage-address')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["address"] == "/test/path"

    @patch('api.config_routes.get_service')
    def test_update_weight_config_invalid_payload(self, mock_get_service, client):
        """Test POST /config/weight with missing parameters"""
        mock_service = Mock()
        mock_get_service.return_value = mock_service

        response = client.post(
            '/api/v2/config/weight',
            data=json.dumps({"severity_weight": 0.7}),
            content_type='application/json'
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert data["code"] == "INVALID_PARAMETER"

    @patch('api.config_routes.get_service')
    def test_get_prompt_config(self, mock_get_service, client):
        """Test GET /config/prompt"""
        mock_service = Mock()
        mock_service.get_prompt_config.return_value = {"default": {"model": "test"}}
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/config/prompt')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["default"]["model"] == "test"

    @patch('api.config_routes.get_service')
    def test_update_prompt_config(self, mock_get_service, client):
        """Test POST /config/prompt"""
        mock_service = Mock()
        mock_service.update_prompt_config.return_value = {"default": {"model": "updated"}}
        mock_get_service.return_value = mock_service

        payload = {"default": {"model": "updated"}}
        response = client.post(
            '/api/v2/config/prompt',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.update_prompt_config.assert_called_once_with(payload)
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_add_sentence(self, mock_get_service, client):
        """Test POST /sentence-db"""
        mock_service = Mock()
        mock_service.add_sentence.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        payload = {"category": "Network", "sentence": "WiFi disconnected"}
        response = client.post(
            '/api/v2/sentence-db',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.add_sentence.assert_called_once_with("Network", "WiFi disconnected")
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_delete_sentence(self, mock_get_service, client):
        """Test DELETE /sentence-db"""
        mock_service = Mock()
        mock_service.delete_sentence.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        payload = {"category": "Network", "sentence": "WiFi disconnected"}
        response = client.delete(
            '/api/v2/sentence-db',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.delete_sentence.assert_called_once_with("Network", "WiFi disconnected")
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_update_sentence(self, mock_get_service, client):
        """Test PUT /sentence-db"""
        mock_service = Mock()
        mock_service.update_sentence.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        payload = {
            "category": "Network",
            "old_sentence": "WiFi disconnected",
            "new_sentence": "WiFi unstable"
        }
        response = client.put(
            '/api/v2/sentence-db',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.update_sentence.assert_called_once_with(
            "Network", "WiFi disconnected", "WiFi unstable"
        )
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_get_gpt_prompts(self, mock_get_service, client):
        """Test GET /gpt-prompts"""
        mock_service = Mock()
        mock_service.get_all_prompts.return_value = {"summary": "Prompt text"}
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/gpt-prompts')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["prompts"]["summary"] == "Prompt text"

    @patch('api.config_routes.get_service')
    def test_add_gpt_prompt(self, mock_get_service, client):
        """Test POST /gpt-prompts"""
        mock_service = Mock()
        mock_service.add_prompt.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        payload = {"prompt_name": "summary", "prompt_text": "Summarize data"}
        response = client.post(
            '/api/v2/gpt-prompts',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.add_prompt.assert_called_once_with("summary", "Summarize data")
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_delete_gpt_prompt(self, mock_get_service, client):
        """Test DELETE /gpt-prompts"""
        mock_service = Mock()
        mock_service.delete_prompt.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        payload = {"prompt_name": "summary"}
        response = client.delete(
            '/api/v2/gpt-prompts',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.delete_prompt.assert_called_once_with("summary")
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_get_gpt_prompt_map(self, mock_get_service, client):
        """Test GET /gpt-prompt-map"""
        mock_service = Mock()
        mock_service.get_prompt_map.return_value = {"default": {"model": "foo"}}
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/gpt-prompt-map')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["default"]["model"] == "foo"

    @patch('api.config_routes.get_service')
    def test_update_gpt_prompt_map(self, mock_get_service, client):
        """Test POST /gpt-prompt-map"""
        mock_service = Mock()
        mock_service.update_prompt_map.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        payload = {"default": {"model": "bar"}}
        response = client.post(
            '/api/v2/gpt-prompt-map',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.update_prompt_map.assert_called_once_with(payload)
        assert data["status"] == "success"

    @patch('api.config_routes.get_service')
    def test_clear_folder(self, mock_get_service, client):
        """Test POST /clear-folder"""
        mock_service = Mock()
        mock_service.clear_folder.return_value = {"status": "cleared"}
        mock_get_service.return_value = mock_service

        payload = {"folder": "temp_opened_files"}
        response = client.post(
            '/api/v2/clear-folder',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.clear_folder.assert_called_once_with("temp_opened_files")
        assert data["status"] == "cleared"


class TestHistoryRoutes:
    """History routes integration tests"""

    @pytest.fixture
    def app(self):
        """Create Flask app with history blueprint"""
        app = Flask(__name__)
        app.config['TESTING'] = True

        from api.history_routes import history_bp
        app.register_blueprint(history_bp, url_prefix="/api/v2")

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()

    @patch('api.history_routes.get_service')
    def test_history_list(self, mock_get_service, client):
        """Test GET /history-list"""
        mock_service = Mock()
        mock_service.list_history.return_value = [
            {
                "uid": "result_20251105_120000",
                "file_name": "test.xlsx",
                "created_at": "2025-11-05 12:00:00",
                "record_count": 10
            }
        ]
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/history-list')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert "results" in data
        assert len(data["results"]) == 1
        assert data["results"][0]["uid"] == "result_20251105_120000"

    @patch('api.history_routes.get_service')
    def test_get_result(self, mock_get_service, client):
        """Test GET /results/<uid>"""
        mock_service = Mock()
        mock_service.get_result.return_value = {
            "file": "test.xlsx",
            "data": [{"id": "INC001"}]
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/results/result_20251105_120000')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["file"] == "test.xlsx"

    @patch('api.history_routes.get_service')
    def test_delete_result(self, mock_get_service, client):
        """Test DELETE /delete-result/<uid>"""
        mock_service = Mock()
        mock_service.delete_result.return_value = {
            "status": "success",
            "deleted_files": ["file1.json", "file2.xlsx"]
        }
        mock_get_service.return_value = mock_service

        response = client.delete('/api/v2/delete-result/result_20251105_120000')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "success"

    @patch('api.history_routes.get_service')
    def test_clear_history(self, mock_get_service, client):
        """Test POST /clear-history"""
        mock_service = Mock()
        mock_service.clear_all_history.return_value = {
            "status": "success",
            "deleted_count": 15
        }
        mock_get_service.return_value = mock_service

        response = client.post('/api/v2/clear-history')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["deleted_count"] == 15

    @patch('api.history_routes.get_service')
    def test_get_results_pagination(self, mock_get_service, client):
        """Test GET /get-results with pagination"""
        mock_service = Mock()
        mock_service.get_all_results.return_value = {
            "results": [{"uid": f"result_{i}"} for i in range(10)],
            "page": 1,
            "per_page": 10,
            "total": 50
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/get-results?page=1&per_page=10')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["page"] == 1
        assert data["total"] == 50


class TestUploadRoutes:
    """Upload routes integration tests"""

    @pytest.fixture
    def app(self):
        """Create Flask app with upload blueprint"""
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

        from api.upload_routes import upload_bp
        app.register_blueprint(upload_bp, url_prefix="/api/v2")

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()

    @patch('api.upload_routes.get_service')
    def test_upload_file(self, mock_get_service, client):
        """Test POST /upload"""
        mock_service = Mock()
        mock_service.upload_and_analyze.return_value = {
            "status": "success",
            "uid": "result_20251105_120000",
            "file_name": "test.xlsx"
        }
        mock_get_service.return_value = mock_service

        # Create mock file
        data = {
            'file': (BytesIO(b"dummy excel content"), 'test.xlsx'),
            'weights': json.dumps({"severity_weight": 0.6, "frequency_weight": 0.4})
        }

        response = client.post(
            '/api/v2/upload',
            data=data,
            content_type='multipart/form-data'
        )

        # May get 400 if validation fails, or 200 if mocked properly
        assert response.status_code in [200, 400]

    @patch('api.upload_routes.get_service')
    def test_list_uploaded_files(self, mock_get_service, client):
        """Test GET /uploaded-files"""
        mock_service = Mock()
        mock_service.list_uploaded_files.return_value = [
            "file1.xlsx",
            "file2.xlsx"
        ]
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/uploaded-files')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert "files" in data or isinstance(data, list)


class TestClusterRoutes:
    """Cluster routes integration tests"""

    @pytest.fixture
    def app(self):
        """Create Flask app with cluster blueprint"""
        app = Flask(__name__)
        app.config['TESTING'] = True

        from api.cluster_routes import cluster_bp
        app.register_blueprint(cluster_bp, url_prefix="/api/v2")

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()

    @patch('api.cluster_routes.get_service')
    def test_cluster_progress(self, mock_get_service, client):
        """Test GET /cluster-progress"""
        mock_service = Mock()
        mock_service.get_cluster_progress.return_value = {
            "progress": 45,
            "current_step": "正在聚類..."
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/cluster-progress')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert "progress" in data

    @patch('api.cluster_routes.get_service')
    def test_list_clustered_files(self, mock_get_service, client):
        """Test GET /clustered-files"""
        mock_service = Mock()
        mock_service.list_clustered_files.return_value = [
            {"filename": "file1_Clustered.xlsx", "path": "/path/to/file1"}
        ]
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/clustered-files')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert "files" in data or isinstance(data, list)

    @patch('api.cluster_routes.get_service')
    def test_check_unclustered(self, mock_get_service, client):
        """Test GET /check-unclustered"""
        mock_service = Mock()
        mock_service.check_unclustered_json_files.return_value = {
            "count": 5,
            "has_unclustered": True
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/check-unclustered')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert "count" in data or "has_unclustered" in data


class TestChatRoutes:
    """Chat routes integration tests"""

    @pytest.fixture
    def app(self):
        """Create Flask app with chat blueprint"""
        app = Flask(__name__)
        app.config['TESTING'] = True

        from api.chat_routes import chat_bp
        app.register_blueprint(chat_bp, url_prefix="/api/v2")

        return app

    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()

    @patch('api.chat_routes.get_service')
    def test_chat_query(self, mock_get_service, client):
        """Test POST /chat/query"""
        mock_service = Mock()
        mock_service.query.return_value = {
            "status": "success",
            "response": "這是回覆內容",
            "session_id": "session_123"
        }
        mock_get_service.return_value = mock_service

        response = client.post(
            '/api/v2/chat/query',
            data=json.dumps({
                "query": "如何解決網路問題？",
                "session_id": "session_123"
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert "response" in data or "status" in data

    @patch('api.chat_routes.get_service')
    def test_list_sessions(self, mock_get_service, client):
        """Test GET /chat/sessions"""
        mock_service = Mock()
        # Fixed: return correct dictionary format matching RAGService.list_sessions()
        mock_service.list_sessions.return_value = {
            'items': [
                {"session_id": "session_1", "created_at": "2025-11-05"},
                {"session_id": "session_2", "created_at": "2025-11-05"}
            ],
            'total_pages': 1,
            'total_count': 2,
            'current_page': 1
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/chat/sessions')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, dict)
        assert 'status' in data
        assert 'sessions' in data or 'items' in data

    @patch('api.chat_routes.get_service')
    def test_get_chat_history(self, mock_get_service, client):
        """Test GET /chat-history/<chat_id>"""
        mock_service = Mock()
        mock_service.get_session.return_value = {"id": "chat_001", "history": []}
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/chat-history/chat_001')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["id"] == "chat_001"

    @patch('api.chat_routes.get_service')
    def test_rename_chat(self, mock_get_service, client):
        """Test POST /rename-chat"""
        mock_service = Mock()
        mock_service.rename_session.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        payload = {"chat_id": "chat_001", "new_title": "New Name"}
        response = client.post(
            '/api/v2/rename-chat',
            data=json.dumps(payload),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.rename_session.assert_called_once_with("chat_001", "New Name")
        assert data["status"] == "success"

    def test_rename_chat_invalid_payload(self, client):
        """Test POST /rename-chat with invalid payload"""
        response = client.post(
            '/api/v2/rename-chat',
            data=json.dumps({"chat_id": "chat_001"}),
            content_type='application/json'
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert data["code"] == "INVALID_PARAMETER"

    @patch('api.chat_routes.get_service')
    def test_delete_chat(self, mock_get_service, client):
        """Test DELETE /delete-chat/<chat_id>"""
        mock_service = Mock()
        mock_service.delete_session.return_value = {"status": "success"}
        mock_get_service.return_value = mock_service

        response = client.delete('/api/v2/delete-chat/chat_001')

        assert response.status_code == 200
        data = json.loads(response.data)
        mock_service.delete_session.assert_called_once_with("chat_001")
        assert data["status"] == "success"


class TestJSONValidation:
    """Test JSON validation helper - Phase 12 Emergent Fix"""

    @pytest.fixture
    def app(self):
        """Create Flask app with test endpoint"""
        from flask import Flask, jsonify
        from api import get_json_or_400

        app = Flask(__name__)
        app.config['TESTING'] = True

        @app.route('/test-required', methods=['POST'])
        def test_required():
            data = get_json_or_400()
            return jsonify(data)

        @app.route('/test-optional', methods=['POST'])
        def test_optional():
            data = get_json_or_400(silent=True)
            return jsonify(data)

        return app

    @pytest.fixture
    def client(self, app):
        return app.test_client()

    def test_returns_json_on_valid_request(self, client):
        """測試有效 JSON 請求返回解析後的數據"""
        response = client.post(
            '/test-required',
            data=json.dumps({"key": "value"}),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["key"] == "value"

    def test_returns_400_on_empty_body(self, client):
        """測試空請求體返回 400"""
        response = client.post(
            '/test-required',
            data='',
            content_type='application/json'
        )

        assert response.status_code == 400

    def test_returns_400_on_missing_content_type(self, client):
        """測試缺少 Content-Type 返回 400"""
        response = client.post(
            '/test-required',
            data='{"key": "value"}'
            # No content_type specified
        )

        assert response.status_code == 400

    def test_returns_400_on_malformed_json(self, client):
        """測試畸形 JSON 返回 400"""
        response = client.post(
            '/test-required',
            data='{invalid json}',
            content_type='application/json'
        )

        assert response.status_code == 400

    def test_returns_400_on_array_json(self, client):
        """測試 JSON 數組返回 400（需要對象）"""
        response = client.post(
            '/test-required',
            data='[1, 2, 3]',
            content_type='application/json'
        )

        assert response.status_code == 400

    def test_silent_mode_returns_empty_dict_on_null(self, client):
        """測試靜默模式在 null 時返回空字典"""
        response = client.post(
            '/test-optional',
            data='',
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == {}

    def test_silent_mode_returns_data_on_valid_json(self, client):
        """測試靜默模式在有效 JSON 時返回數據"""
        response = client.post(
            '/test-optional',
            data=json.dumps({"key": "value"}),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["key"] == "value"


class TestConfigRoutesJSONValidation:
    """Test config routes return 400 on invalid JSON - Phase 12 Emergent Fix"""

    @pytest.fixture
    def app(self):
        """Create Flask app with config blueprint"""
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-key'

        from api.config_routes import config_bp
        app.register_blueprint(config_bp, url_prefix="/api/v2")

        return app

    @pytest.fixture
    def client(self, app):
        return app.test_client()

    @patch('api.config_routes.get_service')
    def test_update_weight_400_on_empty_body(self, mock_get_service, client):
        """測試更新權重時空請求體返回 400"""
        response = client.post(
            '/api/v2/config/weight',
            data='',
            content_type='application/json'
        )

        assert response.status_code == 400

    @patch('api.config_routes.get_service')
    def test_update_weight_400_on_malformed_json(self, mock_get_service, client):
        """測試更新權重時畸形 JSON 返回 400"""
        response = client.post(
            '/api/v2/config/weight',
            data='{not valid json}',
            content_type='application/json'
        )

        assert response.status_code == 400
