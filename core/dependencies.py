"""
Dependency Injection
依賴注入管理

Handles:
- Service initialization with dependencies
- Repository initialization
- Singleton pattern for shared resources
- Dependency wiring

Following Linus philosophy:
- Simple: Manual DI, no complex frameworks
- Practical: Initialize only what's needed
- Explicit: Clear dependency relationships
"""

from typing import Dict, Optional

from core import log_info


# ==================== Global Registry ====================

# Singleton instances
_repositories = {}
_services = {}


# ==================== Repository Initialization ====================

def init_repositories() -> Dict:
    """
    Initialize all repositories

    Returns:
        Dict of repository instances
    """
    global _repositories

    if _repositories:
        log_info(
            "Repositories already initialized, "
            "returning existing instances"
        )
        return _repositories

    log_info("Initializing repositories...")

    from repositories import (
        ConfigRepository,
        TicketRepository,
        ChatRepository,
        FAISSRepository,
    )

    _repositories = {
        "config": ConfigRepository(),
        "ticket": TicketRepository(),
        "chat": ChatRepository(),
        "faiss": FAISSRepository(),
    }

    log_info(f"Initialized {len(_repositories)} repositories")

    return _repositories


def get_repository(name: str):
    """
    Get repository by name

    Args:
        name: Repository name ("config", "ticket", "chat", "faiss")

    Returns:
        Repository instance

    Raises:
        KeyError: If repository not found
    """
    if not _repositories:
        init_repositories()

    return _repositories[name]


# ==================== Service Initialization ====================

def init_services(repositories: Optional[Dict] = None) -> Dict:
    """
    Initialize all services with dependency injection

    Args:
        repositories: Optional dict of repository instances.
                     If None, will call init_repositories()

    Returns:
        Dict of service instances with dependencies injected
    """
    global _services

    if _services:
        log_info("Services already initialized, returning existing instances")
        return _services

    log_info("Initializing services...")

    # Initialize repositories if not provided
    if repositories is None:
        repositories = init_repositories()

    # Import services
    from services import (
        TicketService,
        RiskService,
        RAGService,
        ClusterService,
        KBService,
        ConfigService,
        HistoryService,
        HealthService
    )

    ticket_repo = repositories.get("ticket")
    chat_repo = repositories.get("chat")
    faiss_repo = repositories.get("faiss")

    # Initialize RiskService (no dependencies)
    risk_service = RiskService()

    ticket_service = TicketService(
        ticket_repo=ticket_repo,
        ai_utils=None,
        risk_service=risk_service
    )

    # Initialize RAGService (no dependencies)
    rag_service = RAGService(chat_repo=chat_repo)

    # Initialize ClusterService (no dependencies)
    cluster_service = ClusterService()

    # Initialize KBService (no dependencies)
    kb_service = KBService(faiss_repo=faiss_repo)

    # Initialize ConfigService (no dependencies)
    config_service = ConfigService()

    # Initialize HistoryService (no dependencies)
    history_service = HistoryService()

    # Initialize HealthService (depends on KBService for KB health check)
    health_service = HealthService(kb_service=kb_service)

    _services = {
        "ticket": ticket_service,
        "risk": risk_service,
        "rag": rag_service,
        "cluster": cluster_service,
        "kb": kb_service,
        "config": config_service,
        "history": history_service,
        "health": health_service,
    }

    log_info(f"Initialized {len(_services)} services")

    return _services


def get_service(name: str):
    """
    Get service by name

    Args:
        name: Service name ("ticket", "risk", "rag", "cluster",
              "kb", "config", "history", "health")

    Returns:
        Service instance

    Raises:
        KeyError: If service not found
    """
    if not _services:
        init_services()

    return _services[name]


# ==================== Lifecycle Management ====================

def reset_dependencies():
    """
    Reset all dependencies (for testing)

    Clears all singleton instances, forcing reinitialization
    """
    global _repositories, _services

    _repositories = {}
    _services = {}

    log_info("Reset all dependencies")


def init_all():
    """
    Initialize all repositories and services

    Returns:
        Tuple of (repositories, services)
    """
    log_info("Initializing all dependencies...")

    repositories = init_repositories()
    services = init_services(repositories)

    log_info("✅ All dependencies initialized successfully")

    return repositories, services
