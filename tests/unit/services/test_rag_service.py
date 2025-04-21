import json
from datetime import datetime, timedelta

import pytest

from services.rag_service import RAGService
from core import ValidationError


@pytest.fixture
def rag_service(tmp_path, monkeypatch):
    """Provide RAGService with isolated chat history directory."""
    # Stub gptChat before service instantiation to avoid heavy imports (Torch).
    import sys
    from types import ModuleType

    if "gptChat" not in sys.modules:
        stub = ModuleType("gptChat")

        async def _dummy_run_offline_gpt(*args, **kwargs):
            return "stub answer"

        stub.run_offline_gpt = _dummy_run_offline_gpt
        sys.modules["gptChat"] = stub

    service = RAGService()
    history_dir = tmp_path / "chat_history"
    history_dir.mkdir()
    service.chat_history_dir = str(history_dir)
    # IMPORTANT: Also update the chat_repo's history_dir
    service.chat_repo.history_dir = history_dir
    return service


def _write_session(path, chat_id="chat_test", history=None, title=None, timestamp=None):
    history = history or []
    data = {
        "id": chat_id,
        "title": title or chat_id,
        "edit_title": "",
        "model": "orca2:13b",
        "timestamp": (timestamp or datetime.now().isoformat()),
        "history": history,
    }
    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def test_query_validation_errors(rag_service):
    with pytest.raises(ValidationError):
        rag_service.query("", "chat_id")
    with pytest.raises(ValidationError):
        rag_service.query("hello", "")


def test_query_success_writes_history(rag_service, monkeypatch, tmp_path):
    session_path = tmp_path / "chat_history" / "chat_alpha.json"
    _write_session(
        session_path,
        chat_id="chat_alpha",
        history=[
            {"role": "user", "content": "prev question"},
            {"role": "assistant", "content": "prev answer"},
        ],
    )

    async def _fake_run(*args, **kwargs):
        return "mock answer from llm"

    monkeypatch.setattr("gptChat.run_offline_gpt", _fake_run)

    response = rag_service.query("What is status?", "chat_alpha")

    assert response["answer"] == "mock answer from llm"
    assert response["chat_id"] == "chat_alpha"
    stored = json.loads(session_path.read_text(encoding="utf-8"))
    assert stored["history"][-2:] == [
        {"role": "user", "content": "What is status?"},
        {"role": "assistant", "content": "mock answer from llm"},
    ]


def test_query_propagates_errors_as_validation(rag_service, monkeypatch):
    async def _fail(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr("gptChat.run_offline_gpt", _fail)

    with pytest.raises(ValidationError) as exc:
        rag_service.query("hi", "chat_err")
    assert "查詢處理失敗" in str(exc.value)


def test_create_session_title_validation(rag_service):
    with pytest.raises(ValidationError):
        rag_service.create_session(title="x" * 101)

    session = rag_service.create_session("valid title")
    assert session["title"] == "valid title"
    assert session["id"].startswith("chat_")


def test_list_sessions_sorted_and_paginated(rag_service, tmp_path):
    history_dir = tmp_path / "chat_history"
    file_new = history_dir / "chat_new.json"
    file_old = history_dir / "chat_old.json"
    _write_session(
        file_old,
        chat_id="chat_old",
        timestamp=(datetime.now() - timedelta(days=1)).isoformat(),
        history=[{"role": "user", "content": "old"}],
    )
    _write_session(
        file_new,
        chat_id="chat_new",
        timestamp=datetime.now().isoformat(),
        history=[{"role": "user", "content": "new"}],
    )

    # Test new pagination API format
    result = rag_service.list_sessions(page=1, page_size=20)
    assert result["total_count"] == 2
    assert result["total_pages"] == 1
    assert result["current_page"] == 1
    assert result["items"][0]["id"] == "chat_new"  # Sorted by timestamp (newest first)


def test_get_session_and_rename_delete_flow(rag_service, tmp_path):
    session_path = tmp_path / "chat_history" / "chat_beta.json"
    _write_session(session_path, chat_id="chat_beta")

    data = rag_service.get_session("chat_beta")
    assert data["id"] == "chat_beta"

    with pytest.raises(ValidationError):
        rag_service.rename_session("missing", "title")

    result = rag_service.rename_session("chat_beta", "  New Title  ")
    assert result["status"] == "success"
    updated = json.loads(session_path.read_text(encoding="utf-8"))
    assert updated["edit_title"] == "New Title"

    delete_result = rag_service.delete_session("chat_beta")
    assert delete_result["status"] == "success"
    assert not session_path.exists()


def test_load_chat_history_limits_rounds(rag_service, tmp_path):
    session_path = tmp_path / "chat_history" / "chat_gamma.json"
    history = []
    for i in range(5):
        history.extend(
            [
                {"role": "user", "content": f"q{i}"},
                {"role": "assistant", "content": f"a{i}"},
            ]
        )
    _write_session(session_path, chat_id="chat_gamma", history=history)
    rag_service.MAX_HISTORY_ROUNDS = 2

    trimmed = rag_service._load_chat_history("chat_gamma")
    assert len(trimmed) == 4
    assert trimmed[0]["content"] == "q3"


def test_save_chat_message_creates_new_session(rag_service, tmp_path):
    target = tmp_path / "chat_history" / "chat_new_session.json"
    rag_service._save_chat_message("chat_new_session", "hi", "hello", chat_title="Title")

    content = json.loads(target.read_text(encoding="utf-8"))
    assert content["history"][0]["content"] == "hi"
    assert content["history"][1]["content"] == "hello"
    assert content["title"] == "chat_new_session"
