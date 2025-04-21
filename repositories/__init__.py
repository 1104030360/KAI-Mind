"""
Repositories Layer Package
資料庫存取層套件

Provides data access repositories for:
- Configuration management (ConfigRepository)
- Ticket data access (TicketRepository - Phase 2)
- Chat history (ChatRepository - Phase 2)
- FAISS index (FAISSRepository - Phase 2)
- Category management (CategoryRepository - Phase 2)
- Sentence database (SentenceDBRepository - Phase 2)
"""

from repositories.base_repository import BaseRepository
from repositories.config_repository import ConfigRepository
from repositories.ticket_repository import TicketRepository
from repositories.chat_repository import ChatRepository
from repositories.faiss_repository import FAISSRepository

__all__ = [
    "BaseRepository",
    "ConfigRepository",
    "TicketRepository",
    "ChatRepository",
    "FAISSRepository",
]
