"""
Test SmartScoring Multi-Stage Risk Scoring Algorithm (Phase 3)

Tests for:
- Level classification (_score_to_level)
- Severity calculation (calculate_severity_level)
- Risk matrix (calculate_risk_score)
- Backward compatibility (get_legacy_score)
"""

import pytest
from unittest.mock import MagicMock, patch


class TestLevelClassification:
    """Test Stage 2: Level classification thresholds"""

    def test_score_to_level_high(self):
        """測試高風險閾值 (> 0.7)"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        assert engine._score_to_level(0.8) == "HIGH"
        assert engine._score_to_level(0.9) == "HIGH"
        assert engine._score_to_level(1.0) == "HIGH"

    def test_score_to_level_medium(self):
        """測試中風險閾值 (0.4 < score <= 0.7)"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        assert engine._score_to_level(0.5) == "MEDIUM"
        assert engine._score_to_level(0.6) == "MEDIUM"
        assert engine._score_to_level(0.7) == "MEDIUM"

    def test_score_to_level_low(self):
        """測試低風險閾值 (<= 0.4)"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        assert engine._score_to_level(0.0) == "LOW"
        assert engine._score_to_level(0.2) == "LOW"
        assert engine._score_to_level(0.4) == "LOW"

    def test_score_to_level_boundary(self):
        """測試邊界值"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        # At threshold boundaries
        assert engine._score_to_level(0.4) == "LOW"
        assert engine._score_to_level(0.41) == "MEDIUM"
        assert engine._score_to_level(0.7) == "MEDIUM"
        assert engine._score_to_level(0.71) == "HIGH"


class TestLevelToValue:
    """Test level to numeric value conversion"""

    def test_level_to_value_high(self):
        """測試 HIGH -> 3"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        assert engine._level_to_value("HIGH") == 3

    def test_level_to_value_medium(self):
        """測試 MEDIUM -> 2"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        assert engine._level_to_value("MEDIUM") == 2

    def test_level_to_value_low(self):
        """測試 LOW -> 1"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        assert engine._level_to_value("LOW") == 1

    def test_level_to_value_unknown(self):
        """測試未知等級預設為 1"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        assert engine._level_to_value("UNKNOWN") == 1
        assert engine._level_to_value("") == 1


class TestRiskMatrix:
    """Test Stage 5: Risk matrix lookup"""

    def test_risk_matrix_low_low(self):
        """測試 LOW-LOW -> 1"""
        from SmartScoring import ScoringEngine

        assert ScoringEngine.RISK_MATRIX[("LOW", "LOW")] == 1

    def test_risk_matrix_high_high(self):
        """測試 HIGH-HIGH -> 4 (CRITICAL)"""
        from SmartScoring import ScoringEngine

        assert ScoringEngine.RISK_MATRIX[("HIGH", "HIGH")] == 4

    def test_risk_matrix_medium_medium(self):
        """測試 MEDIUM-MEDIUM -> 3"""
        from SmartScoring import ScoringEngine

        assert ScoringEngine.RISK_MATRIX[("MEDIUM", "MEDIUM")] == 3

    def test_risk_matrix_asymmetric(self):
        """測試矩陣對稱性"""
        from SmartScoring import ScoringEngine

        # LOW-HIGH and HIGH-LOW should both be 2
        assert ScoringEngine.RISK_MATRIX[("LOW", "HIGH")] == 2
        assert ScoringEngine.RISK_MATRIX[("HIGH", "LOW")] == 2


class TestRiskLevels:
    """Test risk level name mappings"""

    def test_risk_levels_english(self):
        """測試英文風險等級"""
        from SmartScoring import ScoringEngine

        assert ScoringEngine.RISK_LEVELS[1] == "LOW"
        assert ScoringEngine.RISK_LEVELS[2] == "MEDIUM"
        assert ScoringEngine.RISK_LEVELS[3] == "HIGH"
        assert ScoringEngine.RISK_LEVELS[4] == "CRITICAL"

    def test_risk_levels_chinese(self):
        """測試中文風險等級"""
        from SmartScoring import ScoringEngine

        assert ScoringEngine.RISK_LEVELS_CN[1] == "低風險"
        assert ScoringEngine.RISK_LEVELS_CN[2] == "中風險"
        assert ScoringEngine.RISK_LEVELS_CN[3] == "高風險"
        assert ScoringEngine.RISK_LEVELS_CN[4] == "極高風險"


class TestCalculateSeverityLevel:
    """Test Stage 3: Severity calculation"""

    @patch.object(__import__('SmartScoring').ScoringEngine, '_ensure_models_loaded')
    @patch.object(__import__('SmartScoring').ScoringEngine, 'is_high_risk')
    @patch.object(__import__('SmartScoring').ScoringEngine, 'is_escalated')
    @patch.object(__import__('SmartScoring').ScoringEngine, 'is_multi_user')
    def test_calculate_severity_level_high(
        self, mock_multi, mock_esc, mock_risk, mock_load
    ):
        """測試高嚴重性 (所有指標都高)"""
        from SmartScoring import ScoringEngine

        mock_risk.return_value = 1.0  # HIGH
        mock_esc.return_value = 1.0   # HIGH
        mock_multi.return_value = 1.0  # HIGH

        engine = ScoringEngine()
        level, details = engine.calculate_severity_level("Critical system failure")

        assert level == "HIGH"
        assert details["threat"]["level"] == "HIGH"
        assert details["priority"]["level"] == "HIGH"
        assert details["scope"]["level"] == "HIGH"

    @patch.object(__import__('SmartScoring').ScoringEngine, '_ensure_models_loaded')
    @patch.object(__import__('SmartScoring').ScoringEngine, 'is_high_risk')
    @patch.object(__import__('SmartScoring').ScoringEngine, 'is_escalated')
    @patch.object(__import__('SmartScoring').ScoringEngine, 'is_multi_user')
    def test_calculate_severity_level_low(
        self, mock_multi, mock_esc, mock_risk, mock_load
    ):
        """測試低嚴重性 (所有指標都低)"""
        from SmartScoring import ScoringEngine

        mock_risk.return_value = 0.0  # LOW
        mock_esc.return_value = 0.0   # LOW
        mock_multi.return_value = 0.0  # LOW

        engine = ScoringEngine()
        level, details = engine.calculate_severity_level("Minor UI issue")

        assert level == "LOW"
        assert details["threat"]["level"] == "LOW"
        assert details["priority"]["level"] == "LOW"
        assert details["scope"]["level"] == "LOW"


class TestCalculateRiskScore:
    """Test Stage 5: Multi-stage risk scoring"""

    @patch.object(__import__('SmartScoring').ScoringEngine, 'calculate_severity_level')
    @patch.object(__import__('SmartScoring').ScoringEngine, '_ensure_models_loaded')
    def test_calculate_risk_score_high_risk(self, mock_load, mock_severity):
        """測試高風險案例"""
        from SmartScoring import ScoringEngine

        # Setup mocks
        mock_severity.return_value = ("HIGH", {
            "threat": {"score": 1.0, "level": "HIGH"},
            "priority": {"score": 1.0, "level": "HIGH"},
            "scope": {"score": 1.0, "level": "HIGH"},
            "severity_value": 3.0
        })

        engine = ScoringEngine()
        result = engine.calculate_risk_score(
            "System completely down",
            {
                "component_freq": 0.9,
                "entity_freq": 0.9,
                "temporal_cluster": 0.9
            }
        )

        assert result["risk_level"] in ["HIGH", "CRITICAL"]
        assert result["final_score"] >= 75

    @patch.object(__import__('SmartScoring').ScoringEngine, 'calculate_severity_level')
    @patch.object(__import__('SmartScoring').ScoringEngine, '_ensure_models_loaded')
    def test_calculate_risk_score_low_risk(self, mock_load, mock_severity):
        """測試低風險案例"""
        from SmartScoring import ScoringEngine

        mock_severity.return_value = ("LOW", {
            "threat": {"score": 0.0, "level": "LOW"},
            "priority": {"score": 0.0, "level": "LOW"},
            "scope": {"score": 0.0, "level": "LOW"},
            "severity_value": 1.0
        })

        engine = ScoringEngine()
        result = engine.calculate_risk_score(
            "Minor UI glitch",
            {
                "component_freq": 0.1,
                "entity_freq": 0.1,
                "temporal_cluster": 0.1
            }
        )

        assert result["risk_level"] == "LOW"
        assert result["final_score"] == 25

    @patch.object(__import__('SmartScoring').ScoringEngine, 'calculate_severity_level')
    @patch.object(__import__('SmartScoring').ScoringEngine, '_ensure_models_loaded')
    def test_calculate_risk_score_default_frequency(self, mock_load, mock_severity):
        """測試無頻率數據時使用預設值"""
        from SmartScoring import ScoringEngine

        mock_severity.return_value = ("MEDIUM", {
            "threat": {"score": 0.5, "level": "MEDIUM"},
            "priority": {"score": 0.5, "level": "MEDIUM"},
            "scope": {"score": 0.5, "level": "MEDIUM"},
            "severity_value": 2.0
        })

        engine = ScoringEngine()
        result = engine.calculate_risk_score("Some issue")

        # With no frequency_data, defaults to 0.5 (MEDIUM)
        assert result["frequency"]["value"] == 0.5
        assert result["frequency"]["level"] == "MEDIUM"

    @patch.object(__import__('SmartScoring').ScoringEngine, 'calculate_severity_level')
    @patch.object(__import__('SmartScoring').ScoringEngine, '_ensure_models_loaded')
    def test_calculate_risk_score_output_format(self, mock_load, mock_severity):
        """測試輸出格式包含所有必要欄位"""
        from SmartScoring import ScoringEngine

        mock_severity.return_value = ("MEDIUM", {
            "threat": {"score": 0.5, "level": "MEDIUM"},
            "priority": {"score": 0.5, "level": "MEDIUM"},
            "scope": {"score": 0.5, "level": "MEDIUM"},
            "severity_value": 2.0
        })

        engine = ScoringEngine()
        result = engine.calculate_risk_score("Test issue")

        # Check required fields
        assert "final_score" in result
        assert "risk_level" in result
        assert "risk_level_cn" in result
        assert "severity" in result
        assert "frequency" in result
        assert "explanation" in result

        # Check nested fields
        assert "level" in result["severity"]
        assert "details" in result["severity"]
        assert "level" in result["frequency"]
        assert "value" in result["frequency"]


class TestGetLegacyScore:
    """Test backward compatibility function"""

    @patch.object(__import__('SmartScoring').ScoringEngine, 'calculate_risk_score')
    def test_get_legacy_score_conversion(self, mock_calc):
        """測試轉換為 0~1 範圍"""
        from SmartScoring import ScoringEngine

        mock_calc.return_value = {"final_score": 75}

        engine = ScoringEngine()
        result = engine.get_legacy_score("Test")

        assert result == 0.75

    @patch.object(__import__('SmartScoring').ScoringEngine, 'calculate_risk_score')
    def test_get_legacy_score_range(self, mock_calc):
        """測試各種分數的轉換"""
        from SmartScoring import ScoringEngine
        engine = ScoringEngine()

        test_cases = [
            (25, 0.25),
            (50, 0.50),
            (75, 0.75),
            (100, 1.0),
            (0, 0.0)
        ]

        for score, expected in test_cases:
            mock_calc.return_value = {"final_score": score}
            result = engine.get_legacy_score("Test")
            assert result == expected, f"Expected {expected} for score {score}"


class TestModuleLevelAPI:
    """Test module-level API functions"""

    @patch('SmartScoring._get_engine')
    def test_calculate_risk_score_api(self, mock_get_engine):
        """測試模組級別 calculate_risk_score 函數"""
        from SmartScoring import calculate_risk_score

        mock_engine = MagicMock()
        mock_engine.calculate_risk_score.return_value = {"final_score": 50}
        mock_get_engine.return_value = mock_engine

        result = calculate_risk_score("Test text")

        mock_engine.calculate_risk_score.assert_called_once_with("Test text", None)
        assert result == {"final_score": 50}

    @patch('SmartScoring._get_engine')
    def test_calculate_severity_level_api(self, mock_get_engine):
        """測試模組級別 calculate_severity_level 函數"""
        from SmartScoring import calculate_severity_level

        mock_engine = MagicMock()
        mock_engine.calculate_severity_level.return_value = ("HIGH", {})
        mock_get_engine.return_value = mock_engine

        result = calculate_severity_level("Test text")

        mock_engine.calculate_severity_level.assert_called_once_with("Test text")
        assert result == ("HIGH", {})

    @patch('SmartScoring._get_engine')
    def test_get_legacy_score_api(self, mock_get_engine):
        """測試模組級別 get_legacy_score 函數"""
        from SmartScoring import get_legacy_score

        mock_engine = MagicMock()
        mock_engine.get_legacy_score.return_value = 0.75
        mock_get_engine.return_value = mock_engine

        result = get_legacy_score("Test text")

        mock_engine.get_legacy_score.assert_called_once_with("Test text", None)
        assert result == 0.75


class TestRiskServiceIntegration:
    """Test RiskService integration with new algorithm"""

    @patch('SmartScoring.calculate_risk_score')
    def test_calculate_risk_with_new_algorithm(self, mock_calc):
        """測試 RiskService 整合新算法"""
        from services.risk_service import RiskService

        mock_calc.return_value = {
            "final_score": 75,
            "risk_level": "HIGH",
            "risk_level_cn": "高風險",
            "severity": {
                "level": "HIGH",
                "details": {"severity_value": 2.7}
            },
            "frequency": {
                "level": "MEDIUM",
                "value": 0.5
            },
            "explanation": "Test explanation"
        }

        service = RiskService()
        result = service.calculate_risk_with_new_algorithm("Test text")

        # Check new fields
        assert result["final_score"] == 75
        assert result["risk_level"] == "HIGH"
        assert result["risk_level_cn"] == "高風險"

        # Check legacy fields
        assert result["impactScore"] == 75
        assert result["riskLevel"] == "高風險"

    @patch('SmartScoring.calculate_risk_score')
    def test_risk_level_mapping_critical_to_high(self, mock_calc):
        """測試 CRITICAL 映射到 高風險"""
        from services.risk_service import RiskService

        mock_calc.return_value = {
            "final_score": 100,
            "risk_level": "CRITICAL",
            "risk_level_cn": "極高風險",
            "severity": {
                "level": "HIGH",
                "details": {"severity_value": 3.0}
            },
            "frequency": {
                "level": "HIGH",
                "value": 0.9
            },
            "explanation": "Critical issue"
        }

        service = RiskService()
        result = service.calculate_risk_with_new_algorithm("Critical issue")

        assert result["risk_level"] == "CRITICAL"
        assert result["riskLevel"] == "高風險"  # Legacy mapping

    @patch('SmartScoring.calculate_risk_score')
    def test_risk_level_mapping_low_to_low(self, mock_calc):
        """測試 LOW 映射到 低風險"""
        from services.risk_service import RiskService

        mock_calc.return_value = {
            "final_score": 25,
            "risk_level": "LOW",
            "risk_level_cn": "低風險",
            "severity": {
                "level": "LOW",
                "details": {"severity_value": 1.0}
            },
            "frequency": {
                "level": "LOW",
                "value": 0.1
            },
            "explanation": "Minor issue"
        }

        service = RiskService()
        result = service.calculate_risk_with_new_algorithm("Minor issue")

        assert result["risk_level"] == "LOW"
        assert result["riskLevel"] == "低風險"
