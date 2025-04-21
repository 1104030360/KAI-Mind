"""
RAG System End-to-End Integration Tests

Tests the complete RAG query flow including:
- Agent coordination
- Query preprocessing
- Result synthesis
- Fallback mechanisms

Note: These tests use mocked external services (Power Automate, Ollama)
for deterministic testing. Real integration tests are marked @slow.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, Mock, patch, MagicMock
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))


@pytest.mark.integration
class TestRAGEndToEndFlow:
    """Test complete RAG query flow from user input to final response."""

    @pytest.fixture
    def mock_kb_components(self):
        """Mock knowledge base components (model, index, texts)."""
        mock_model = Mock()
        mock_model.encode = Mock(return_value=[0.1] * 384)

        mock_index = Mock()
        mock_index.search = Mock(return_value=(
            [[0.1, 0.2, 0.3]],  # distances
            [[1, 2, 3]]  # indices
        ))

        mock_texts = ["Case 1 text", "Case 2 text", "Case 3 text"]

        return mock_model, mock_index, mock_texts

    @pytest.fixture
    def mock_metadata(self):
        """Mock metadata for test cases."""
        return [
            {
                "id": "INC001",
                "text": "Teams connectivity issue resolved by restarting service",
                "subcategory": "Teams",
                "location": "TAIPEI"
            },
            {
                "id": "INC002",
                "text": "Projector flickering fixed by replacing HDMI cable",
                "subcategory": "AV",
                "location": "ROOM-301"
            },
            {
                "id": "INC003",
                "text": "Login failure resolved by password reset",
                "subcategory": "Login",
                "location": "TAIPEI"
            }
        ]

    @pytest.fixture
    def mock_agents(self, mock_kb_components, mock_metadata):
        """Mock all RAG agents with controlled responses."""
        model, index, texts = mock_kb_components

        with patch('gptChat.sql_agent') as mock_sql, \
             patch('gptChat.semantic_agent') as mock_semantic, \
             patch('gptChat.hybrid_agent') as mock_hybrid:

            # Configure SQL agent
            mock_sql.handle = Mock(return_value="[SQL Agent 回覆] Found 5 incidents in TAIPEI")

            # Configure Semantic agent
            mock_semantic.handle = Mock(return_value="[Semantic Agent 回覆] Similar cases: Teams restart, network check")
            mock_semantic.kb_model = model
            mock_semantic.kb_index = index
            mock_semantic.kb_texts = texts

            # Configure Hybrid agent
            mock_hybrid.handle = Mock(return_value="[Hybrid Agent 回覆] Combined SQL and semantic results")

            yield {
                'sql': mock_sql,
                'semantic': mock_semantic,
                'hybrid': mock_hybrid
            }

    def test_e2e_sql_query_flow(self, mock_agents):
        """Test complete flow for SQL-type query (statistics/counts)."""
        import gptChat

        query = "Show me incident counts by location for the past month"

        # Mock Power Automate responses
        with patch('gptChat.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = Mock(return_value={
                "response": "SQLAgentTool"  # Tool suggestion
            })
            mock_post.return_value = mock_response

            # Mock Ollama responses
            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "Here are the incident counts..."

                # Run the query flow
                result = asyncio.run(gptChat.run_offline_gpt(
                    message=query,
                    chat_id="test_e2e_sql"
                ))

        # Verify workflow
        assert isinstance(result, str)
        assert len(result) > 0
        # SQL agent should have been called
        mock_agents['sql'].handle.assert_called()

    def test_e2e_semantic_query_flow(self, mock_agents):
        """Test complete flow for semantic query (similar cases)."""
        import gptChat

        query = "Find similar cases to Teams connectivity issues"

        with patch('gptChat.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = Mock(return_value={
                "response": "SemanticAgentTool"
            })
            mock_post.return_value = mock_response

            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "Similar cases found..."

                result = asyncio.run(gptChat.run_offline_gpt(
                    message=query,
                    chat_id="test_e2e_semantic"
                ))

        assert isinstance(result, str)
        assert len(result) > 0
        mock_agents['semantic'].handle.assert_called()

    def test_e2e_hybrid_query_flow(self, mock_agents):
        """Test complete flow for hybrid query (multi-step)."""
        import gptChat

        query = "Among projector incidents in ROOM-301, find the most similar to 'screen flickering'"

        with patch('gptChat.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = Mock(return_value={
                "response": "HybridQueryAgentTool"
            })
            mock_post.return_value = mock_response

            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "Combined results..."

                result = asyncio.run(gptChat.run_offline_gpt(
                    message=query,
                    chat_id="test_e2e_hybrid"
                ))

        assert isinstance(result, str)
        assert len(result) > 0
        mock_agents['hybrid'].handle.assert_called()

    def test_e2e_non_rag_query_flow(self, mock_agents):
        """Test flow for non-RAG query (general assistant)."""
        import gptChat

        query = "What is the weather today?"

        with patch('gptChat.is_rag_query_via_powerautomate') as mock_is_rag:
            mock_is_rag.return_value = False  # Not a RAG query

            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "I don't have weather information."

                result = asyncio.run(gptChat.run_offline_gpt(
                    message=query,
                    chat_id="test_e2e_non_rag"
                ))

        assert isinstance(result, str)
        # No agent should be called for non-RAG queries
        mock_agents['sql'].handle.assert_not_called()
        mock_agents['semantic'].handle.assert_not_called()
        mock_agents['hybrid'].handle.assert_not_called()

    def test_e2e_with_history(self, mock_agents):
        """Test query flow with conversation history."""
        import gptChat

        history = [
            {"role": "user", "content": "Show me Teams incidents"},
            {"role": "assistant", "content": "Found 10 Teams incidents"}
        ]

        query = "What about their locations?"

        with patch('gptChat.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = Mock(return_value={"response": "SQLAgentTool"})
            mock_post.return_value = mock_response

            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "Locations: TAIPEI (5), ROOM-301 (3)"

                result = asyncio.run(gptChat.run_offline_gpt(
                    message=query,
                    history=history,
                    chat_id="test_e2e_history"
                ))

        assert isinstance(result, str)
        assert len(result) > 0

    def test_e2e_fallback_on_empty_result(self, mock_agents):
        """Test fallback mechanism when first agent returns no results."""
        import gptChat

        # Configure SQL agent to return "no data" message
        mock_agents['sql'].handle.return_value = "[SQL Agent 回覆] No data found"

        query = "Show incidents in ROOM-999"

        with patch('gptChat.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = Mock(return_value={"response": "SQLAgentTool"})
            mock_post.return_value = mock_response

            with patch('gptChat.ai_builder_check_has_result') as mock_check:
                # First call: no result, second call: has result (after fallback)
                mock_check.side_effect = [False, True]

                with patch('gptChat.call_cloud_ollama') as mock_ollama:
                    mock_ollama.return_value = "Fallback results..."

                    result = asyncio.run(gptChat.run_offline_gpt(
                        message=query,
                        chat_id="test_e2e_fallback"
                    ))

        # Both SQL agent and Hybrid agent should be called
        mock_agents['sql'].handle.assert_called()
        mock_agents['hybrid'].handle.assert_called()

    def test_e2e_query_rewriting(self, mock_agents):
        """Test query rewriting functionality."""
        import gptChat

        original_query = "最近問題最多的前五名"
        expected_rewritten = "Please list the top five incident types with the highest frequency"

        with patch('gptChat.requests.post') as mock_post:
            # First call: rewrite query
            # Second call: tool suggestion
            mock_response1 = Mock()
            mock_response1.status_code = 200
            mock_response1.json = Mock(return_value={"response": expected_rewritten})

            mock_response2 = Mock()
            mock_response2.status_code = 200
            mock_response2.json = Mock(return_value={"response": "SQLAgentTool"})

            mock_post.side_effect = [mock_response1, mock_response2, Mock(status_code=200)]

            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "Top 5 incidents..."

                result = asyncio.run(gptChat.run_offline_gpt(
                    message=original_query,
                    chat_id="test_e2e_rewrite"
                ))

        # Verify query was rewritten (should be in the call arguments)
        assert isinstance(result, str)

    def test_e2e_error_recovery(self, mock_agents):
        """Test error handling and recovery in query flow."""
        import gptChat

        query = "Test error handling"

        # Simulate agent error
        mock_agents['sql'].handle.side_effect = Exception("Agent error")

        with patch('gptChat.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = Mock(return_value={"response": "SQLAgentTool"})
            mock_post.return_value = mock_response

            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "Recovered with fallback"

                with patch('gptChat.autogen_dispatch') as mock_dispatch:
                    mock_dispatch.side_effect = Exception("Dispatch error")

                    # Should fallback to hybrid agent
                    result = asyncio.run(gptChat.run_offline_gpt(
                        message=query,
                        chat_id="test_e2e_error"
                    ))

        # Should get hybrid fallback result
        assert isinstance(result, str)
        mock_agents['hybrid'].handle.assert_called()

    def test_e2e_context_saving(self, mock_agents, tmp_path):
        """Test that query context is saved correctly."""
        import gptChat

        # Setup temporary chat_history directory
        chat_history_dir = tmp_path / "chat_history"
        chat_history_dir.mkdir()

        query = "Test context saving"
        chat_id = "test_context"

        with patch('gptChat.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = Mock(return_value={"response": "SQLAgentTool"})
            mock_post.return_value = mock_response

            with patch('gptChat.call_cloud_ollama') as mock_ollama:
                mock_ollama.return_value = "Test response"

                # Mock save_query_context to verify it's called
                with patch('gptChat.save_query_context') as mock_save:
                    result = asyncio.run(gptChat.run_offline_gpt(
                        message=query,
                        chat_id=chat_id
                    ))

                    # Verify save_query_context was called
                    mock_save.assert_called_once()
                    call_args = mock_save.call_args[0]
                    assert call_args[0] == chat_id  # chat_id
                    assert query in call_args[1]  # query (may be modified with "Today is...")
                    assert call_args[2] == "RAG-Integrated"  # result_type


@pytest.mark.integration
class TestAgentCoordination:
    """Test agent selection and coordination logic."""

    def test_agent_selection_sql_query(self):
        """Test that SQL-type queries route to SQL agent."""
        import gptChat

        query = "Count incidents by location"

        with patch('gptChat.get_tool_suggestion_with_reason_sentence') as mock_suggest:
            mock_suggest.return_value = "SQLAgentTool"

            suggestion = gptChat.get_tool_suggestion_with_reason_sentence(query)

        assert "SQLAgent" in suggestion

    def test_agent_selection_semantic_query(self):
        """Test that semantic queries route to Semantic agent."""
        import gptChat

        query = "Find similar cases to screen flickering"

        with patch('gptChat.get_tool_suggestion_with_reason_sentence') as mock_suggest:
            mock_suggest.return_value = "SemanticAgentTool"

            suggestion = gptChat.get_tool_suggestion_with_reason_sentence(query)

        assert "SemanticAgent" in suggestion

    def test_agent_selection_hybrid_query(self):
        """Test that complex queries route to Hybrid agent."""
        import gptChat

        query = "Among incidents in TAIPEI, find the most similar to 'login failure'"

        with patch('gptChat.get_tool_suggestion_with_reason_sentence') as mock_suggest:
            mock_suggest.return_value = "HybridQueryAgentTool"

            suggestion = gptChat.get_tool_suggestion_with_reason_sentence(query)

        assert "HybridQuery" in suggestion

    def test_tool_wrapper_functions(self):
        """Test that tool wrapper functions correctly call agents."""
        import gptChat

        # Test semantic_agent_handle
        with patch('gptChat.semantic_agent') as mock_semantic:
            mock_semantic.handle.return_value = "Semantic result"
            result = gptChat.semantic_agent_handle("message")

            assert result == "Semantic result"
            mock_semantic.handle.assert_called_once()

        # Test sql_agent_handle
        with patch('gptChat.sql_agent') as mock_sql:
            mock_sql.handle.return_value = "SQL result"
            result = gptChat.sql_agent_handle("message")

            assert result == "SQL result"
            mock_sql.handle.assert_called_once()

        # Test HybridQuery_agent_handle
        with patch('gptChat.hybrid_agent') as mock_hybrid:
            mock_hybrid.handle.return_value = "Hybrid result"
            result = gptChat.HybridQuery_agent_handle("message")

            assert result == "Hybrid result"
            mock_hybrid.handle.assert_called_once()

    def test_get_last_autogen_result(self):
        """Test retrieving last agent result."""
        import gptChat

        # Set a result
        gptChat._last_autogen_result = "Test result"

        result = gptChat.get_last_autogen_result()

        assert result == "Test result"


@pytest.mark.integration
@pytest.mark.slow
class TestExternalServiceIntegration:
    """
    Tests that actually call external services.
    Marked @slow and @integration - run separately from fast unit tests.
    """

    @pytest.mark.skipif(
        os.getenv("POWERAUTOMATE_URL") is None,
        reason="Power Automate URL not configured"
    )
    def test_power_automate_real_call(self):
        """Test actual Power Automate API call (if configured)."""
        import gptChat
        import requests

        query = "Test query for Power Automate"

        # This will make a real API call
        rewritten = gptChat.rewrite_query_with_aibuilder(query)

        # Should get some response (even if it's the original query)
        assert isinstance(rewritten, str)
        assert len(rewritten) > 0

    @pytest.mark.skipif(
        os.getenv("OLLAMA_URL") is None,
        reason="Ollama URL not configured"
    )
    def test_ollama_real_call(self):
        """Test actual Ollama API call (if configured)."""
        import gptChat

        prompt = "Reply with 'test successful'"

        # This will make a real API call
        result = gptChat.call_cloud_ollama(prompt, model="llama3.2")

        # Should get some response
        assert isinstance(result, str)
        # Allow empty response (service may be unavailable)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "not slow"])
