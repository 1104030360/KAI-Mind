"""
Unit tests for sync strategy factory function

Tests get_sync_strategy() factory function behavior with different inputs.

Phase 1-3: Sync Strategy Implementation (2025-11-20)
"""

import pytest
import logging
import os
from unittest.mock import patch
from utils.sync_strategy import get_sync_strategy, SyncStrategy
from utils.sync_strategy_manual import ManualSyncStrategy


class TestGetSyncStrategy:
    """Test sync strategy factory function"""

    def test_default_returns_manual_strategy(self):
        """Test get_sync_strategy() with no args returns ManualSyncStrategy"""
        strategy = get_sync_strategy()

        assert isinstance(strategy, ManualSyncStrategy)
        assert isinstance(strategy, SyncStrategy)

    def test_explicit_manual_returns_manual_strategy(self):
        """Test get_sync_strategy(force_strategy='manual') returns ManualSyncStrategy"""
        strategy = get_sync_strategy(force_strategy="manual")

        assert isinstance(strategy, ManualSyncStrategy)

    def test_manual_uppercase_returns_manual_strategy(self):
        """Test case-insensitive matching for 'manual'"""
        strategy = get_sync_strategy(force_strategy="MANUAL")

        assert isinstance(strategy, ManualSyncStrategy)

    def test_manual_with_whitespace(self):
        """Test strategy name with leading/trailing whitespace"""
        strategy = get_sync_strategy(force_strategy="  manual  ")

        assert isinstance(strategy, ManualSyncStrategy)

    def test_graph_api_logs_warning_returns_manual(self, caplog):
        """Test requesting 'graph_api' logs warning and returns ManualSyncStrategy"""
        with caplog.at_level(logging.WARNING):
            strategy = get_sync_strategy(force_strategy="graph_api")

        # Should return manual strategy
        assert isinstance(strategy, ManualSyncStrategy)

        # Should log warning
        assert any("graph_api" in record.message for record in caplog.records)
        assert any("not available" in record.message for record in caplog.records)
        assert any("Phase 2" in record.message for record in caplog.records)

    def test_invalid_strategy_logs_warning_returns_manual(self, caplog):
        """Test requesting invalid strategy logs warning and returns ManualSyncStrategy"""
        with caplog.at_level(logging.WARNING):
            strategy = get_sync_strategy(force_strategy="nonexistent")

        # Should return manual strategy
        assert isinstance(strategy, ManualSyncStrategy)

        # Should log warning
        assert any("nonexistent" in record.message for record in caplog.records)
        assert any("not available" in record.message for record in caplog.records)

    def test_empty_string_returns_manual(self):
        """Test empty string defaults to manual"""
        strategy = get_sync_strategy(force_strategy="")

        assert isinstance(strategy, ManualSyncStrategy)

    def test_none_returns_manual(self):
        """Test None explicitly returns manual"""
        strategy = get_sync_strategy(force_strategy=None)

        assert isinstance(strategy, ManualSyncStrategy)

    def test_logs_info_message(self, caplog):
        """Test factory logs info message about using ManualSyncStrategy"""
        with caplog.at_level(logging.INFO):
            strategy = get_sync_strategy()

        # Should log info about using manual strategy
        assert any("ManualSyncStrategy" in record.message for record in caplog.records)
        assert any("Phase 1-3" in record.message for record in caplog.records)

    def test_multiple_calls_return_new_instances(self):
        """Test each call returns a new strategy instance"""
        strategy1 = get_sync_strategy()
        strategy2 = get_sync_strategy()

        assert strategy1 is not strategy2
        assert isinstance(strategy1, ManualSyncStrategy)
        assert isinstance(strategy2, ManualSyncStrategy)

    def test_strategy_implements_interface(self):
        """Test returned strategy implements SyncStrategy interface"""
        strategy = get_sync_strategy()

        # Check all required methods exist
        assert hasattr(strategy, 'sync_to_cloud')
        assert hasattr(strategy, 'sync_from_cloud')
        assert hasattr(strategy, 'is_sync_available')
        assert hasattr(strategy, 'get_sync_status')

        # Check methods are callable
        assert callable(strategy.sync_to_cloud)
        assert callable(strategy.sync_from_cloud)
        assert callable(strategy.is_sync_available)
        assert callable(strategy.get_sync_status)

    def test_strategy_is_available(self):
        """Test returned strategy reports as available"""
        strategy = get_sync_strategy()

        assert strategy.is_sync_available() is True

    def test_warning_message_contains_fallback_info(self, caplog):
        """Test warning message clearly indicates fallback behavior"""
        with caplog.at_level(logging.WARNING):
            strategy = get_sync_strategy(force_strategy="auto")

        warning_messages = [r.message for r in caplog.records if r.levelname == "WARNING"]
        assert len(warning_messages) > 0

        warning_text = " ".join(warning_messages)
        assert "Falling back" in warning_text or "fallback" in warning_text.lower()

    def test_special_characters_in_strategy_name(self, caplog):
        """Test strategy name with special characters"""
        with caplog.at_level(logging.WARNING):
            strategy = get_sync_strategy(force_strategy="my-custom-strategy!")

        assert isinstance(strategy, ManualSyncStrategy)
        assert any("my-custom-strategy!" in record.message for record in caplog.records)

    def test_env_variable_sync_strategy(self, monkeypatch):
        """Test SYNC_STRATEGY environment variable is respected"""
        monkeypatch.setenv('SYNC_STRATEGY', 'manual')

        strategy = get_sync_strategy()

        assert isinstance(strategy, ManualSyncStrategy)

    def test_env_variable_overridden_by_force_strategy(self, monkeypatch, caplog):
        """Test force_strategy parameter overrides SYNC_STRATEGY env variable"""
        monkeypatch.setenv('SYNC_STRATEGY', 'graph_api')

        with caplog.at_level(logging.INFO):
            # Explicitly request manual (should override env)
            strategy = get_sync_strategy(force_strategy="manual")

        assert isinstance(strategy, ManualSyncStrategy)

    def test_env_variable_invalid_strategy_logs_warning(self, monkeypatch, caplog):
        """Test invalid SYNC_STRATEGY env variable logs warning"""
        monkeypatch.setenv('SYNC_STRATEGY', 'invalid_strategy')

        with caplog.at_level(logging.WARNING):
            strategy = get_sync_strategy()

        assert isinstance(strategy, ManualSyncStrategy)
        assert any("invalid_strategy" in record.message for record in caplog.records)

    def test_env_variable_not_set_defaults_to_manual(self, monkeypatch):
        """Test default strategy when SYNC_STRATEGY env not set"""
        monkeypatch.delenv('SYNC_STRATEGY', raising=False)

        strategy = get_sync_strategy()

        assert isinstance(strategy, ManualSyncStrategy)
