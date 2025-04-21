import json
import sys
from types import SimpleNamespace
from pathlib import Path

import pytest

from core import ValidationError
from repositories.chat_repository import ChatRepository
from services.rag_service import RAGService


@pytest.fixture
def temp_chat_repo(tmp_path):
    return ChatRepository(history_dir=tmp_path / "history")


def test_query_persists_history(monkeypatch, temp_chat_repo):
    async def fake_run_offline_gpt(*args, **kwargs):
        return "mock-answer"

    monkeypatch.setitem(sys.modules, "gptChat", SimpleNamespace(run_offline_gpt=fake_run_offline_gpt))

    service = RAGService(chat_repo=temp_chat_repo)
    result = service.query("需要備援方案", chat_id="chat_rag_test")

    assert result["answer"] == "mock-answer"
    session = temp_chat_repo.get_session("chat_rag_test")
    assert session["history"][-1]["content"] == "mock-answer"


def test_list_sessions_pagination(temp_chat_repo):
    # 建立兩個 session 文件
    for idx in range(2):
        payload = {
            "id": f"chat_{idx}",
            "title": f"session-{idx}",
            "history": [{"role": "user", "content": f"question {idx}"}],
            "timestamp": "2025-11-15T10:00:00",
        }
        path = Path(temp_chat_repo.history_dir) / f"chat_{idx}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    service = RAGService(chat_repo=temp_chat_repo)
    # Fixed: use page and page_size instead of offset and limit
    result = service.list_sessions(page=1, page_size=1)

    assert result["total_count"] == 2
    assert len(result["items"]) == 1
    assert result["items"][0]["id"].startswith("chat_")


def test_delete_session_not_found(temp_chat_repo):
    service = RAGService(chat_repo=temp_chat_repo)
    with pytest.raises(ValidationError):
        service.delete_session("not_exist")
