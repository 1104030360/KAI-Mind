"""
RAG Service
RAG 查詢服務

Handles:
- RAG query processing (semantic + SQL + hybrid)
- Chat session management
- Chat history persistence
- Context saving and retrieval

Following Linus philosophy:
- Simple: Wrap existing gptChat.py orchestrator
- Practical: Maintain same RAG workflow
- No breaking changes: Keep same response format
"""

import asyncio
import re
from datetime import datetime
from typing import Callable, Dict, List, Optional

from core import ValidationError, log_info, log_error, log_exception, LogContext
from repositories.chat_repository import ChatRepository


class RAGService:
    """
    RAG query and session management service

    Responsibilities:
    - Process RAG queries using multi-agent orchestration
    - Manage chat sessions (create, list, rename, delete)
    - Save and load chat history
    - Track query context
    """

    def __init__(self, chat_repo: Optional[ChatRepository] = None):
        """Initialize RAGService"""
        self.chat_repo = chat_repo or ChatRepository()
        self.chat_history_dir = str(self.chat_repo.history_dir)
        self.MAX_HISTORY_ROUNDS = 10  # Maximum history rounds to keep

    # ==================== Query Processing ====================

    def query(
        self,
        query_text: str,
        chat_id: str,
        chat_title: Optional[str] = None,
        model: Optional[str] = None
    ) -> Dict:
        """
        Process RAG query with session management

        Workflow:
            1. Load chat history from session
            2. Call gptChat.run_offline_gpt() for RAG processing
            3. Save updated history
            4. Return answer and sources

        Args:
            query_text: User query text
            chat_id: Chat session ID
            chat_title: Optional session title (for new sessions)
            model: LLM model to use

        Returns:
            {
                "answer": "AI response text",
                "sources": [...],
                "chat_id": "session_id"
            }

        Raises:
            ValidationError: If query is empty or processing fails
        """
        with LogContext(f"RAG query: {query_text[:50]}... (session: {chat_id})"):
            try:
                if not query_text or not query_text.strip():
                    raise ValidationError("INVALID_PARAMETER", "查詢內容不能為空")

                if not chat_id:
                    raise ValidationError("INVALID_PARAMETER", "會話 ID 不能為空")

                # Load chat history
                history = self._load_chat_history(chat_id)

                log_info(f"Loaded {len(history)} history rounds from session {chat_id}")

                # Process query using gptChat orchestrator
                from gptChat import run_offline_gpt

                answer = asyncio.run(run_offline_gpt(
                    message=query_text,
                    model=model,
                    history=history,
                    chat_id=chat_id
                ))

                # Update and save history
                self._save_chat_message(chat_id, query_text, answer, chat_title)

                log_info(f"Query processed successfully for session {chat_id}")

                return {
                    "answer": answer,
                    "sources": [],  # TODO: Extract sources from agent responses
                    "chat_id": chat_id
                }

            except ValidationError:
                raise
            except Exception as e:
                log_exception(f"RAG query error: {str(e)}")
                raise ValidationError(
                    "AI_SERVICE_ERROR",
                    f"查詢處理失敗: {str(e)}"
                )

    def query_with_status(
        self,
        query_text: str,
        chat_id: str,
        chat_title: Optional[str] = None,
        preferred_provider: str = 'auto',
        preferred_model: str = 'auto',
        status_callback: Optional[Callable[[str, str, str], None]] = None
    ) -> Dict:
        """
        Process RAG query with real-time status callbacks for fallback tracking

        This method extends the standard query() with:
        - Provider preference support (auto, ai_builder, cloud_ollama, local_ollama)
        - Real-time status callbacks during fallback process
        - Returns active provider/model information

        Args:
            query_text: User query text
            chat_id: Chat session ID
            chat_title: Optional session title (for new sessions)
            preferred_provider: Preferred provider ('auto' | 'ai_builder' | 'cloud_ollama' | 'local_ollama')
            preferred_model: Preferred model identifier
            status_callback: Callback function(provider, status, message) for real-time updates
                - provider: 'ai_builder' | 'cloud_ollama' | 'local_ollama'
                - status: 'trying' | 'success' | 'failed'
                - message: Human-readable status message

        Returns:
            {
                "answer": "AI response text",
                "sources": [...],
                "chat_id": "session_id",
                "active_provider": "cloud_ollama",
                "active_model": "gpt-oss:120b"
            }

        Raises:
            ValidationError: If query is empty or processing fails
        """
        with LogContext(f"RAG query with status: {query_text[:50]}... (session: {chat_id})"):
            try:
                if not query_text or not query_text.strip():
                    raise ValidationError("INVALID_PARAMETER", "查詢內容不能為空")

                if not chat_id:
                    raise ValidationError("INVALID_PARAMETER", "會話 ID 不能為空")

                # Load chat history
                history = self._load_chat_history(chat_id)
                log_info(f"Loaded {len(history)} history rounds from session {chat_id}")

                # Process query using gptChat orchestrator with status tracking
                from gptChat import run_offline_gpt_with_status

                result = asyncio.run(run_offline_gpt_with_status(
                    message=query_text,
                    preferred_provider=preferred_provider,
                    preferred_model=preferred_model,
                    history=history,
                    chat_id=chat_id,
                    status_callback=status_callback
                ))

                # Extract answer and provider info
                answer = result.get('answer', '')
                active_provider = result.get('active_provider', 'unknown')
                active_model = result.get('active_model', 'unknown')

                # Update and save history
                self._save_chat_message(chat_id, query_text, answer, chat_title)

                log_info(f"Query processed via {active_provider}/{active_model} for session {chat_id}")

                return {
                    "answer": answer,
                    "sources": [],  # TODO: Extract sources from agent responses
                    "chat_id": chat_id,
                    "active_provider": active_provider,
                    "active_model": active_model
                }

            except ValidationError:
                raise
            except Exception as e:
                log_exception(f"RAG query with status error: {str(e)}")
                raise ValidationError(
                    "AI_SERVICE_ERROR",
                    f"查詢處理失敗: {str(e)}"
                )

    # ==================== Session Management ====================

    def create_session(self, title: Optional[str] = None) -> Dict:
        """
        Create new chat session

        Args:
            title: Optional session title

        Returns:
            {
                "id": "chat_TIMESTAMP",
                "title": "Session title",
                "created_at": "2025-11-04T12:34:56"
            }

        Note: Session file created on first query
        """
        chat_id = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Validate title if provided
        if title:
            self._validate_session_title(title)

        session_info = {
            "id": chat_id,
            "title": title or chat_id,
            "created_at": datetime.now().isoformat()
        }

        log_info(f"Created new chat session: {chat_id}")

        return session_info

    def list_sessions(
        self,
        page: int = 1,
        page_size: int = 20,
        title_filter: str = '',
        date_start: str = '',
        date_end: str = ''
    ) -> Dict:
        """
        List all chat sessions with pagination and filtering

        Args:
            page: Page number (starts from 1, default: 1)
            page_size: Items per page (default: 20)
            title_filter: Title keyword filter (case-insensitive)
            date_start: Start date filter (ISO 8601 format)
            date_end: End date filter (ISO 8601 format)

        Returns:
            {
                'items': [session list],
                'total_pages': total page count,
                'total_count': total item count,
                'current_page': current page number
            }
        """
        try:
            result = self.chat_repo.list_sessions(
                page=page,
                page_size=page_size,
                title_filter=title_filter,
                date_start=date_start,
                date_end=date_end
            )

            log_info(
                f"Listed {len(result['items'])} sessions "
                f"(page {result['current_page']}/{result['total_pages']}, "
                f"total: {result['total_count']})"
            )

            return result

        except Exception as e:
            log_error(f"List sessions error: {str(e)}")
            return {
                "items": [],
                "total_pages": 1,
                "total_count": 0,
                "current_page": page,
                "error": str(e)
            }

    def get_session(self, chat_id: str) -> Dict:
        """
        Get specific chat session

        Args:
            chat_id: Session ID

        Returns:
            {
                "id": "chat_20251104_123456",
                "title": "Session title",
                "edit_title": "Custom title",
                "history": [{"role": "user", "content": "..."}, ...],
                "timestamp": "2025-11-04T12:34:56"
            }

        Raises:
            ValidationError: If session not found
        """
        session = self.chat_repo.get_session(chat_id)
        if session is None:
            raise ValidationError("SESSION_NOT_FOUND", "找不到指定會話", status_code=404)

        return session

    def rename_session(self, chat_id: str, new_title: str) -> Dict:
        """
        Rename chat session

        Args:
            chat_id: Session ID
            new_title: New title

        Returns:
            {
                "status": "success",
                "message": "會話標題已更新"
            }

        Raises:
            ValidationError: If session not found or title invalid
        """
        # Validate title
        self._validate_session_title(new_title)

        # Rename session
        renamed = self.chat_repo.rename_session(chat_id, new_title.strip())
        if not renamed:
            raise ValidationError("SESSION_NOT_FOUND", "找不到指定會話", status_code=404)

        log_info(f"Renamed session {chat_id} to '{new_title}'")

        return {
            "status": "success",
            "success": True,
            "message": "會話標題已更新"
        }

    def delete_session(self, chat_id: str) -> Dict:
        """
        Delete chat session

        Args:
            chat_id: Session ID

        Returns:
            {
                "status": "success",
                "message": "會話已刪除"
            }

        Raises:
            ValidationError: If session not found
        """
        if self.chat_repo.get_session(chat_id) is None:
            raise ValidationError("SESSION_NOT_FOUND", "找不到指定會話", status_code=404)

        try:
            self.chat_repo.delete_session(chat_id)
            log_info(f"Deleted session {chat_id}")
            return {
                "status": "success",
                "success": True,
                "message": "會話已刪除"
            }

        except Exception as e:
            log_error(f"Delete session error: {str(e)}")
            raise ValidationError("INTERNAL_SERVER_ERROR", "刪除會話失敗")

    # ==================== Helper Methods ====================

    def _validate_session_title(self, title: str):
        """
        Validate session title

        Args:
            title: Session title

        Raises:
            ValidationError: Title validation failed
        """
        if not title or not title.strip():
            raise ValidationError("INVALID_PARAMETER", "標題不能為空")

        title = title.strip()

        # Validate length
        if len(title) > 100:
            raise ValidationError(
                "SESSION_TITLE_TOO_LONG",
                f"標題長度不可超過 100 字（目前 {len(title)} 字）",
                details={"title_length": len(title), "max_length": 100}
            )

        # Validate special characters
        invalid_chars_pattern = r'[/\\:*?"<>|]'
        invalid_chars_found = re.findall(invalid_chars_pattern, title)
        if invalid_chars_found:
            raise ValidationError(
                "SESSION_TITLE_INVALID_CHARS",
                f"標題不可包含特殊字元: {', '.join(set(invalid_chars_found))}",
                details={
                    "invalid_chars": list(set(invalid_chars_found)),
                    "allowed_chars_info": "不可包含 / \\ : * ? \" < > |"
                }
            )

    def _load_chat_history(self, chat_id: str) -> List[Dict]:
        """
        Load chat history from session file

        Args:
            chat_id: Session ID

        Returns:
            List of message dicts with 'role' and 'content'
            Limited to last MAX_HISTORY_ROUNDS rounds
        """
        try:
            return self.chat_repo.load_history(chat_id, self.MAX_HISTORY_ROUNDS)
        except Exception as e:
            log_error(f"Failed to load chat history for {chat_id}: {str(e)}")
            return []

    def _save_chat_message(
        self,
        chat_id: str,
        user_message: str,
        assistant_message: str,
        chat_title: Optional[str] = None
    ):
        """
        Save chat message to session file

        Args:
            chat_id: Session ID
            user_message: User's message
            assistant_message: Assistant's response
            chat_title: Optional title for new sessions
        """
        try:
            self.chat_repo.append_messages(
                chat_id=chat_id,
                user_message=user_message,
                assistant_message=assistant_message,
                chat_title=chat_title,
            )
            log_info(f"Saved chat message to session {chat_id}")

        except Exception as e:
            log_error(f"Failed to save chat message to {chat_id}: {str(e)}")
