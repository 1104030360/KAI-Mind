import time

import pytest

from repositories.chat_repository import ChatRepository


@pytest.mark.performance
def test_chat_repository_append_speed(tmp_path):
    """
    Basic micro-benchmark to ensure chat history persistence remains responsive.
    """
    repo = ChatRepository(history_dir=tmp_path / "perf_history")
    start = time.perf_counter()
    for i in range(60):
        repo.append_messages(
            "chat_perf",
            f"User message {i}",
            f"Assistant reply {i}",
            chat_title="Performance Session",
        )
    duration = time.perf_counter() - start

    # 60 iterations should easily finish within 2 seconds on CI runners.
    assert duration < 2.0

    session = repo.get_session("chat_perf")
    assert len(session["history"]) == 120
