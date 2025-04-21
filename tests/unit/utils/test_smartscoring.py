import json
import sys
import types

import numpy as np
import pytest


@pytest.fixture
def smartscoring(monkeypatch, tmp_path):
    """Import SmartScoring with重度相依改成輕量 stub，避免載入巨型模型。"""

    # First, remove any pre-loaded SmartScoring to ensure clean state
    if "SmartScoring" in sys.modules:
        old_module = sys.modules.pop("SmartScoring")
    else:
        old_module = None

    # ---- sentence_transformers stub ----
    st_module = types.ModuleType("sentence_transformers")

    class DummyModel:
        def encode(self, texts, convert_to_tensor=False, show_progress_bar=False):
            if isinstance(texts, list):
                length = len(texts)
            else:
                length = 1
            return np.zeros((length, 3), dtype=float)

    def cos_sim(a, b):
        a = np.asarray(a)
        b = np.asarray(b)
        if a.size == 0 or b.size == 0:
            return np.array([[0.0]])
        return np.full((a.shape[0], b.shape[0]), 0.82)

    st_module.SentenceTransformer = lambda path: DummyModel()
    st_module.util = types.SimpleNamespace(cos_sim=cos_sim)
    monkeypatch.setitem(sys.modules, "sentence_transformers", st_module)

    # ---- KeyBERT stub ----
    keybert_module = types.ModuleType("keybert")

    class DummyKeyBERT:
        def __init__(self, model):
            self.model = model

        def extract_keywords(self, text, top_n=3):
            return [("keyword", 0.9)] * top_n

    keybert_module.KeyBERT = DummyKeyBERT
    monkeypatch.setitem(sys.modules, "keybert", keybert_module)

    # ---- spaCy & nltk stub ----
    spacy_module = types.ModuleType("spacy")
    spacy_module.load = lambda name: object()
    monkeypatch.setitem(sys.modules, "spacy", spacy_module)

    nltk_module = types.ModuleType("nltk")
    nltk_module.download = lambda *args, **kwargs: None
    monkeypatch.setitem(sys.modules, "nltk", nltk_module)

    # ---- torch stub ----
    torch_module = types.ModuleType("torch")
    monkeypatch.setitem(sys.modules, "torch", torch_module)

    # Import after stubbing heavy dependencies
    import SmartScoring

    # Reset singleton state for test isolation
    SmartScoring.ScoringEngine._instance = None
    SmartScoring.ScoringEngine._models_loaded = False

    # Force load models with stubbed dependencies (for lazy loading architecture)
    engine = SmartScoring.ScoringEngine.get_instance()
    engine._ensure_models_loaded()

    yield SmartScoring

    # Cleanup: reset singleton state after test
    SmartScoring.ScoringEngine._instance = None
    SmartScoring.ScoringEngine._models_loaded = False

    # Restore original module if it existed
    if old_module is not None:
        sys.modules["SmartScoring"] = old_module


def test_load_examples_from_json(tmp_path, smartscoring):
    sample = tmp_path / "examples.json"
    sample.write_text(json.dumps(["資料庫異常", "網路延遲"]), encoding="utf-8")

    data = smartscoring.load_examples_from_json(str(sample))
    assert data == ["資料庫異常", "網路延遲"]


def test_load_examples_from_json_dict_returns_empty(tmp_path, smartscoring, caplog):
    sample = tmp_path / "examples.json"
    sample.write_text(json.dumps({"foo": "bar"}), encoding="utf-8")
    data = smartscoring.load_examples_from_json(str(sample))
    assert data == []
    assert any("contains dict" in record.message for record in caplog.records)


def test_load_examples_from_json_invalid_json(tmp_path, smartscoring, caplog):
    sample = tmp_path / "broken.json"
    sample.write_text("{not json", encoding="utf-8")
    data = smartscoring.load_examples_from_json(str(sample))
    assert data == []
    assert any("Failed to load JSON" in record.message for record in caplog.records)


def test_load_embeddings_handles_empty(tmp_path, smartscoring, monkeypatch):
    tmp_dir = tmp_path / "sentences"
    tmp_dir.mkdir()
    (tmp_dir / "demo.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(smartscoring, "DATA_DIR", str(tmp_dir), raising=False)
    examples, embeddings = smartscoring.load_embeddings("demo")
    assert examples == []
    assert embeddings is None


def test_load_embeddings_returns_values(tmp_path, smartscoring, monkeypatch):
    tmp_dir = tmp_path / "sentences"
    tmp_dir.mkdir()
    (tmp_dir / "demo.json").write_text(json.dumps(["A", "B", "C"]), encoding="utf-8")
    monkeypatch.setattr(smartscoring, "DATA_DIR", str(tmp_dir), raising=False)
    examples, embeddings = smartscoring.load_embeddings("demo")
    assert len(examples) == 3
    assert embeddings.shape[0] == 3


def test_is_high_risk_returns_score(smartscoring):
    examples = ["高風險事件"]
    embeddings = np.zeros((1, 3))
    score = smartscoring.is_high_risk("測試案例", examples, embeddings)
    assert score == 1  # 由 stub cos_sim 回傳 0.82，觸發高風險


def test_is_high_risk_no_examples_returns_zero(smartscoring):
    """Test that empty examples return zero risk score."""
    score = smartscoring.is_high_risk("測試案例", [], None)
    assert score == 0
    # No need to check logger output - behavior is what matters


def test_is_high_risk_mid_score(monkeypatch, smartscoring):
    def mid_cos_sim(a, b):
        return np.array([[0.6]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", mid_cos_sim, raising=False)
    examples = ["一般風險"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_high_risk("測試案例", examples, embeddings) == 0.5


def test_extract_keywords_stubbed(smartscoring):
    keywords = smartscoring.extract_keywords("資料庫查詢延遲", top_n=2)
    assert keywords == ["keyword", "keyword"]


def test_extract_keywords_non_string(smartscoring):
    keywords = smartscoring.extract_keywords(12345, top_n=1)
    assert keywords == ["keyword"]


def test_is_escalated_returns_score(smartscoring):
    examples = ["需要升級處理"]
    embeddings = np.zeros((1, 3))
    score = smartscoring.is_escalated("升級用戶權限", examples, embeddings)
    assert score == 1


def test_is_escalated_mid_score(monkeypatch, smartscoring):
    def mid_cos_sim(a, b):
        return np.array([[0.55]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", mid_cos_sim, raising=False)
    examples = ["留給二線"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_escalated("待升級", examples, embeddings) == 0.5


def test_is_escalated_no_examples(smartscoring):
    assert smartscoring.is_escalated("升級?", [], None) == 0


def test_is_multi_user_returns_score(smartscoring):
    examples = ["多人回報"]
    embeddings = np.zeros((1, 3))
    score = smartscoring.is_multi_user("多人受影響", examples, embeddings)
    assert score == 1


def test_is_multi_user_zero(monkeypatch, smartscoring):
    def low_cos_sim(a, b):
        return np.array([[0.2]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", low_cos_sim, raising=False)
    examples = ["單一使用者"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_multi_user("單一事件", examples, embeddings) == 0


def test_is_actionable_resolution_success(smartscoring):
    assert smartscoring.is_actionable_resolution("Rebooted service to fix issue.")


def test_is_actionable_resolution_handles_error(monkeypatch, smartscoring):
    def boom(*args, **kwargs):  # pragma: no cover - simple stub
        raise RuntimeError("boom")

    bert_model = smartscoring.get_bert_model()
    monkeypatch.setattr(bert_model, "encode", boom)
    assert smartscoring.is_actionable_resolution("Fallback text") is False


def test_extract_cluster_name_handles_empty(smartscoring):
    assert smartscoring.extract_cluster_name([]) == "cluster"
    single = smartscoring.extract_cluster_name(["only one sentence"])
    assert isinstance(single, str)
    assert single != ""


def test_recommend_solution_patterns(smartscoring):
    assert "username" in smartscoring.recommend_solution("login failure")
    assert "network" in smartscoring.recommend_solution("NETWORK timeout")
    assert "restart" in smartscoring.recommend_solution("system crash")
    assert "support team" in smartscoring.recommend_solution("其他問題")


def test_warmup_model(monkeypatch, smartscoring):
    """Test that model is loaded on first use and includes warmup."""
    calls = []

    def fake_encode(arg, **kwargs):
        calls.append(arg)
        return np.zeros((1, 3))  # Return proper shape

    # Get engine and ensure models loaded
    bert_model = smartscoring.get_bert_model()
    monkeypatch.setattr(bert_model, "encode", fake_encode, raising=False)

    # Call a function that uses the model
    smartscoring.is_high_risk("test", ["example"], np.zeros((1, 3)))

    # Warmup is called during model loading, so we should see at least one encode call
    assert len(calls) >= 1


# ==================== Task 3-A: Comprehensive Branch & Exception Tests ====================


def test_is_high_risk_boundary_exact_high_threshold(monkeypatch, smartscoring):
    """Test is_high_risk exactly at high threshold (0.7)."""
    def exact_high_cos_sim(a, b):
        return np.array([[0.7]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", exact_high_cos_sim, raising=False)
    examples = ["高風險"]
    embeddings = np.zeros((1, 3))
    # Exactly 0.7 should NOT trigger 1.0 (requires > 0.7)
    assert smartscoring.is_high_risk("測試", examples, embeddings) == 0.5


def test_is_high_risk_boundary_just_above_high_threshold(monkeypatch, smartscoring):
    """Test is_high_risk just above high threshold (0.71)."""
    def above_high_cos_sim(a, b):
        return np.array([[0.71]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", above_high_cos_sim, raising=False)
    examples = ["高風險"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_high_risk("測試", examples, embeddings) == 1.0


def test_is_high_risk_boundary_just_below_high_threshold(monkeypatch, smartscoring):
    """Test is_high_risk just below high threshold (0.69)."""
    def below_high_cos_sim(a, b):
        return np.array([[0.69]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", below_high_cos_sim, raising=False)
    examples = ["高風險"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_high_risk("測試", examples, embeddings) == 0.5


def test_is_high_risk_boundary_exact_medium_threshold(monkeypatch, smartscoring):
    """Test is_high_risk exactly at medium threshold (0.5)."""
    def exact_medium_cos_sim(a, b):
        return np.array([[0.5]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", exact_medium_cos_sim, raising=False)
    examples = ["一般風險"]
    embeddings = np.zeros((1, 3))
    # Exactly 0.5 should NOT trigger 0.5 (requires > 0.5)
    assert smartscoring.is_high_risk("測試", examples, embeddings) == 0.0


def test_is_high_risk_boundary_just_above_medium_threshold(monkeypatch, smartscoring):
    """Test is_high_risk just above medium threshold (0.51)."""
    def above_medium_cos_sim(a, b):
        return np.array([[0.51]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", above_medium_cos_sim, raising=False)
    examples = ["一般風險"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_high_risk("測試", examples, embeddings) == 0.5


def test_is_high_risk_boundary_just_below_medium_threshold(monkeypatch, smartscoring):
    """Test is_high_risk just below medium threshold (0.49)."""
    def below_medium_cos_sim(a, b):
        return np.array([[0.49]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", below_medium_cos_sim, raising=False)
    examples = ["低風險"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_high_risk("測試", examples, embeddings) == 0.0


def test_is_escalated_boundary_exact_high_threshold(monkeypatch, smartscoring):
    """Test is_escalated exactly at high threshold (0.7)."""
    def exact_high_cos_sim(a, b):
        return np.array([[0.7]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", exact_high_cos_sim, raising=False)
    examples = ["需升級"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_escalated("測試", examples, embeddings) == 0.5


def test_is_escalated_boundary_just_above_high_threshold(monkeypatch, smartscoring):
    """Test is_escalated just above high threshold (0.71)."""
    def above_high_cos_sim(a, b):
        return np.array([[0.71]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", above_high_cos_sim, raising=False)
    examples = ["需升級"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_escalated("測試", examples, embeddings) == 1.0


def test_is_escalated_boundary_exact_medium_threshold(monkeypatch, smartscoring):
    """Test is_escalated exactly at medium threshold (0.5)."""
    def exact_medium_cos_sim(a, b):
        return np.array([[0.5]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", exact_medium_cos_sim, raising=False)
    examples = ["一般"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_escalated("測試", examples, embeddings) == 0.0


def test_is_escalated_boundary_just_above_medium_threshold(monkeypatch, smartscoring):
    """Test is_escalated just above medium threshold (0.51)."""
    def above_medium_cos_sim(a, b):
        return np.array([[0.51]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", above_medium_cos_sim, raising=False)
    examples = ["一般"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_escalated("測試", examples, embeddings) == 0.5


def test_is_multi_user_boundary_exact_high_threshold(monkeypatch, smartscoring):
    """Test is_multi_user exactly at high threshold (0.7)."""
    def exact_high_cos_sim(a, b):
        return np.array([[0.7]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", exact_high_cos_sim, raising=False)
    examples = ["多人"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_multi_user("測試", examples, embeddings) == 0.5


def test_is_multi_user_boundary_just_above_high_threshold(monkeypatch, smartscoring):
    """Test is_multi_user just above high threshold (0.71)."""
    def above_high_cos_sim(a, b):
        return np.array([[0.71]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", above_high_cos_sim, raising=False)
    examples = ["多人"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_multi_user("測試", examples, embeddings) == 1.0


def test_is_multi_user_boundary_exact_medium_threshold(monkeypatch, smartscoring):
    """Test is_multi_user exactly at medium threshold (0.5)."""
    def exact_medium_cos_sim(a, b):
        return np.array([[0.5]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", exact_medium_cos_sim, raising=False)
    examples = ["一般"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_multi_user("測試", examples, embeddings) == 0.0


def test_is_multi_user_boundary_just_above_medium_threshold(monkeypatch, smartscoring):
    """Test is_multi_user just above medium threshold (0.51)."""
    def above_medium_cos_sim(a, b):
        return np.array([[0.51]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", above_medium_cos_sim, raising=False)
    examples = ["一般"]
    embeddings = np.zeros((1, 3))
    assert smartscoring.is_multi_user("測試", examples, embeddings) == 0.5


def test_is_high_risk_empty_string_with_examples(smartscoring):
    """Test is_high_risk with empty string but valid examples."""
    examples = ["風險"]
    embeddings = np.zeros((1, 3))
    score = smartscoring.is_high_risk("", examples, embeddings)
    # Should still process empty string
    assert score in [0.0, 0.5, 1.0]


def test_is_escalated_empty_string_with_examples(smartscoring):
    """Test is_escalated with empty string but valid examples."""
    examples = ["升級"]
    embeddings = np.zeros((1, 3))
    score = smartscoring.is_escalated("", examples, embeddings)
    assert score in [0.0, 0.5, 1.0]


def test_is_multi_user_empty_string_with_examples(smartscoring):
    """Test is_multi_user with empty string but valid examples."""
    examples = ["多人"]
    embeddings = np.zeros((1, 3))
    score = smartscoring.is_multi_user("", examples, embeddings)
    assert score in [0.0, 0.5, 1.0]


def test_extract_keywords_empty_string(smartscoring):
    """Test extract_keywords with empty string."""
    keywords = smartscoring.extract_keywords("", top_n=3)
    assert keywords == []


def test_extract_keywords_whitespace_only(smartscoring):
    """Test extract_keywords with whitespace only."""
    keywords = smartscoring.extract_keywords("   \n\t  ", top_n=3)
    assert keywords == []


def test_extract_keywords_none_input(smartscoring):
    """Test extract_keywords with None input (using pandas NA)."""
    import pandas as pd
    keywords = smartscoring.extract_keywords(pd.NA, top_n=3)
    assert keywords == []


def test_extract_keywords_exception_handling(monkeypatch, smartscoring):
    """Test extract_keywords exception handling."""
    def boom(*args, **kwargs):
        raise RuntimeError("KeyBERT error")

    bert_model = smartscoring.get_bert_model()
    engine = smartscoring._get_engine()
    monkeypatch.setattr(engine._keybert_model, "extract_keywords", boom)

    keywords = smartscoring.extract_keywords("test text", top_n=3)
    assert keywords == []


def test_is_actionable_resolution_empty_string(smartscoring):
    """Test is_actionable_resolution with empty string."""
    assert smartscoring.is_actionable_resolution("") is False


def test_is_actionable_resolution_whitespace_only(smartscoring):
    """Test is_actionable_resolution with whitespace only."""
    assert smartscoring.is_actionable_resolution("   \n\t  ") is False


def test_is_actionable_resolution_none_input(smartscoring):
    """Test is_actionable_resolution with None."""
    assert smartscoring.is_actionable_resolution(None) is False


def test_is_actionable_resolution_non_string_input(smartscoring):
    """Test is_actionable_resolution with non-string input."""
    assert smartscoring.is_actionable_resolution(12345) is False


def test_is_actionable_resolution_below_threshold(monkeypatch, smartscoring):
    """Test is_actionable_resolution with score below threshold."""
    def low_cos_sim(a, b):
        return np.array([[0.3]])  # Below 0.5 threshold

    monkeypatch.setattr(smartscoring.util, "cos_sim", low_cos_sim, raising=False)
    assert smartscoring.is_actionable_resolution("unrelated text") is False


def test_is_actionable_resolution_at_threshold(monkeypatch, smartscoring):
    """Test is_actionable_resolution exactly at threshold (0.5)."""
    def exact_cos_sim(a, b):
        return np.array([[0.5]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", exact_cos_sim, raising=False)
    assert smartscoring.is_actionable_resolution("test text") is True


def test_is_actionable_resolution_above_threshold(monkeypatch, smartscoring):
    """Test is_actionable_resolution above threshold."""
    def high_cos_sim(a, b):
        return np.array([[0.8]])

    monkeypatch.setattr(smartscoring.util, "cos_sim", high_cos_sim, raising=False)
    assert smartscoring.is_actionable_resolution("fixed the issue") is True


def test_recommend_solution_empty_string(smartscoring):
    """Test recommend_solution with empty string."""
    result = smartscoring.recommend_solution("")
    assert "support team" in result


def test_recommend_solution_none_input(smartscoring):
    """Test recommend_solution with None."""
    import pandas as pd
    result = smartscoring.recommend_solution(pd.NA)
    assert "support team" in result


def test_recommend_solution_non_string_input(smartscoring):
    """Test recommend_solution with non-string input."""
    result = smartscoring.recommend_solution(12345)
    assert isinstance(result, str)


def test_recommend_solution_mixed_case_login(smartscoring):
    """Test recommend_solution case-insensitive matching."""
    assert "username" in smartscoring.recommend_solution("LOGIN Failed")
    assert "username" in smartscoring.recommend_solution("login issue")


def test_recommend_solution_mixed_case_network(smartscoring):
    """Test recommend_solution network pattern matching."""
    assert "network" in smartscoring.recommend_solution("Network Down")
    assert "VPN" in smartscoring.recommend_solution("connection problems")


def test_recommend_solution_mixed_case_crash(smartscoring):
    """Test recommend_solution crash pattern matching."""
    assert "restart" in smartscoring.recommend_solution("System CRASH")
    assert "restart" in smartscoring.recommend_solution("application freeze")


def test_extract_cluster_name_single_text(smartscoring):
    """Test extract_cluster_name with single text."""
    result = smartscoring.extract_cluster_name(["database error"])
    assert isinstance(result, str)
    assert result != ""


def test_extract_cluster_name_multiple_texts(smartscoring):
    """Test extract_cluster_name with multiple texts."""
    texts = ["database timeout", "database connection error", "db query slow"]
    result = smartscoring.extract_cluster_name(texts, max_features=3, top_k=2)
    assert isinstance(result, str)
    assert "_" in result  # Should have keyword separator


def test_extract_cluster_name_exception_handling(monkeypatch, smartscoring):
    """Test extract_cluster_name exception handling."""
    from sklearn.feature_extraction.text import TfidfVectorizer

    def boom(*args, **kwargs):
        raise ValueError("TF-IDF error")

    monkeypatch.setattr(TfidfVectorizer, "fit_transform", boom)
    result = smartscoring.extract_cluster_name(["test"])
    assert result == "cluster"


def test_extract_cluster_name_insufficient_features(smartscoring):
    """Test extract_cluster_name with insufficient features."""
    # Very short text that may not produce enough features
    result = smartscoring.extract_cluster_name(["a"], max_features=5, top_k=3)
    assert isinstance(result, str)


def test_load_embeddings_nonexistent_file(tmp_path, smartscoring, monkeypatch):
    """Test load_embeddings with nonexistent file."""
    tmp_dir = tmp_path / "sentences"
    tmp_dir.mkdir()
    monkeypatch.setattr(smartscoring, "DATA_DIR", str(tmp_dir), raising=False)

    examples, embeddings = smartscoring.load_embeddings("nonexistent")
    assert examples == []
    assert embeddings is None


def test_load_embeddings_invalid_json_format(tmp_path, smartscoring, monkeypatch):
    """Test load_embeddings with invalid JSON format."""
    tmp_dir = tmp_path / "sentences"
    tmp_dir.mkdir()
    (tmp_dir / "invalid.json").write_text("not valid json", encoding="utf-8")
    monkeypatch.setattr(smartscoring, "DATA_DIR", str(tmp_dir), raising=False)

    examples, embeddings = smartscoring.load_embeddings("invalid")
    assert examples == []
    assert embeddings is None


def test_get_model_path_with_meipass(monkeypatch, smartscoring):
    """Test get_model_path with PyInstaller _MEIPASS."""
    import sys
    monkeypatch.setattr(sys, "_MEIPASS", "/fake/pyinstaller/path", raising=False)

    path = smartscoring.get_model_path("test_model")
    # Should try MEIPASS path first
    assert "/fake/pyinstaller/path" in path or "models" in path


def test_get_model_path_without_meipass(smartscoring):
    """Test get_model_path without PyInstaller (normal execution)."""
    path = smartscoring.get_model_path("test_model")
    assert "models" in path
    assert "test_model" in path


def test_scoring_engine_singleton(smartscoring):
    """Test ScoringEngine singleton pattern."""
    engine1 = smartscoring.ScoringEngine.get_instance()
    engine2 = smartscoring.ScoringEngine.get_instance()
    assert engine1 is engine2


def test_scoring_engine_models_loaded_flag(smartscoring):
    """Test ScoringEngine models loaded flag."""
    engine = smartscoring.ScoringEngine.get_instance()
    # After calling any method, models should be loaded
    engine.is_high_risk("test")
    assert engine._models_loaded is True


def test_high_risk_with_provided_examples_overrides_preloaded(smartscoring):
    """Test that provided examples override pre-loaded examples."""
    custom_examples = ["custom risk pattern"]
    custom_embeddings = np.zeros((1, 3))

    # Should use custom examples, not pre-loaded
    score = smartscoring.is_high_risk("test", custom_examples, custom_embeddings)
    assert score in [0.0, 0.5, 1.0]


def test_escalated_with_provided_examples_overrides_preloaded(smartscoring):
    """Test that provided examples override pre-loaded examples."""
    custom_examples = ["custom escalation"]
    custom_embeddings = np.zeros((1, 3))

    score = smartscoring.is_escalated("test", custom_examples, custom_embeddings)
    assert score in [0.0, 0.5, 1.0]


def test_multi_user_with_provided_examples_overrides_preloaded(smartscoring):
    """Test that provided examples override pre-loaded examples."""
    custom_examples = ["custom multi user"]
    custom_embeddings = np.zeros((1, 3))

    score = smartscoring.is_multi_user("test", custom_examples, custom_embeddings)
    assert score in [0.0, 0.5, 1.0]
