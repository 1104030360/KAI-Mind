import pytest

from agents.followup_agent import FollowupAgent


def test_is_follow_up_detects_keywords():
    agent = FollowupAgent()
    assert agent.is_follow_up("再幫我確認一下這個 issue")
    assert not agent.is_follow_up("請列出所有高風險事件")


def test_build_augmented_query_contains_context():
    history = [
        {"role": "user", "content": "第一次詢問內容"},
        {"role": "assistant", "content": "第一次回答"},
        {"role": "user", "content": "第二次詢問"},
    ]
    agent = FollowupAgent(max_history_turns=2)
    augmented = agent.build_augmented_query("那結果如何？", history)
    assert "[Context]" in augmented
    assert "Assistant: 第一次回答" in augmented
    assert "[Query]" in augmented
    assert augmented.rstrip().endswith("那結果如何？")


def test_handle_returns_context_information():
    history = [{"role": "user", "content": "之前提過的 incident"}]
    agent = FollowupAgent()
    result = agent.handle(history, "那目前狀態呢？")
    assert result["is_followup"] is True
    assert len(result["context_messages"]) == 1
