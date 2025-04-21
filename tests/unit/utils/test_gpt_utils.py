import asyncio
import json
import sys
import types

import numpy as np
import pytest

import gpt_utils


@pytest.fixture(autouse=True)
def _reset_caches(tmp_path, monkeypatch):
    """Isolate semantic cache files for each test."""
    monkeypatch.setattr(gpt_utils, "semantic_cache_resolution", [], raising=False)
    monkeypatch.setattr(gpt_utils, "semantic_cache_summary", [], raising=False)
    monkeypatch.setattr(gpt_utils, "CACHE_DIR", str(tmp_path), raising=False)
    monkeypatch.setattr(
        gpt_utils,
        "CACHE_FILE_RESOLUTION",
        str(tmp_path / "resolution_cache.json"),
        raising=False,
    )
    monkeypatch.setattr(
        gpt_utils,
        "CACHE_FILE_SUMMARY",
        str(tmp_path / "summary_cache.json"),
        raising=False,
    )
    return tmp_path


def test_call_ollama_model_async_success(monkeypatch):
    """確保呼叫 Ollama 成功時會回傳去除空白的內容。"""

    def fake_generate_text(prompt, model):
        return "  測試回應  "

    monkeypatch.setattr(gpt_utils, "local_ollama_generate_text", fake_generate_text, raising=False)

    result = asyncio.run(gpt_utils.call_ollama_model_async("prompt", model="fake-model"))
    assert result == "測試回應"


def test_call_ollama_model_async_failure(monkeypatch):
    """失敗時應轉換成 RuntimeError，方便上層 fallback。"""
    from utils.ollama_client import OllamaRequestError

    def fake_generate_text(prompt, model):
        raise OllamaRequestError("boom")

    monkeypatch.setattr(gpt_utils, "local_ollama_generate_text", fake_generate_text, raising=False)

    with pytest.raises(RuntimeError):
        asyncio.run(gpt_utils.call_ollama_model_async("prompt", model="fake-model"))


def test_generate_with_ollama_fallback_prefers_cloud(monkeypatch):
    monkeypatch.setattr(
        gpt_utils.ollama_cloud_client,
        "generate_text",
        lambda *args, **kwargs: "cloud-response",
    )
    monkeypatch.setattr(
        gpt_utils,
        "local_ollama_generate_text",
        lambda *args, **kwargs: "local-response",
        raising=False,
    )

    result = gpt_utils.generate_with_ollama_fallback("prompt")
    assert result == "cloud-response"


def test_generate_with_ollama_fallback_uses_local_on_failure(monkeypatch):
    def raise_cloud(*args, **kwargs):
        raise gpt_utils.CloudOllamaRequestError("boom")

    monkeypatch.setattr(
        gpt_utils.ollama_cloud_client,
        "generate_text",
        raise_cloud,
    )
    monkeypatch.setattr(
        gpt_utils,
        "local_ollama_generate_text",
        lambda *args, **kwargs: "local",
        raising=False,
    )

    assert gpt_utils.generate_with_ollama_fallback("prompt") == "local"


def test_chat_with_ollama_fallback(monkeypatch):
    def raise_cloud(*args, **kwargs):
        raise gpt_utils.CloudOllamaConfigurationError("missing")

    monkeypatch.setattr(
        gpt_utils.ollama_cloud_client,
        "chat",
        raise_cloud,
    )

    def fake_local(messages, model=None):
        return {"message": {"content": "local-chat"}}

    monkeypatch.setattr(
        gpt_utils,
        "local_ollama_chat",
        fake_local,
        raising=False,
    )

    assert gpt_utils.chat_with_ollama_fallback([{"role": "user", "content": "hi"}]) == "local-chat"


def test_add_and_find_semantic_cache(tmp_path, monkeypatch):
    """快取新增後應可命中，且會寫入指定檔案。"""

    def fake_encode(text):
        return np.array([0.1, 0.2], dtype=float)

    monkeypatch.setattr(gpt_utils.embedding_model, "encode", fake_encode)

    gpt_utils.add_to_semantic_cache("示範內容", "示範回應", kind="resolution")
    assert gpt_utils.semantic_cache_resolution
    assert (tmp_path / "resolution_cache.json").exists()

    hit = gpt_utils.find_semantic_cache("示範內容", kind="resolution", source_id="unit")
    assert hit == "示範回應"


def test_analyze_with_ai_builder_then_fallback(monkeypatch):
    """模擬 Power Automate 失敗後 fallback 至本地模型。"""

    class MockResponse:
        async def __aenter__(self):
            raise RuntimeError("PA down")

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def text(self):
            return json.dumps({})

    class MockSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            return MockResponse()

    monkeypatch.setattr(gpt_utils.aiohttp, "ClientSession", MockSession)
    monkeypatch.setattr(gpt_utils, "POWERAUTOMATEANALYSIS_URL", "http://fake.api")

    async def fake_resolution(text, model=None, source_id=""):
        return "Fallback 解法"

    async def fake_summary(text, model=None, source_id=""):
        return "Fallback 摘要"

    monkeypatch.setattr(
        gpt_utils, "extract_resolution_suggestion", fake_resolution, raising=False
    )
    monkeypatch.setattr(
        gpt_utils, "extract_problem_with_custom_prompt", fake_summary, raising=False
    )

    suggestion, summary = asyncio.run(
        gpt_utils.analyze_with_ai_builder_then_fallback("描述 A", "描述 B", "T#1")
    )
    assert suggestion == "Fallback 解法"
    assert summary == "Fallback 摘要"


def test_analyze_with_ai_builder_invalid_json(monkeypatch):
    class MockResponse:
        def __init__(self, status, text):
            self.status = status
            self._text = text

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def text(self):
            return self._text

    class MockSession:
        def __init__(self, responses):
            self._responses = responses

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            return self._responses.pop(0)

    responses = [
        MockResponse(200, "{not json"),
        MockResponse(500, "{}"),
    ]

    monkeypatch.setattr(
        gpt_utils.aiohttp,
        "ClientSession",
        lambda: MockSession(responses),
    )
    monkeypatch.setattr(gpt_utils, "POWERAUTOMATEANALYSIS_URL", "http://fake.api")

    async def fake_resolution(text, model=None, source_id=""):
        return "解法"

    async def fake_summary(text, model=None, source_id=""):
        return "摘要"

    monkeypatch.setattr(gpt_utils, "extract_resolution_suggestion", fake_resolution, raising=False)
    monkeypatch.setattr(gpt_utils, "extract_problem_with_custom_prompt", fake_summary, raising=False)

    result = asyncio.run(gpt_utils.analyze_with_ai_builder_then_fallback("A", "B", "CASE"))
    assert result == ("解法", "摘要")


def test_analyze_with_ai_builder_incomplete_payload(monkeypatch):
    class MockResponse:
        def __init__(self, payloads):
            self.payloads = payloads
            self.status = 200

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def text(self):
            return json.dumps(self.payloads.pop(0))

    class MockSession:
        def __init__(self, payloads):
            self.payloads = payloads

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            return MockResponse(self.payloads)

    payloads = [
        {"solution": "", "problem": ""},
    ]

    monkeypatch.setattr(gpt_utils.aiohttp, "ClientSession", lambda: MockSession(payloads))
    monkeypatch.setattr(gpt_utils, "POWERAUTOMATEANALYSIS_URL", "http://fake.api")

    async def boom(*args, **kwargs):
        raise RuntimeError("fallback fail")

    monkeypatch.setattr(gpt_utils, "extract_resolution_suggestion", boom, raising=False)
    monkeypatch.setattr(gpt_utils, "extract_problem_with_custom_prompt", boom, raising=False)
    result = asyncio.run(gpt_utils.analyze_with_ai_builder_then_fallback("A", "B", "CASE2"))
    assert result == ("（AI 擷取失敗）", "（AI 擷取失敗）")


def test_extract_resolution_suggestion_cache_hit(monkeypatch):
    """命中快取時不應呼叫 Ollama。"""

    async def fail_call(*args, **kwargs):
        raise AssertionError("應該直接命中快取，不會呼叫模型")

    monkeypatch.setattr(gpt_utils, "call_ollama_model_async", fail_call)

    gpt_utils.add_to_semantic_cache("伺服器異常", "快取建議", kind="resolution")

    result = asyncio.run(
        gpt_utils.extract_resolution_suggestion("  伺服器異常  ", model="fake", source_id="cache")
    )
    assert result == "快取建議"


def test_extract_resolution_suggestion_new_entry(monkeypatch):
    """未命中時應呼叫 Ollama 並寫入快取。"""

    async def fake_call(prompt, model):
        return "最新建議"

    monkeypatch.setattr(gpt_utils, "call_ollama_model_async", fake_call)
    async def instant_sleep(*args, **kwargs):
        return None
    monkeypatch.setattr(gpt_utils.asyncio, "sleep", instant_sleep)

    result = asyncio.run(
        gpt_utils.extract_resolution_suggestion("重新啟動服務", model="fake", source_id="new")
    )
    assert result == "最新建議"
    assert any(item["response"] == "最新建議" for item in gpt_utils.semantic_cache_resolution)


def test_extract_resolution_suggestion_retries_then_fail(monkeypatch):
    """連續失敗後應回傳擷取失敗訊息。"""

    async def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(gpt_utils, "call_ollama_model_async", boom)
    monkeypatch.setattr(gpt_utils, "add_to_semantic_cache", lambda *args, **kwargs: None)

    async def instant_sleep(*args, **kwargs):
        return None

    monkeypatch.setattr(gpt_utils.asyncio, "sleep", instant_sleep)

    result = asyncio.run(
        gpt_utils.extract_resolution_suggestion("記錄損毀", model="fake", source_id="retry")
    )
    assert "擷取失敗" in result


def test_extract_problem_with_custom_prompt_from_cache(monkeypatch):
    """摘要命中快取路徑。"""

    async def boom(*args, **kwargs):
        raise AssertionError("cache hit 應不中斷")

    monkeypatch.setattr(gpt_utils, "call_ollama_model_async", boom)
    gpt_utils.add_to_semantic_cache("系統登入失敗", "快取摘要", kind="summary")

    result = asyncio.run(
        gpt_utils.extract_problem_with_custom_prompt("系統登入失敗", model="fake", source_id="summary")
    )
    assert result == "快取摘要"


def test_extract_problem_with_custom_prompt_retry(monkeypatch):
    """摘要路徑失敗後應重試直至返回預設錯誤訊息。"""

    async def boom(*args, **kwargs):
        raise RuntimeError("nope")

    monkeypatch.setattr(gpt_utils, "call_ollama_model_async", boom)
    monkeypatch.setattr(gpt_utils, "add_to_semantic_cache", lambda *args, **kwargs: None)

    async def instant_sleep(*args, **kwargs):
        return None

    monkeypatch.setattr(gpt_utils.asyncio, "sleep", instant_sleep)

    result = asyncio.run(
        gpt_utils.extract_problem_with_custom_prompt("批次失敗", model="fake", source_id="summary")
    )
    assert "擷取失敗" in result


def test_analyze_with_ai_builder_power_automate_success(monkeypatch):
    """模擬 Power Automate 成功回傳。"""

    class MockResponse:
        def __init__(self, payload, status=200):
            self._payload = payload
            self.status = status

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def text(self):
            return json.dumps(self._payload)

    class MockSession:
        def __init__(self, response):
            self._response = response

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            return self._response

    response = MockResponse({"solution": "PA 解法", "problem": "PA 摘要"})
    monkeypatch.setattr(gpt_utils.aiohttp, "ClientSession", lambda: MockSession(response))
    monkeypatch.setattr(gpt_utils, "POWERAUTOMATEANALYSIS_URL", "http://fake.api")
    monkeypatch.setattr(gpt_utils, "get_gpt_prompt_and_model", lambda task: ("prompt", "model"))

    solution, summary = asyncio.run(
        gpt_utils.analyze_with_ai_builder_then_fallback("描述 A", "描述 B", "T#2")
    )
    assert solution == "PA 解法"
    assert summary == "PA 摘要"


def test_analyze_with_ai_builder_empty_input():
    """空字串應直接回傳預設訊息。"""
    suggestion, summary = asyncio.run(
        gpt_utils.analyze_with_ai_builder_then_fallback("", "", "empty")
    )
    assert suggestion == "（無原始描述）"
    assert summary == "（無原始描述）"


def test_print_cache_report(capsys, monkeypatch):
    """快取報告應顯示命中統計。"""
    monkeypatch.setattr(gpt_utils, "cache_hit_count_resolution", 3, raising=False)
    monkeypatch.setattr(gpt_utils, "cache_total_queries_resolution", 5, raising=False)
    monkeypatch.setattr(gpt_utils, "cache_hit_count_summary", 1, raising=False)
    monkeypatch.setattr(gpt_utils, "cache_total_queries_summary", 2, raising=False)

    gpt_utils.print_cache_report()
    out = capsys.readouterr().out
    assert "快取命中" in out
    assert "Resolution 快取命中 3 / 5" in out


def test_print_cache_report_zero(capsys, monkeypatch):
    """零次查詢時仍要打印提示。"""
    monkeypatch.setattr(gpt_utils, "cache_hit_count_resolution", 0, raising=False)
    monkeypatch.setattr(gpt_utils, "cache_total_queries_resolution", 0, raising=False)
    monkeypatch.setattr(gpt_utils, "cache_hit_count_summary", 0, raising=False)
    monkeypatch.setattr(gpt_utils, "cache_total_queries_summary", 0, raising=False)

    gpt_utils.print_cache_report()
    out = capsys.readouterr().out
    assert "未執行任何語意快取查詢" in out


def test_get_is_actionable_resolution_success(monkeypatch):
    original = sys.modules.get("SmartScoring")
    module = types.ModuleType("SmartScoring")
    module.is_actionable_resolution = lambda text: True
    module.__spec__ = types.SimpleNamespace()
    monkeypatch.setitem(sys.modules, "SmartScoring", module)
    monkeypatch.setattr(gpt_utils, "_cached_is_actionable_resolution", None)
    scorer = gpt_utils._get_is_actionable_resolution()
    assert scorer("demo") is True
    assert gpt_utils._get_is_actionable_resolution() is scorer
    if original is not None:
        sys.modules["SmartScoring"] = original


def test_get_is_actionable_resolution_missing_module(monkeypatch):
    """Test fallback when SmartScoring module is unavailable."""
    # Reset cache
    monkeypatch.setattr(gpt_utils, "_cached_is_actionable_resolution", None, raising=False)

    # Mock the import to raise ImportError
    import builtins
    original_import = builtins.__import__

    def mock_import(name, *args, **kwargs):
        if name == "SmartScoring":
            raise ImportError("SmartScoring not available")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", mock_import)

    # Get the scorer - should return fallback function
    scorer = gpt_utils._get_is_actionable_resolution()

    # Fallback function should always return False
    assert scorer("any") is False


def test_find_semantic_cache_invalid_kind():
    with pytest.raises(ValueError):
        gpt_utils.find_semantic_cache("text", kind="invalid")


def test_add_to_semantic_cache_invalid_kind():
    with pytest.raises(ValueError):
        gpt_utils.add_to_semantic_cache("text", "resp", kind="invalid")


def test_find_semantic_cache_encode_error(monkeypatch):
    def broken_encode(text):
        raise RuntimeError("boom")

    monkeypatch.setattr(gpt_utils.embedding_model, "encode", broken_encode, raising=False)
    gpt_utils.semantic_cache_summary.clear()
    assert gpt_utils.find_semantic_cache("text", kind="summary") is None


def test_find_semantic_cache_semantic_hit(monkeypatch):
    gpt_utils.semantic_cache_summary.clear()
    gpt_utils.semantic_cache_summary.append(
        {
            "hash": "other",
            "input": "previous",
            "embedding": [0.0, 1.0],
            "response": "semantic result",
            "createdAt": "now",
        }
    )

    def fake_encode(text):
        return np.array([0.0, 1.0], dtype=np.float32)

    monkeypatch.setattr(gpt_utils.embedding_model, "encode", fake_encode, raising=False)
    monkeypatch.setattr(gpt_utils.util, "cos_sim", lambda a, b: np.array([[0.95]]), raising=False)
    assert gpt_utils.find_semantic_cache("new text", kind="summary", source_id="case") == "semantic result"


def test_find_semantic_cache_skips_failure(monkeypatch):
    gpt_utils.semantic_cache_resolution.clear()
    gpt_utils.semantic_cache_resolution.append(
        {
            "hash": gpt_utils.make_hash("text"),
            "input": "text",
            "embedding": [0.0],
            "response": "（AI 擷取失敗）",
            "createdAt": "now",
        }
    )
    assert gpt_utils.find_semantic_cache("text", kind="resolution") is None


def test_add_to_semantic_cache_eviction(monkeypatch, tmp_path):
    monkeypatch.setattr(gpt_utils, "MAX_CACHE_SIZE", 1, raising=False)
    gpt_utils.semantic_cache_summary.clear()
    cache_file = tmp_path / "summary_cache.json"
    monkeypatch.setattr(gpt_utils, "CACHE_FILE_SUMMARY", str(cache_file), raising=False)
    gpt_utils.semantic_cache_summary.append(
        {
            "hash": "old",
            "input": "old",
            "embedding": [0.0],
            "response": "old",
            "createdAt": "old",
        }
    )
    gpt_utils.add_to_semantic_cache("new", "resp", kind="summary")
    assert len(gpt_utils.semantic_cache_summary) == 1
    assert gpt_utils.semantic_cache_summary[0]["input"] == "new"


def test_get_gpt_prompt_and_model_success(tmp_path, monkeypatch):
    gpt_dir = tmp_path / "gpt_data"
    gpt_dir.mkdir()
    prompt_file = gpt_dir / "gpt_prompt_map.json"
    prompt_file.write_text(
        json.dumps(
            {
                "solution": {"prompt": "use plan", "model": "cloud-model"},
                "ai_summary": {"prompt": "", "model": ""},
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)
    prompt, model = gpt_utils.get_gpt_prompt_and_model("solution")
    assert prompt == "use plan"
    assert model == "cloud-model"

    prompt, model = gpt_utils.get_gpt_prompt_and_model("ai_summary")
    assert prompt == ""
    assert model == ""

    prompt, model = gpt_utils.get_gpt_prompt_and_model("unknown_task")
    assert prompt == ""
    assert model == ""

    # Remove map file to trigger default fallback
    prompt_file.unlink()
    prompt, model = gpt_utils.get_gpt_prompt_and_model("solution")
    assert model == gpt_utils.DEFAULT_MODEL_SOLUTION


def test_clean_text_and_make_hash():
    dirty = "abc\x00\x1fxyz"
    assert gpt_utils.clean_text(dirty) == "abcxyz"
    assert gpt_utils.make_hash("abc") == gpt_utils.make_hash("abc")
