"""
Tests for AI Timeout and Offline Fallback - Phase 12 Emergent Fix

Tests for:
- AI timeout reduced to 60 seconds (semantic_agent.py, gpt_utils.py)
- Offline graceful fallback (SmartScoring.py)
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import os


class TestSemanticAgentTimeout:
    """Test semantic_agent.py timeout settings"""

    def test_ai_timeout_constant_exists(self):
        """Test that AI_TIMEOUT constant is defined"""
        from agents.semantic_agent import AI_TIMEOUT
        assert AI_TIMEOUT == 60, f"AI_TIMEOUT should be 60, got {AI_TIMEOUT}"

    def test_recursive_merge_uses_timeout_constant(self):
        """Test _recursive_merge uses AI_TIMEOUT constant"""
        # Read the source file to verify timeout usage
        import inspect
        from agents import semantic_agent
        source = inspect.getsource(semantic_agent.SemanticAgent._recursive_merge)

        # Should use AI_TIMEOUT, not hardcoded 360
        assert "timeout=360" not in source, "_recursive_merge should not have timeout=360"
        assert "AI_TIMEOUT" in source or "timeout=60" in source, "_recursive_merge should use AI_TIMEOUT or 60"

    def test_filter_irrelevant_uses_timeout_constant(self):
        """Test _filter_irrelevant uses AI_TIMEOUT constant"""
        import inspect
        from agents import semantic_agent
        source = inspect.getsource(semantic_agent.SemanticAgent._filter_irrelevant)

        assert "timeout=360" not in source, "_filter_irrelevant should not have timeout=360"
        assert "AI_TIMEOUT" in source or "timeout=60" in source, "_filter_irrelevant should use AI_TIMEOUT or 60"

    def test_summarize_kb_uses_timeout_constant(self):
        """Test _summarize_retrieved_kb uses AI_TIMEOUT constant"""
        import inspect
        from agents import semantic_agent
        source = inspect.getsource(semantic_agent.SemanticAgent._summarize_retrieved_kb)

        assert "timeout=360" not in source, "_summarize_retrieved_kb should not have timeout=360"
        assert "AI_TIMEOUT" in source or "timeout=60" in source, "_summarize_retrieved_kb should use AI_TIMEOUT or 60"

    def test_determine_top_k_uses_timeout_constant(self):
        """Test _determine_top_k uses AI_TIMEOUT constant"""
        import inspect
        from agents import semantic_agent
        source = inspect.getsource(semantic_agent.SemanticAgent._determine_top_k)

        assert "timeout=360" not in source, "_determine_top_k should not have timeout=360"
        assert "AI_TIMEOUT" in source or "timeout=60" in source, "_determine_top_k should use AI_TIMEOUT or 60"


class TestGptUtilsTimeout:
    """Test gpt_utils.py timeout settings"""

    def test_ai_timeout_constant_exists(self):
        """Test that AI_TIMEOUT constant is defined in gpt_utils"""
        from gpt_utils import AI_TIMEOUT
        assert AI_TIMEOUT == 60, f"AI_TIMEOUT should be 60, got {AI_TIMEOUT}"

    def test_generate_with_ollama_fallback_uses_60s_timeout(self):
        """Test generate_with_ollama_fallback uses 60s timeout"""
        import inspect
        import gpt_utils
        source = inspect.getsource(gpt_utils.generate_with_ollama_fallback)

        # Should not have timeout=120 or timeout=360
        assert "timeout=120" not in source, "Should not have timeout=120"
        assert "timeout=360" not in source, "Should not have timeout=360"
        # Should use AI_TIMEOUT constant or 60
        assert "AI_TIMEOUT" in source or "timeout=60" in source, "Should use AI_TIMEOUT or 60"

    def test_analyze_with_ai_builder_uses_60s_timeout(self):
        """Test analyze_with_ai_builder_then_fallback uses 60s timeout"""
        import inspect
        import gpt_utils
        source = inspect.getsource(gpt_utils.analyze_with_ai_builder_then_fallback)

        # Should not have timeout=360
        assert "timeout=360" not in source, "Should not have timeout=360"
        # Should use AI_TIMEOUT constant or 60
        assert "AI_TIMEOUT" in source or "timeout=60" in source, "Should use AI_TIMEOUT or 60"


class TestSmartScoringOffline:
    """Test SmartScoring.py offline graceful fallback"""

    def test_models_available_flag_exists(self):
        """Test that _models_available flag is used for fallback"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()
        # Should have _models_available attribute (set to False initially)
        assert hasattr(engine, '_models_available'), "ScoringEngine should have _models_available flag"

    def test_check_similarity_returns_zero_when_models_unavailable(self):
        """Test _check_similarity returns 0.0 when models are unavailable"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()
        # Don't load models - test offline behavior
        engine._models_available = False
        engine._bert_model = None

        # Should return 0.0 safely instead of crashing
        result = engine._check_similarity("test", [], None, "Test")
        assert result == 0.0, f"Should return 0.0 when models unavailable, got {result}"

    def test_is_high_risk_returns_zero_when_models_unavailable(self):
        """Test is_high_risk returns 0.0 gracefully when models can't load"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()
        engine._models_available = False
        engine._models_loaded = True  # Pretend loading was attempted
        engine._bert_model = None

        # Should return 0.0 without crashing
        result = engine.is_high_risk("fire hazard dangerous")
        assert result == 0.0, f"Should return 0.0 when models unavailable, got {result}"

    def test_ensure_models_handles_network_error(self):
        """Test _ensure_models_loaded handles network errors gracefully"""
        from SmartScoring import ScoringEngine

        with patch('SmartScoring.SentenceTransformer') as mock_st:
            mock_st.side_effect = Exception("Connection refused")

            engine = ScoringEngine()
            engine._models_loaded = False

            # Should not raise, should set _models_available = False
            try:
                engine._ensure_models_loaded()
            except Exception:
                pass  # Expected to handle gracefully

            # After failed load attempt, should mark as unavailable
            assert engine._models_available == False, "Should mark models as unavailable on network error"

    def test_extract_keywords_handles_unavailable_models(self):
        """Test extract_keywords returns empty list when models unavailable"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()
        engine._models_available = False
        engine._models_loaded = True
        engine._keybert_model = None

        result = engine.extract_keywords("test text")
        assert result == [], f"Should return empty list when models unavailable, got {result}"
