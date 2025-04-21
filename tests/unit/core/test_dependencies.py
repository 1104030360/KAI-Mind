"""
Test core/dependencies.py
測試依賴注入管理

Tests for:
- init_repositories() - Initialize repositories
- get_repository() - Get repository by name
- init_services() - Initialize services with DI
- get_service() - Get service by name
- reset_dependencies() - Reset for testing
- init_all() - Initialize everything
"""

import pytest


class TestRepositoryManagement:
    """Test repository initialization and retrieval"""

    def test_init_repositories_creates_instances(self, monkeypatch):
        """測試初始化 repositories"""
        from core.dependencies import init_repositories, reset_dependencies

        reset_dependencies()  # Clean slate

        repositories = init_repositories()

        assert repositories is not None
        assert isinstance(repositories, dict)
        assert "config" in repositories

    def test_init_repositories_singleton_pattern(self, monkeypatch):
        """測試 repositories 單例模式"""
        from core.dependencies import init_repositories, reset_dependencies

        reset_dependencies()

        repos1 = init_repositories()
        repos2 = init_repositories()

        # Should return same instances
        assert repos1 is repos2
        assert repos1["config"] is repos2["config"]

    def test_get_repository_returns_instance(self, monkeypatch):
        """測試獲取 repository 實例"""
        from core.dependencies import get_repository, reset_dependencies

        reset_dependencies()

        config_repo = get_repository("config")

        assert config_repo is not None

    def test_get_repository_auto_initializes(self, monkeypatch):
        """測試自動初始化 repositories"""
        from core.dependencies import get_repository, reset_dependencies, _repositories

        reset_dependencies()

        # _repositories should be empty
        from core import dependencies
        assert dependencies._repositories == {}

        # get_repository should auto-initialize
        config_repo = get_repository("config")

        assert config_repo is not None
        assert dependencies._repositories != {}

    def test_get_repository_nonexistent_raises_error(self, monkeypatch):
        """測試獲取不存在的 repository 拋出異常"""
        from core.dependencies import get_repository, reset_dependencies

        reset_dependencies()

        with pytest.raises(KeyError):
            get_repository("nonexistent_repo")


class TestServiceManagement:
    """Test service initialization and retrieval"""

    def test_init_services_creates_all_services(self, monkeypatch):
        """測試初始化所有 services"""
        from core.dependencies import init_services, reset_dependencies

        reset_dependencies()

        services = init_services()

        assert services is not None
        assert isinstance(services, dict)

        # Check all expected services
        expected_services = ["ticket", "risk", "rag", "cluster", "kb", "config", "history"]
        for service_name in expected_services:
            assert service_name in services, f"Missing service: {service_name}"

    def test_init_services_with_provided_repositories(self, monkeypatch):
        """測試使用提供的 repositories 初始化 services"""
        from core.dependencies import init_services, init_repositories, reset_dependencies

        reset_dependencies()

        repositories = init_repositories()
        services = init_services(repositories)

        assert services is not None
        assert len(services) == 7  # 7 services

    def test_init_services_singleton_pattern(self, monkeypatch):
        """測試 services 單例模式"""
        from core.dependencies import init_services, reset_dependencies

        reset_dependencies()

        services1 = init_services()
        services2 = init_services()

        # Should return same instances
        assert services1 is services2
        assert services1["ticket"] is services2["ticket"]

    def test_get_service_returns_instance(self, monkeypatch):
        """測試獲取 service 實例"""
        from core.dependencies import get_service, reset_dependencies

        reset_dependencies()

        ticket_service = get_service("ticket")

        assert ticket_service is not None

    def test_get_service_auto_initializes(self, monkeypatch):
        """測試自動初始化 services"""
        from core.dependencies import get_service, reset_dependencies
        from core import dependencies

        reset_dependencies()

        # _services should be empty
        assert dependencies._services == {}

        # get_service should auto-initialize
        ticket_service = get_service("ticket")

        assert ticket_service is not None
        assert dependencies._services != {}

    def test_get_service_nonexistent_raises_error(self, monkeypatch):
        """測試獲取不存在的 service 拋出異常"""
        from core.dependencies import get_service, reset_dependencies

        reset_dependencies()

        with pytest.raises(KeyError):
            get_service("nonexistent_service")

    def test_get_all_services(self, monkeypatch):
        """測試獲取所有 services"""
        from core.dependencies import init_services, reset_dependencies

        reset_dependencies()

        services = init_services()

        # Verify each service
        assert services["ticket"] is not None
        assert services["risk"] is not None
        assert services["rag"] is not None
        assert services["cluster"] is not None
        assert services["kb"] is not None
        assert services["config"] is not None
        assert services["history"] is not None


class TestDependencyInjection:
    """Test dependency injection relationships"""

    def test_ticket_service_has_risk_service_dependency(self, monkeypatch):
        """測試 TicketService 依賴 RiskService"""
        from core.dependencies import get_service, reset_dependencies

        reset_dependencies()

        ticket_service = get_service("ticket")
        risk_service = get_service("risk")

        # TicketService should have RiskService injected
        assert hasattr(ticket_service, 'risk_service')
        assert ticket_service.risk_service is risk_service

    def test_services_initialized_with_correct_order(self, monkeypatch):
        """測試 services 按正確順序初始化（依賴在前）"""
        from core.dependencies import init_services, reset_dependencies

        reset_dependencies()

        services = init_services()

        # RiskService should be initialized before TicketService
        # (order is implicit in init_services() implementation)
        assert services["risk"] is not None
        assert services["ticket"] is not None


class TestLifecycleManagement:
    """Test dependency lifecycle management"""

    def test_reset_dependencies_clears_singletons(self, monkeypatch):
        """測試重置清除所有單例"""
        from core.dependencies import init_repositories, init_services, reset_dependencies
        from core import dependencies

        # Initialize
        init_repositories()
        init_services()

        # Verify initialized
        assert dependencies._repositories != {}
        assert dependencies._services != {}

        # Reset
        reset_dependencies()

        # Verify cleared
        assert dependencies._repositories == {}
        assert dependencies._services == {}

    def test_reset_dependencies_allows_reinitialization(self, monkeypatch):
        """測試重置後可以重新初始化"""
        from core.dependencies import init_repositories, reset_dependencies

        # First initialization
        repos1 = init_repositories()
        config1 = repos1["config"]

        # Reset
        reset_dependencies()

        # Second initialization (should create new instances)
        repos2 = init_repositories()
        config2 = repos2["config"]

        # Should be different instances after reset
        assert config1 is not config2

    def test_init_all_initializes_everything(self, monkeypatch):
        """測試 init_all() 初始化所有依賴"""
        from core.dependencies import init_all, reset_dependencies

        reset_dependencies()

        repositories, services = init_all()

        assert repositories is not None
        assert services is not None
        assert len(repositories) > 0
        assert len(services) == 7

    def test_init_all_returns_tuple(self, monkeypatch):
        """測試 init_all() 返回 tuple"""
        from core.dependencies import init_all, reset_dependencies

        reset_dependencies()

        result = init_all()

        assert isinstance(result, tuple)
        assert len(result) == 2


class TestServiceInstances:
    """Test specific service instantiation"""

    def test_ticket_service_instance(self, monkeypatch):
        """測試 TicketService 實例"""
        from core.dependencies import get_service, reset_dependencies
        from services import TicketService

        reset_dependencies()

        ticket_service = get_service("ticket")

        assert isinstance(ticket_service, TicketService)

    def test_risk_service_instance(self, monkeypatch):
        """測試 RiskService 實例"""
        from core.dependencies import get_service, reset_dependencies
        from services import RiskService

        reset_dependencies()

        risk_service = get_service("risk")

        assert isinstance(risk_service, RiskService)

    def test_rag_service_instance(self, monkeypatch):
        """測試 RAGService 實例"""
        from core.dependencies import get_service, reset_dependencies
        from services import RAGService

        reset_dependencies()

        rag_service = get_service("rag")

        assert isinstance(rag_service, RAGService)

    def test_cluster_service_instance(self, monkeypatch):
        """測試 ClusterService 實例"""
        from core.dependencies import get_service, reset_dependencies
        from services import ClusterService

        reset_dependencies()

        cluster_service = get_service("cluster")

        assert isinstance(cluster_service, ClusterService)


class TestThreadSafety:
    """Test thread-safety considerations"""

    def test_singleton_pattern_thread_safe(self, monkeypatch):
        """測試單例模式線程安全（簡單測試）"""
        from core.dependencies import init_repositories, reset_dependencies

        reset_dependencies()

        repos1 = init_repositories()
        repos2 = init_repositories()

        # Should be same instance (thread-local not needed for current impl)
        assert repos1 is repos2


class TestIntegrationScenarios:
    """Test real-world usage scenarios"""

    def test_full_initialization_workflow(self, monkeypatch):
        """測試完整初始化流程"""
        from core.dependencies import reset_dependencies, init_all, get_repository, get_service

        # Start fresh
        reset_dependencies()

        # Initialize all
        repositories, services = init_all()

        # Verify can retrieve by name
        config_repo = get_repository("config")
        ticket_service = get_service("ticket")

        assert config_repo is repositories["config"]
        assert ticket_service is services["ticket"]

    def test_lazy_initialization(self, monkeypatch):
        """測試延遲初始化（僅在需要時初始化）"""
        from core.dependencies import reset_dependencies, get_service
        from core import dependencies

        reset_dependencies()

        # Nothing initialized yet
        assert dependencies._services == {}
        assert dependencies._repositories == {}

        # Get one service
        ticket_service = get_service("ticket")

        # Should auto-initialize everything
        assert dependencies._services != {}
        assert dependencies._repositories != {}

    def test_service_retrieval_multiple_times(self, monkeypatch):
        """測試多次獲取相同 service 返回同一實例"""
        from core.dependencies import reset_dependencies, get_service

        reset_dependencies()

        service1 = get_service("ticket")
        service2 = get_service("ticket")
        service3 = get_service("ticket")

        assert service1 is service2
        assert service2 is service3


class TestErrorHandling:
    """Test error handling"""

    def test_get_nonexistent_repository(self, monkeypatch):
        """測試獲取不存在的 repository 拋出 KeyError"""
        from core.dependencies import get_repository, reset_dependencies

        reset_dependencies()

        with pytest.raises(KeyError):
            get_repository("does_not_exist")

    def test_get_nonexistent_service(self, monkeypatch):
        """測試獲取不存在的 service 拋出 KeyError"""
        from core.dependencies import get_service, reset_dependencies

        reset_dependencies()

        with pytest.raises(KeyError):
            get_service("does_not_exist")


class TestEdgeCases:
    """Test edge cases"""

    def test_reset_dependencies_when_empty(self, monkeypatch):
        """測試重置空依賴不會出錯"""
        from core.dependencies import reset_dependencies

        # Reset when already empty
        reset_dependencies()
        reset_dependencies()  # Should not raise error

    def test_init_repositories_multiple_times(self, monkeypatch):
        """測試多次初始化 repositories 返回相同實例"""
        from core.dependencies import init_repositories, reset_dependencies

        reset_dependencies()

        repos1 = init_repositories()
        repos2 = init_repositories()
        repos3 = init_repositories()

        # All should be same instance
        assert repos1 is repos2 is repos3

    def test_init_services_without_repositories(self, monkeypatch):
        """測試不提供 repositories 時自動初始化"""
        from core.dependencies import init_services, reset_dependencies

        reset_dependencies()

        # Should auto-initialize repositories
        services = init_services(repositories=None)

        assert services is not None
        assert len(services) > 0

    def test_service_count(self, monkeypatch):
        """測試 service 數量符合預期"""
        from core.dependencies import init_services, reset_dependencies

        reset_dependencies()

        services = init_services()

        # Should have exactly 7 services
        assert len(services) == 7
