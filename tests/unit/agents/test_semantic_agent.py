from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest


def _ensure_sentence_transformer_stub():
    import sys
    from types import ModuleType

    if "sentence_transformers" in sys.modules:
        return

    dummy_module = ModuleType("sentence_transformers")

    class _DummySentenceTransformer:
        def __init__(self, *args, **kwargs):
            pass

        def encode(self, texts):
            vectors = []
            for value in texts:
                text = str(value)
                vectors.append(
                    np.array([len(text), sum(ord(c) for c in text) % 10], dtype=float)
                )
            return np.vstack(vectors)

    class _DummyCrossEncoder:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, pairs):
            return np.linspace(0.9, 0.1, num=len(pairs), dtype=float)

    dummy_module.SentenceTransformer = _DummySentenceTransformer
    dummy_module.CrossEncoder = _DummyCrossEncoder
    sys.modules["sentence_transformers"] = dummy_module


_ensure_sentence_transformer_stub()


@pytest.fixture
def semantic_agent(monkeypatch):
    """Provide a light-weight SemanticAgent with mocked dependencies."""
    from agents import semantic_agent as sa

    # Patch CrossEncoder to avoid loading large models
    cross_encoder_mock = SimpleNamespace(
        predict=lambda pairs: np.linspace(0.9, 0.1, num=len(pairs), dtype=float)
        if pairs
        else np.array([], dtype=float)
    )
    monkeypatch.setattr(sa, "CrossEncoder", lambda *args, **kwargs: cross_encoder_mock)

    # Mock embeddings
    def encode(values):
        vectors = []
        for value in values:
            text = str(value)
            vectors.append(
                np.array([len(text), sum(ord(c) for c in text) % 10], dtype=float)
            )
        return np.vstack(vectors)

    kb_model = SimpleNamespace(encode=encode)

    # Build deterministic FAISS mapping
    ids = ["INC001", "INC002", "INC003"]
    hashed_ids = [sa.id_to_int64(uid) for uid in ids]
    kb_texts = [f"Knowledge entry {uid}" for uid in ids]
    faiss_id_to_text = dict(zip(hashed_ids, kb_texts))

    def fake_search(query_vec, top_k):
        distances = np.array([[0.1, 0.2, 0.3]], dtype=float)
        indices = np.array([hashed_ids], dtype=np.int64)
        return distances, indices

    kb_index = SimpleNamespace(search=fake_search)

    agent = sa.SemanticAgent(
        model="mock-model",
        kb_model=kb_model,
        kb_index=kb_index,
        kb_texts=kb_texts,
        metadata=[{"id": uid} for uid in ids],
        faiss_id_to_text=faiss_id_to_text,
    )

    # Replace cross encoder with our deterministic mock
    agent.cross_encoder = cross_encoder_mock
    return agent


@pytest.mark.parametrize(
    "responses,expected",
    [
        (["primary"], "primary"),
        ([None, "fallback"], "fallback"),
        ([None, None], None),
    ],
)
def test_run_with_fallback_behaviour(
    semantic_agent, monkeypatch, responses, expected
):
    sequence = iter(responses)

    def fake_call(prompt, model_override=None):
        return next(sequence, None)

    monkeypatch.setattr(semantic_agent, "_call_ollama_generate", fake_call)
    result = semantic_agent._run_with_fallback("prompt")
    assert result == expected


@pytest.mark.parametrize(
    "response_text,expected",
    [
        ("A\nB\n", ["A", "B"]),
        ("", []),
        (None, ["x", "y"]),
        ("irrelevant\n", ["irrelevant"]),
    ],
)
def test_filter_irrelevant_variants(
    semantic_agent, monkeypatch, response_text, expected
):
    group = ["x", "y"]

    if response_text is None:
        def fake_post(*args, **kwargs):
            raise RuntimeError("boom")
    else:
        fake_post = lambda *args, **kwargs: SimpleNamespace(
            status_code=200,
            json=lambda: {"response": response_text},
        )

    monkeypatch.setattr("agents.semantic_agent.requests.post", fake_post)
    result = semantic_agent._filter_irrelevant(group, "question")
    assert result == expected


def test_summarize_retrieved_kb_empty(semantic_agent):
    assert semantic_agent._summarize_retrieved_kb([], "user") == ""


def test_summarize_retrieved_kb_single_chunk_http_success(semantic_agent, monkeypatch):
    monkeypatch.setattr(
        "agents.semantic_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=200,
            json=lambda: {"response": "summary"},
        ),
    )
    monkeypatch.setattr(
        semantic_agent, "_filter_irrelevant", lambda group, user: group
    )
    assert (
        semantic_agent._summarize_retrieved_kb(["entry one"], "user query")
        == "summary"
    )


def test_summarize_retrieved_kb_fallback(semantic_agent, monkeypatch):
    monkeypatch.setattr(
        "agents.semantic_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )
    monkeypatch.setattr(
        semantic_agent, "_filter_irrelevant", lambda group, user: group
    )
    monkeypatch.setattr(
        semantic_agent, "_run_with_fallback", lambda prompt: "fallback summary"
    )
    result = semantic_agent._summarize_retrieved_kb(["text A"], "user")
    assert result == "fallback summary"


def test_summarize_retrieved_kb_recursive_merge(semantic_agent, monkeypatch):
    monkeypatch.setattr(
        "agents.semantic_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )
    monkeypatch.setattr(
        semantic_agent, "_filter_irrelevant", lambda group, user: group
    )

    captured = {}

    def fake_recursive(summaries, token_limit, prompt_reserve):
        captured["called_with"] = summaries
        return "merged"

    monkeypatch.setattr(semantic_agent, "_recursive_merge", fake_recursive)
    monkeypatch.setattr(
        semantic_agent, "_run_with_fallback", lambda prompt: "chunk summary"
    )

    large_entries = ["entry" * 800 for _ in range(10)]
    result = semantic_agent._summarize_retrieved_kb(large_entries, "user")
    assert result == "merged"
    assert captured["called_with"].count("chunk summary") >= 2


@pytest.mark.parametrize(
    "reply,expected",
    [("30", 30), ("40", 40), ("50", 50)],
)
def test_determine_top_k_powerautomate_values(
    semantic_agent, monkeypatch, reply, expected
):
    monkeypatch.setattr(
        "agents.semantic_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=200, json=lambda: {"response": reply}
        ),
    )
    result = semantic_agent._determine_top_k("question")
    assert result == expected


def test_determine_top_k_fallback_model_success(semantic_agent, monkeypatch):
    monkeypatch.setattr(
        "agents.semantic_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=200, json=lambda: {"response": "invalid"}),
    )

    responses = iter([None, "50"])

    def fake_call(prompt, model_override=None):
        return next(responses, None)

    monkeypatch.setattr(semantic_agent, "_call_ollama_generate", fake_call)
    result = semantic_agent._determine_top_k("needs summary", fallback=35)
    assert result == 50


def test_determine_top_k_all_failures_use_fallback(semantic_agent, monkeypatch):
    monkeypatch.setattr(
        "agents.semantic_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )
    monkeypatch.setattr(semantic_agent, "_call_ollama_generate", lambda *args, **kwargs: None)
    assert semantic_agent._determine_top_k("whatever", fallback=42) == 42


def test_search_subset_dataframe(semantic_agent, monkeypatch):
    df = pd.DataFrame(
        {
            "text": ["alpha incident", "beta outage", "gamma failure"],
            "extra": [1, 2, 3],
        }
    )
    semantic_agent.cross_encoder.predict = lambda pairs: np.array([0.8, 0.2, 0.6])
    result = semantic_agent._search_knowledge_base(
        "find alpha", kb_subset=df, top_k=2
    )
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 2
    assert set(result["extra"]) == {2, 3}


def test_search_subset_uses_dynamic_top_k(semantic_agent, monkeypatch):
    df = pd.DataFrame({"text": ["one", "two"], "value": [10, 20]})
    semantic_agent.cross_encoder.predict = lambda pairs: np.array([0.4, 0.6])
    monkeypatch.setattr(semantic_agent, "_determine_top_k", lambda query: 1)
    result = semantic_agent._search_knowledge_base("query", kb_subset=df)
    assert len(result) == 1
    assert result.iloc[0]["value"] == 10


def test_search_full_knowledge_base(semantic_agent, monkeypatch):
    rows = {
        "INC001": {"id": "INC001", "text": "alpha"},
        "INC002": {"id": "INC002", "text": "beta"},
        "INC003": {"id": "INC003", "text": "gamma"},
    }

    class DummyCursor:
        def __init__(self):
            self.current_id = None
            self.description = [("id",), ("text",)]

        def execute(self, query, params):
            self.current_id = params[0]

        def fetchone(self):
            row = rows.get(self.current_id)
            if row:
                return (row["id"], row["text"])
            return None

    class DummyConnection:
        def cursor(self):
            return DummyCursor()

        def close(self):
            pass

    monkeypatch.setattr("agents.semantic_agent.sqlite3.connect", lambda _: DummyConnection())
    semantic_agent.cross_encoder.predict = lambda pairs: np.array([0.4, 0.8, 0.2])
    monkeypatch.setattr(semantic_agent, "_determine_top_k", lambda query: 2)
    result = semantic_agent._search_knowledge_base("query")
    assert len(result) == 2
    assert result[0]["real_id"] in rows
    assert result[0]["row"]["id"] in rows


def test_search_without_kb_returns_empty(monkeypatch):
    from agents.semantic_agent import SemanticAgent

    # Mock FAISSRepository to prevent actual KB loading
    class MockRepo:
        def load_resources(self):
            return None, None, None
        def get_metadata(self):
            return []
        def get_faiss_id_map(self):
            return {}

    monkeypatch.setattr("agents.semantic_agent.FAISSRepository", MockRepo)

    agent = SemanticAgent(
        model="mock",
        kb_model=None,
        kb_index=None,
        kb_texts=None,
        metadata=[],
        faiss_id_to_text={},
    )
    assert agent._search_knowledge_base("query") == []


def test_handle_returns_summary(monkeypatch, semantic_agent):
    semantic_agent._search_knowledge_base = lambda query, kb_subset=None, top_k=None: [
        {"text": "Incident text", "real_id": "INC001", "row": {"id": "INC001", "text": "incident"}}
    ]
    semantic_agent._summarize_retrieved_kb = lambda retrieved, user_query: "Summary"
    response = semantic_agent.handle("user issue")
    assert response.startswith("[Semantic Agent 回覆]")
    assert "Summary" in response
