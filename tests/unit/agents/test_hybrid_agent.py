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
            values = texts if isinstance(texts, (list, tuple)) else [texts]
            vectors = []
            for value in values:
                text = str(value)
                vectors.append(
                    np.array([len(text), sum(ord(c) for c in text) % 7], dtype=float)
                )
            return np.vstack(vectors) if vectors else np.empty((0, 2), dtype=float)

    class _DummyCrossEncoder:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, pairs):
            size = len(pairs) if pairs else 0
            return np.linspace(0.9, 0.1, num=size, dtype=float) if size else np.array([], dtype=float)

    dummy_module.SentenceTransformer = _DummySentenceTransformer
    dummy_module.CrossEncoder = _DummyCrossEncoder

    sys.modules["sentence_transformers"] = dummy_module


_ensure_sentence_transformer_stub()


@pytest.fixture
def hybrid_agent(monkeypatch):
    from agents.hybridquery_agent import HybridQueryAgent
    monkeypatch.setattr("agents.hybridquery_agent.POWERAUTOMATE_URL", "http://example.com")
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )
    monkeypatch.setattr(
        "agents.hybridquery_agent.generate_with_ollama_fallback",
        lambda *args, **kwargs: "",
    )

    semantic_agent = SimpleNamespace(
        _search_knowledge_base=lambda prompt, kb_subset=None, top_k=None: pd.DataFrame(
            {"text": ["semantic result"], "opened": [pd.Timestamp("2025-01-01")]}),
    )

    sql_agent = SimpleNamespace(
        _split_user_question=lambda text, mode="default": ("df prompt", "analysis"),
        _build_prompt=lambda prompt, mode="default": "SQL prompt",
        _generate_pandas_filter=lambda prompt, df: "FilterMetadata[FilterMetadata['x'] > 0]",
        _extract_pandas_filter_code=lambda raw: raw,
        _run_pandas_filter=lambda df, code: pd.DataFrame({"x": [1], "opened": [pd.Timestamp("2025-01-01")]},),
        ask_ai_builder_summary_type=lambda query: "1",
    )

    agent = HybridQueryAgent(
        semantic_agent=semantic_agent,
        sql_agent=sql_agent,
        model="mock-model",
        db_path=":memory:",
    )

    # Avoid real database access
    agent.load_full_dataframe = lambda: pd.DataFrame(
        {
            "id": [1, 2],
            "text": ["alpha", "beta"],
            "opened": ["2025-01-01", "2025-01-02"],
        }
    )
    return agent


@pytest.mark.parametrize(
    "payload,expected",
    [
        ("[{'a': 1}]", "[{'a': 1}]"),
        ("no brackets", "no brackets"),
    ],
)
def test_extract_json_array(payload, expected):
    from agents.hybridquery_agent import HybridQueryAgent

    assert HybridQueryAgent.extract_json_array(payload) == expected


def test_plan_pipeline_ai_builder(monkeypatch, hybrid_agent):
    reply = "[{\"tool\": 1, \"prompt\": \"do sql\"}]"

    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=200, json=lambda: {"response": reply}
        ),
    )

    steps = hybrid_agent.plan_pipeline("query")
    assert isinstance(steps, list)
    assert steps[0]["tool"] == 1


def test_plan_pipeline_local_fallback(monkeypatch, hybrid_agent):
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )

    monkeypatch.setattr(
        "agents.hybridquery_agent.generate_with_ollama_fallback",
        lambda *args, **kwargs: '[{"tool": 2, "prompt": "use semantic"}]',
    )

    steps = hybrid_agent.plan_pipeline("query")
    assert steps[0]["tool"] == 2


def test_plan_pipeline_all_fail(monkeypatch, hybrid_agent):
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )

    steps = hybrid_agent.plan_pipeline("query")
    assert steps == [{"tool": 1, "prompt": "query"}]


@pytest.mark.parametrize(
    "value,expected",
    [
        ("plain", "plain"),
        (["a", "b"], "a\nb"),
        (pd.DataFrame({"col": [1]}), ("col", "1")),
        ({"k": 1}, ("k", "1")),
    ],
)
def test_summarize_pipeline_result(value, expected, hybrid_agent):
    result = hybrid_agent.summarize_pipeline_result(value)
    if isinstance(expected, tuple):
        for fragment in expected:
            assert fragment in result
    else:
        assert expected in result


def test_summarize_with_ai_builder_success(monkeypatch, hybrid_agent):
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=200, json=lambda: {"response": "summary"}
        ),
    )
    assert hybrid_agent.summarize_with_ai_builder("input") == "summary"


def test_summarize_with_ai_builder_fallback(monkeypatch, hybrid_agent):
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )
    monkeypatch.setattr(
        "agents.hybridquery_agent.generate_with_ollama_fallback",
        lambda *args, **kwargs: "local summary",
    )
    assert hybrid_agent.summarize_with_ai_builder("input") == "local summary"


def test_summarize_with_ai_builder_all_fail(monkeypatch, hybrid_agent):
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )
    assert hybrid_agent.summarize_with_ai_builder("fallback text") == "fallback text"


def test_decompose_query_to_steps_success(monkeypatch, hybrid_agent):
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=200, json=lambda: {"response": '["step1", "step2"]'}
        ),
    )
    steps = hybrid_agent.decompose_query_to_steps("query")
    assert steps == ["step1", "step2"]


def test_decompose_query_to_steps_fallback(monkeypatch, hybrid_agent):
    monkeypatch.setattr(
        "agents.hybridquery_agent.requests.post",
        lambda *args, **kwargs: SimpleNamespace(status_code=500, json=lambda: {}),
    )
    steps = hybrid_agent.decompose_query_to_steps("query")
    assert steps == ["query"]


def test_handle_executes_sql_pipeline(monkeypatch, hybrid_agent):
    monkeypatch.setattr(hybrid_agent, "plan_pipeline", lambda step: [{"tool": 1, "prompt": step}])
    result = hybrid_agent.handle("Find incidents")
    assert "查詢完成" in result


def test_handle_semantic_fallback(monkeypatch, hybrid_agent):
    hybrid_agent.sql_agent._run_pandas_filter = lambda df, code: pd.DataFrame()
    monkeypatch.setattr(hybrid_agent, "plan_pipeline", lambda step: [{"tool": 1, "prompt": step}])
    result = hybrid_agent.handle("semantic path")
    assert "查詢完成" in result


def test_handle_summary_type_two(monkeypatch, hybrid_agent):
    hybrid_agent.sql_agent.ask_ai_builder_summary_type = lambda query: "2"
    monkeypatch.setattr(hybrid_agent, "plan_pipeline", lambda step: [{"tool": 1, "prompt": step}])
    monkeypatch.setattr(
        hybrid_agent,
        "summarize_with_ai_builder",
        lambda text: "ai builder summary",
    )
    result = hybrid_agent.handle("needs summary")
    assert result == "ai builder summary"


def test_handle_semantic_tool(monkeypatch, hybrid_agent):
    monkeypatch.setattr(hybrid_agent, "plan_pipeline", lambda step: [{"tool": 2, "prompt": step}])
    result = hybrid_agent.handle("use semantic")
    assert "查詢完成" in result


def test_handle_all_steps_fail(monkeypatch, hybrid_agent):
    hybrid_agent.sql_agent._run_pandas_filter = lambda df, code: pd.DataFrame()
    hybrid_agent.semantic_agent._search_knowledge_base = lambda *args, **kwargs: pd.DataFrame()
    monkeypatch.setattr(hybrid_agent, "plan_pipeline", lambda step: [{"tool": 2, "prompt": step}])
    result = hybrid_agent.handle("no results")
    assert "查無資料" in result
