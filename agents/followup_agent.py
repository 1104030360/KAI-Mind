"""
Follow-up Agent
===============

提供最基本的「上下文感知」能力，用於偵測使用者的新輸入是否為同一個工作
階段的追問，並產生帶有上下文的查詢輸出。雖然目前主流程尚未串接此 Agent，
但保持獨立模組方便未來在 query classifier 內啟用。
"""

from __future__ import annotations

from typing import Iterable, List, Dict


class FollowupAgent:
    """Context-aware後續詢問處理。"""

    FOLLOWUP_KEYWORDS = {
        "再",
        "繼續",
        "那",
        "這個問題",
        "之前",
        "同一件",
        "那樣",
    }

    def __init__(self, max_history_turns: int = 4):
        self.max_history_turns = max(1, max_history_turns)

    def is_follow_up(self, query: str) -> bool:
        """簡單的關鍵字偵測，可快速分流。"""
        normalized = (query or "").lower()
        return any(keyword in normalized for keyword in self.FOLLOWUP_KEYWORDS)

    def _normalize_history(self, history: Iterable[Dict]) -> List[Dict]:
        normalized = []
        for turn in history or []:
            role = turn.get("role", "").lower()
            content = (turn.get("content") or "").strip()
            if role and content:
                normalized.append({"role": role, "content": content})
        return normalized[-self.max_history_turns :]

    def build_augmented_query(self, query: str, history: Iterable[Dict]) -> str:
        """組合上下文 + 新查詢，用於交給後續 Agent/LLM。"""
        cleaned_history = self._normalize_history(history)
        if not cleaned_history:
            return query.strip()

        context_lines = [
            f"{turn['role'].title()}: {turn['content']}" for turn in cleaned_history
        ]
        context_block = "\n".join(context_lines)
        return (
            "[Context]\n"
            f"{context_block}\n\n"
            "[Query]\n"
            f"{query.strip()}"
        )

    def handle(self, history: Iterable[Dict], query: str) -> Dict:
        """回傳包含 `is_followup` 與 `augmented_query` 的資訊。"""
        is_followup = self.is_follow_up(query)
        augmented = self.build_augmented_query(query, history)
        return {
            "is_followup": is_followup,
            "augmented_query": augmented,
            "context_messages": self._normalize_history(history),
        }


__all__ = ["FollowupAgent"]
