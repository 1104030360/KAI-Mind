"""
ChatRepository
聊天會話資料存取

Responsibilities:
- Manage chat history JSON files
- Provide session metadata for listings
- Append new conversation turns
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from core import load_config, log_error


class ChatRepository:
    """Filesystem-backed chat history repository."""

    def __init__(self, history_dir: Optional[str] = None):
        config = load_config()
        self.history_dir = Path(history_dir or config.get("CHAT_HISTORY_DIR", "chat_history"))
        self.history_dir.mkdir(parents=True, exist_ok=True)

    def list_sessions(
        self,
        page: int = 1,
        page_size: int = 20,
        title_filter: str = '',
        date_start: str = '',
        date_end: str = ''
    ) -> Dict:
        """
        List chat sessions with pagination and filtering

        Args:
            page: Page number (starts from 1)
            page_size: Items per page (default: 20)
            title_filter: Title keyword filter (case-insensitive)
            date_start: Start date filter (ISO 8601 format, e.g., "2025-01-01")
            date_end: End date filter (ISO 8601 format)

        Returns:
            {
                'items': [session list],
                'total_pages': total page count,
                'total_count': total item count,
                'current_page': current page number
            }
        """
        from core import log_info

        sessions: List[Dict] = []
        for path in self.history_dir.glob("*.json"):
            try:
                data = self._read_json(path)
                chat_id = path.stem
                history = data.get("history", [])

                # Build session object
                session = {
                    "id": chat_id,
                    "title": data.get("edit_title") or data.get("title") or chat_id,
                    "last_message_time": data.get("timestamp", ""),
                    "message_count": len([msg for msg in history if msg.get("role") == "user"]),
                    "created_at": data.get("timestamp", "")  # For date filtering
                }

                # Apply filters
                if title_filter and title_filter.lower() not in session['title'].lower():
                    continue
                if date_start and session['created_at'] < date_start:
                    continue
                if date_end and session['created_at'] > date_end:
                    continue

                sessions.append(session)
            except Exception as exc:
                log_error(f"Failed to load chat session {path.name}: {exc}")

        # Sort by last message time (descending)
        sessions.sort(key=lambda item: item.get("last_message_time", ""), reverse=True)

        # Pagination
        import math
        total_count = len(sessions)
        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        items = sessions[start_idx:end_idx]

        return {
            'items': items,
            'total_pages': total_pages,
            'total_count': total_count,
            'current_page': page
        }

    def get_session(self, chat_id: str) -> Optional[Dict]:
        """Load the full session payload."""
        path = self._session_path(chat_id)
        if not path.exists():
            return None
        try:
            return self._read_json(path)
        except Exception as exc:
            log_error(f"Failed to read session {chat_id}: {exc}")
            return None

    def save_session(self, chat_id: str, payload: Dict):
        """Persist session payload to disk."""
        path = self._session_path(chat_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fp:
            json.dump(payload, fp, ensure_ascii=False, indent=2)

    def delete_session(self, chat_id: str):
        """Remove a chat session."""
        path = self._session_path(chat_id)
        if path.exists():
            path.unlink()

    def rename_session(self, chat_id: str, new_title: str) -> bool:
        """Rename a session title. Returns False if session missing."""
        session = self.get_session(chat_id)
        if session is None:
            return False
        session["edit_title"] = new_title
        self.save_session(chat_id, session)
        return True

    def load_history(self, chat_id: str, max_rounds: int) -> List[Dict]:
        """Return last N rounds of chat history."""
        session = self.get_session(chat_id)
        if not session:
            return []

        history = session.get("history", [])
        if not isinstance(history, list):
            return []

        max_messages = max_rounds * 2
        return history[-max_messages:] if len(history) > max_messages else history

    def append_messages(
        self,
        chat_id: str,
        user_message: str,
        assistant_message: str,
        chat_title: Optional[str] = None,
        model_name: Optional[str] = None
    ):
        """Append a user/assistant turn to the session file."""
        session = self.get_session(chat_id)
        if not session:
            session = {
                "id": chat_id,
                "title": chat_id,
                "edit_title": chat_title or "",
                "model": model_name,
                "timestamp": datetime.now().isoformat(),
                "history": []
            }
        if "history" not in session or not isinstance(session["history"], list):
            session["history"] = []

        session["history"].append({"role": "user", "content": user_message})
        session["history"].append({"role": "assistant", "content": assistant_message})
        session["timestamp"] = datetime.now().isoformat()
        self.save_session(chat_id, session)

    def _session_path(self, chat_id: str) -> Path:
        return self.history_dir / f"{chat_id}.json"

    @staticmethod
    def _read_json(path: Path) -> Dict:
        with path.open("r", encoding="utf-8") as fp:
            return json.load(fp)
