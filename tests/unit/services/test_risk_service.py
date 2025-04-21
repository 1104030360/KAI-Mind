"""
Test services/risk_service.py
測試風險評估服務

Tests for:
- calculate_risk_scores() - Calculate severity, frequency, and impact scores
- determine_risk_levels() - Determine risk levels (KMeans vs fixed)
- get_risk_level() - Get risk level from score
- calculate_component_scores() - Calculate keyword/escalation/multi-user scores
- calculate_frequency_components() - Calculate frequency-related components
- normalize_scores() - Normalize scores to 0-1 range
"""

import pytest
import numpy as np
from unittest.mock import MagicMock, patch


class TestCalculateRiskScores:
    """Test calculate_risk_scores() method"""

    def test_calculate_risk_scores_default_weights(self):
        """測試使用預設權重計算風險分數"""
        from services.risk_service import RiskService

        service = RiskService()
        severity, frequency, impact = service.calculate_risk_scores(
            keyword_score=10.0,
            user_impact_score=5.0,
            escalation_score=3.0,
            component_freq=0.8,
            entity_freq=2.0,
            time_cluster_score=3.0
        )

        # severity_score = 10*5 + 5*3 + 3*2 = 50 + 15 + 6 = 71
        assert severity == 71.0

        # frequency_score = 0.8*5 + 2*3 + 3*2 = 4 + 6 + 6 = 16
        assert frequency == 16.0

        # impact_score = sqrt(71^2 + 16^2) = sqrt(5041 + 256) = sqrt(5297) ≈ 72.78
        assert impact == pytest.approx(72.78, abs=0.01)

    def test_calculate_risk_scores_custom_weights(self):
        """測試使用自訂權重計算風險分數"""
        from services.risk_service import RiskService

        service = RiskService()
        custom_weights = {
            'keyword': 10.0,
            'multi_user': 5.0,
            'escalation': 1.0,
            'component_freq': 2.0,
            'entity_freq': 1.0,
            'time_cluster': 1.0
        }

        severity, frequency, impact = service.calculate_risk_scores(
            keyword_score=8.0,
            user_impact_score=4.0,
            escalation_score=2.0,
            component_freq=0.5,
            entity_freq=1.0,
            time_cluster_score=2.0,
            weights=custom_weights
        )

        # severity_score = 8*10 + 4*5 + 2*1 = 80 + 20 + 2 = 102
        assert severity == 102.0

        # frequency_score = 0.5*2 + 1*1 + 2*1 = 1 + 1 + 2 = 4
        assert frequency == 4.0

        # impact_score = sqrt(102^2 + 4^2) = sqrt(10404 + 16) = sqrt(10420) ≈ 102.08
        assert impact == pytest.approx(102.08, abs=0.01)

    def test_calculate_risk_scores_zero_values(self):
        """測試全為零的分數"""
        from services.risk_service import RiskService

        service = RiskService()
        severity, frequency, impact = service.calculate_risk_scores(
            keyword_score=0.0,
            user_impact_score=0.0,
            escalation_score=0.0,
            component_freq=0.0,
            entity_freq=0.0,
            time_cluster_score=0.0
        )

        assert severity == 0.0
        assert frequency == 0.0
        assert impact == 0.0

    def test_calculate_risk_scores_partial_custom_weights(self):
        """測試部分自訂權重（其餘使用預設）"""
        from services.risk_service import RiskService

        service = RiskService()
        partial_weights = {'keyword': 10.0}  # Only override keyword

        severity, frequency, impact = service.calculate_risk_scores(
            keyword_score=5.0,
            user_impact_score=5.0,
            escalation_score=5.0,
            component_freq=0.5,
            entity_freq=1.0,
            time_cluster_score=1.0,
            weights=partial_weights
        )

        # severity_score = 5*10 + 5*3 + 5*2 = 50 + 15 + 10 = 75
        assert severity == 75.0


class TestDetermineRiskLevels:
    """Test determine_risk_levels() method"""

    def test_determine_risk_levels_empty_list(self):
        """測試空列表返回空字典"""
        from services.risk_service import RiskService

        service = RiskService()
        result = service.determine_risk_levels([])

        assert result == {}

    def test_determine_risk_levels_kmeans_criteria_met(self):
        """測試符合 KMeans 條件時使用 KMeans"""
        from services.risk_service import RiskService

        service = RiskService()

        # Create impact scores that meet KMeans criteria:
        # Count >= 4, Range >= 5.0, StdDev >= 3.0
        impact_scores = [5.0, 10.0, 15.0, 20.0, 25.0, 30.0]

        result = service.determine_risk_levels(impact_scores, use_kmeans=True)

        # Should have 6 results
        assert len(result) == 6

        # All values should be valid risk levels
        valid_levels = {'高風險', '中風險', '低風險', '忽略'}
        for level in result.values():
            assert level in valid_levels

    def test_determine_risk_levels_kmeans_count_too_small(self):
        """測試數量不足時使用固定門檻"""
        from services.risk_service import RiskService

        service = RiskService()

        # Only 3 scores (< KMEANS_MIN_COUNT = 4)
        impact_scores = [5.0, 15.0, 25.0]

        result = service.determine_risk_levels(impact_scores, use_kmeans=True)

        # Should use fixed thresholds
        assert result[0] == '低風險'   # 5.0
        assert result[1] == '中風險'   # 15.0
        assert result[2] == '高風險'   # 25.0

    def test_determine_risk_levels_kmeans_range_too_small(self):
        """測試範圍太小時使用固定門檻"""
        from services.risk_service import RiskService

        service = RiskService()

        # Range = 24.0 - 20.0 = 4.0 (< KMEANS_MIN_RANGE = 5.0)
        impact_scores = [20.0, 21.0, 22.0, 23.0, 24.0]

        result = service.determine_risk_levels(impact_scores, use_kmeans=True)

        # Should use fixed thresholds (all >= 20.0 → 高風險)
        for level in result.values():
            assert level == '高風險'

    def test_determine_risk_levels_kmeans_stddev_too_small(self):
        """測試標準差太小時使用固定門檻"""
        from services.risk_service import RiskService

        service = RiskService()

        # StdDev < 3.0 (similar values)
        impact_scores = [10.0, 11.0, 12.0, 13.0, 14.0]

        result = service.determine_risk_levels(impact_scores, use_kmeans=True)

        # Should use fixed thresholds (all >= 10.0 and < 20.0 → 中風險)
        for level in result.values():
            assert level == '中風險'

    def test_determine_risk_levels_use_kmeans_false(self):
        """測試明確指定不使用 KMeans"""
        from services.risk_service import RiskService

        service = RiskService()

        # Even with data that meets KMeans criteria
        impact_scores = [5.0, 10.0, 15.0, 20.0, 25.0, 30.0]

        result = service.determine_risk_levels(impact_scores, use_kmeans=False)

        # Should use fixed thresholds
        assert result[0] == '低風險'   # 5.0
        assert result[1] == '中風險'   # 10.0
        assert result[2] == '中風險'   # 15.0
        assert result[3] == '高風險'   # 20.0
        assert result[4] == '高風險'   # 25.0
        assert result[5] == '高風險'   # 30.0


class TestGetRiskLevel:
    """Test get_risk_level() method"""

    def test_get_risk_level_high(self):
        """測試高風險門檻 >= 20.0"""
        from services.risk_service import RiskService

        service = RiskService()

        assert service.get_risk_level(20.0) == '高風險'
        assert service.get_risk_level(25.0) == '高風險'
        assert service.get_risk_level(100.0) == '高風險'

    def test_get_risk_level_medium(self):
        """測試中風險門檻 10.0 <= score < 20.0"""
        from services.risk_service import RiskService

        service = RiskService()

        assert service.get_risk_level(10.0) == '中風險'
        assert service.get_risk_level(15.0) == '中風險'
        assert service.get_risk_level(19.9) == '中風險'

    def test_get_risk_level_low(self):
        """測試低風險門檻 5.0 <= score < 10.0"""
        from services.risk_service import RiskService

        service = RiskService()

        assert service.get_risk_level(5.0) == '低風險'
        assert service.get_risk_level(7.5) == '低風險'
        assert service.get_risk_level(9.9) == '低風險'

    def test_get_risk_level_ignore(self):
        """測試忽略門檻 < 5.0"""
        from services.risk_service import RiskService

        service = RiskService()

        assert service.get_risk_level(0.0) == '忽略'
        assert service.get_risk_level(2.5) == '忽略'
        assert service.get_risk_level(4.9) == '忽略'

    def test_get_risk_level_boundary_values(self):
        """測試邊界值"""
        from services.risk_service import RiskService

        service = RiskService()

        # Exact boundaries
        assert service.get_risk_level(4.99999) == '忽略'
        assert service.get_risk_level(5.0) == '低風險'
        assert service.get_risk_level(9.99999) == '低風險'
        assert service.get_risk_level(10.0) == '中風險'
        assert service.get_risk_level(19.99999) == '中風險'
        assert service.get_risk_level(20.0) == '高風險'


class TestCalculateComponentScores:
    """Test calculate_component_scores() method"""

    @pytest.mark.skip(reason="Requires SmartScoring module which loads SentenceTransformer model at import time. Should be tested in integration tests.")
    def test_calculate_component_scores_basic(self):
        """測試基本組件分數計算（需要完整模型）"""
        # This test requires:
        # - SentenceTransformer model files (paraphrase-MiniLM-L6-v2)
        # - SmartScoring functions (is_high_risk, is_escalated, is_multi_user)
        # - Full embeddings calculation
        #
        # The calculate_component_scores() method is a thin wrapper around
        # SmartScoring functions. The actual risk calculation logic is tested
        # in other test classes (TestCalculateRiskScores, etc.)
        #
        # Integration testing should verify:
        # 1. SmartScoring functions return expected scores
        # 2. Embeddings are calculated correctly
        # 3. Component scores integrate properly with risk calculation
        pass


class TestCalculateFrequencyComponents:
    """Test calculate_frequency_components() method"""

    def test_calculate_frequency_components_normal(self):
        """測試正常頻率組件計算"""
        from services.risk_service import RiskService

        service = RiskService()

        result = service.calculate_frequency_components(
            component_count=8,
            component_max=10,
            entity_count=5,
            time_cluster_count=3
        )

        # component_freq = 8 / 10 = 0.8
        assert result["component_freq"] == 0.8

        # entity_count >= 5 → freq = 3
        assert result["entity_freq"] == 3

        # time_cluster_count >= 3 → score = 3
        assert result["time_cluster_score"] == 3

    def test_calculate_frequency_components_role_thresholds(self):
        """測試 entity_freq 各門檻"""
        from services.risk_service import RiskService

        service = RiskService()

        # entity_count >= 5
        result1 = service.calculate_frequency_components(5, 10, 5, 1)
        assert result1["entity_freq"] == 3

        # 3 <= entity_count < 5
        result2 = service.calculate_frequency_components(5, 10, 4, 1)
        assert result2["entity_freq"] == 2

        # entity_count == 2
        result3 = service.calculate_frequency_components(5, 10, 2, 1)
        assert result3["entity_freq"] == 1

        # entity_count < 2
        result4 = service.calculate_frequency_components(5, 10, 1, 1)
        assert result4["entity_freq"] == 0

    def test_calculate_frequency_components_time_thresholds(self):
        """測試 time_cluster_score 各門檻"""
        from services.risk_service import RiskService

        service = RiskService()

        # time_cluster_count >= 3
        result1 = service.calculate_frequency_components(5, 10, 1, 3)
        assert result1["time_cluster_score"] == 3

        # time_cluster_count == 2
        result2 = service.calculate_frequency_components(5, 10, 1, 2)
        assert result2["time_cluster_score"] == 2

        # time_cluster_count < 2
        result3 = service.calculate_frequency_components(5, 10, 1, 1)
        assert result3["time_cluster_score"] == 1

    def test_calculate_frequency_components_config_item_max_zero(self):
        """測試 component_max 為零"""
        from services.risk_service import RiskService

        service = RiskService()

        result = service.calculate_frequency_components(
            component_count=5,
            component_max=0,  # Avoid division by zero
            entity_count=1,
            time_cluster_count=1
        )

        # Should return 0 when max is 0
        assert result["component_freq"] == 0

    def test_calculate_frequency_components_all_zero(self):
        """測試全為零的情況"""
        from services.risk_service import RiskService

        service = RiskService()

        result = service.calculate_frequency_components(
            component_count=0,
            component_max=10,
            entity_count=0,
            time_cluster_count=0
        )

        assert result["component_freq"] == 0.0
        assert result["entity_freq"] == 0
        assert result["time_cluster_score"] == 1  # Minimum is 1


class TestNormalizeScores:
    """Test normalize_scores() method"""

    def test_normalize_scores_typical(self):
        """測試典型分數正規化"""
        from services.risk_service import RiskService

        service = RiskService()

        result = service.normalize_scores(
            severity_score=70.0,
            frequency_score=16.0,
            impact_score=72.0
        )

        # severity: 70 / 10 = 7.0
        assert result["severityScoreNorm"] == 7.0

        # frequency: 16 / 20 = 0.8
        assert result["frequencyScoreNorm"] == 0.8

        # impact: 72 / 30 = 2.4
        assert result["impactScoreNorm"] == 2.4

    def test_normalize_scores_zero(self):
        """測試零分數正規化"""
        from services.risk_service import RiskService

        service = RiskService()

        result = service.normalize_scores(
            severity_score=0.0,
            frequency_score=0.0,
            impact_score=0.0
        )

        assert result["severityScoreNorm"] == 0.0
        assert result["frequencyScoreNorm"] == 0.0
        assert result["impactScoreNorm"] == 0.0

    def test_normalize_scores_max_values(self):
        """測試最大值正規化"""
        from services.risk_service import RiskService

        service = RiskService()

        result = service.normalize_scores(
            severity_score=100.0,
            frequency_score=40.0,
            impact_score=108.0
        )

        # severity: 100 / 10 = 10.0
        assert result["severityScoreNorm"] == 10.0

        # frequency: 40 / 20 = 2.0
        assert result["frequencyScoreNorm"] == 2.0

        # impact: 108 / 30 = 3.6
        assert result["impactScoreNorm"] == 3.6

    def test_normalize_scores_rounding(self):
        """測試分數四捨五入到小數點後兩位"""
        from services.risk_service import RiskService

        service = RiskService()

        result = service.normalize_scores(
            severity_score=33.333,
            frequency_score=17.777,
            impact_score=55.555
        )

        # severity: 33.333 / 10 = 3.33 (rounded)
        assert result["severityScoreNorm"] == 3.33

        # frequency: 17.777 / 20 = 0.89 (rounded)
        assert result["frequencyScoreNorm"] == 0.89

        # impact: 55.555 / 30 = 1.85 (rounded)
        assert result["impactScoreNorm"] == 1.85


class TestRiskServiceConfiguration:
    """Test RiskService configuration and constants"""

    def test_kmeans_thresholds(self):
        """測試 KMeans 門檻常數"""
        from services.risk_service import RiskService

        service = RiskService()

        assert service.KMEANS_MIN_COUNT == 4
        assert service.KMEANS_MIN_RANGE == 5.0
        assert service.KMEANS_MIN_STDDEV == 3.0

    def test_fixed_risk_thresholds(self):
        """測試固定風險門檻常數"""
        from services.risk_service import RiskService

        service = RiskService()

        assert service.HIGH_RISK_THRESHOLD == 20.0
        assert service.MEDIUM_RISK_THRESHOLD == 10.0
        assert service.LOW_RISK_THRESHOLD == 5.0


class TestEdgeCases:
    """Test edge cases"""

    def test_calculate_risk_scores_negative_values(self):
        """測試負數輸入（雖然正常情況不應該有）"""
        from services.risk_service import RiskService

        service = RiskService()

        # Negative values should still calculate correctly
        severity, frequency, impact = service.calculate_risk_scores(
            keyword_score=-5.0,
            user_impact_score=-3.0,
            escalation_score=-2.0,
            component_freq=-0.5,
            entity_freq=-1.0,
            time_cluster_score=-1.0
        )

        # Should still calculate (though negative)
        assert isinstance(severity, float)
        assert isinstance(frequency, float)
        assert isinstance(impact, float)

    def test_determine_risk_levels_single_value(self):
        """測試單一分數"""
        from services.risk_service import RiskService

        service = RiskService()

        # Single value (count < 4, will use fixed threshold)
        result = service.determine_risk_levels([15.0], use_kmeans=True)

        assert result[0] == '中風險'

    def test_determine_risk_levels_all_same_values(self):
        """測試所有分數相同"""
        from services.risk_service import RiskService

        service = RiskService()

        # All same values (stddev = 0, will use fixed threshold)
        impact_scores = [10.0, 10.0, 10.0, 10.0, 10.0]
        result = service.determine_risk_levels(impact_scores, use_kmeans=True)

        # All should be 中風險
        for level in result.values():
            assert level == '中風險'


class TestIntegrationScenarios:
    """Test real-world scenarios"""

    def test_full_risk_assessment_workflow(self):
        """測試完整風險評估流程"""
        from services.risk_service import RiskService

        service = RiskService()

        # Step 1: Calculate component scores (mocked)
        keyword_score = 8.0
        user_impact_score = 5.0
        escalation_score = 3.0

        # Step 2: Calculate frequency components
        freq_components = service.calculate_frequency_components(
            component_count=8,
            component_max=10,
            entity_count=5,
            time_cluster_count=3
        )

        # Step 3: Calculate risk scores
        severity, frequency, impact = service.calculate_risk_scores(
            keyword_score=keyword_score,
            user_impact_score=user_impact_score,
            escalation_score=escalation_score,
            component_freq=freq_components["component_freq"],
            entity_freq=freq_components["entity_freq"],
            time_cluster_score=freq_components["time_cluster_score"]
        )

        # Step 4: Normalize scores
        normalized = service.normalize_scores(severity, frequency, impact)

        # Step 5: Determine risk level
        risk_level = service.get_risk_level(impact)

        # Assertions
        assert severity > 0
        assert frequency > 0
        assert impact > 0
        assert normalized["severityScoreNorm"] > 0
        assert normalized["frequencyScoreNorm"] > 0
        assert normalized["impactScoreNorm"] > 0
        assert risk_level in {'高風險', '中風險', '低風險', '忽略'}

    def test_batch_risk_assessment(self):
        """測試批次風險評估"""
        from services.risk_service import RiskService

        service = RiskService()

        # Simulate batch of tickets with different impact scores
        impact_scores = [
            5.0,   # 低風險
            10.0,  # 中風險
            15.0,  # 中風險
            20.0,  # 高風險
            25.0,  # 高風險
            30.0   # 高風險
        ]

        # Determine risk levels for entire batch
        risk_levels = service.determine_risk_levels(impact_scores, use_kmeans=False)

        # Verify all tickets processed
        assert len(risk_levels) == 6

        # Verify expected risk levels with fixed thresholds
        assert risk_levels[0] == '低風險'
        assert risk_levels[1] == '中風險'
        assert risk_levels[2] == '中風險'
        assert risk_levels[3] == '高風險'
        assert risk_levels[4] == '高風險'
        assert risk_levels[5] == '高風險'
