import asyncio
import json
from types import SimpleNamespace

import pytest

import gpt_utils
from utils import ai_utils


@pytest.fixture(autouse=True)
def isolate_cache(tmp_path, monkeypatch):
    """使用暫存目錄避免污染實際快取."""
    res_file = tmp_path / "resolution_cache.json"
    sum_file = tmp_path / "summary_cache.json"
    monkeypatch.setattr(gpt_utils, "CACHE_FILE_RESOLUTION", str(res_file))
    monkeypatch.setattr(gpt_utils, "CACHE_FILE_SUMMARY", str(sum_file))
    monkeypatch.setattr(gpt_utils, "semantic_cache_resolution", [])
    monkeypatch.setattr(gpt_utils, "semantic_cache_summary", [])
    yield SimpleNamespace(resolution=res_file, summary=sum_file)


def test_preprocess_text_removes_control_chars():
    dirty = "Hello\x00World\n"
    assert ai_utils.preprocess_text(dirty) == "HelloWorld"


def test_semantic_cache_lookup_hit(monkeypatch):
    text = "教室的網路還是會斷線"
    hashed = gpt_utils.make_hash(text)
    entry = {"hash": hashed, "embedding": [[0.1]], "response": "重啟交換器"}
    monkeypatch.setattr(gpt_utils, "semantic_cache_resolution", [entry])

    result = ai_utils.semantic_cache_lookup(text, source_id="test")
    assert result == "重啟交換器"


def test_semantic_cache_store_persists_file(isolate_cache):
    ai_utils.semantic_cache_store("check disk", "建議執行 chkdsk")
    with isolate_cache.resolution.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    assert data[0]["response"] == "建議執行 chkdsk"


def test_summarize_with_fallback_awaits_underlying(monkeypatch):
    async def fake_analyze(resolution_text, summary_input, source_id=""):
        return (f"SOLUTION:{resolution_text}", f"SUMMARY:{summary_input}")

    monkeypatch.setattr(
        gpt_utils,
        "analyze_with_ai_builder_then_fallback",
        fake_analyze,
    )

    solution, summary = asyncio.run(
        ai_utils.summarize_with_fallback(
            " 需要重灌系統 ",
            " 請提供具體步驟 ",
            source_id="unit-test",
        )
    )

    assert solution.startswith("SOLUTION:需要重灌系統")
    assert summary.startswith("SUMMARY:請提供具體步驟")
