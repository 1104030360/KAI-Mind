"""
Risk Service
風險評估服務

Handles:
- Risk score calculation (severity + frequency)
- Risk level determination (KMeans clustering vs fixed thresholds)
- High-risk keyword detection
- Multi-user impact assessment
- Escalation detection

Following Linus philosophy:
- Simple: Extract risk logic from Analysis.py
- Practical: Maintain same scoring algorithm
- No breaking changes: Keep same output format
"""

import numpy as np
import math
from typing import Dict, List, Tuple, Optional
from sklearn.cluster import KMeans

from core import log_info, log_error, LogContext


class RiskService:
    """
    Risk assessment service

    Responsibilities:
    - Calculate severity score (keyword + multi_user + escalation)
    - Calculate frequency score (component_freq + entity_freq + time_cluster)
    - Calculate impact score (sqrt of severity^2 + frequency^2)
    - Determine risk level (KMeans clustering or fixed threshold)
    """

    def __init__(self):
        """Initialize RiskService"""
        # KMeans clustering thresholds
        self.KMEANS_MIN_COUNT = 4
        self.KMEANS_MIN_RANGE = 5.0
        self.KMEANS_MIN_STDDEV = 3.0

        # Fixed risk thresholds (fallback)
        self.HIGH_RISK_THRESHOLD = 20.0
        self.MEDIUM_RISK_THRESHOLD = 10.0
        self.LOW_RISK_THRESHOLD = 5.0

    # ==================== Risk Score Calculation ====================

    def calculate_risk_scores(
        self,
        keyword_score: float,
        user_impact_score: float,
        escalation_score: float,
        component_freq: float,
        entity_freq: float,
        time_cluster_score: float,
        weights: Optional[Dict] = None,
        overall_weights: Optional[Dict] = None
    ) -> Tuple[float, float, float]:
        """
        Calculate severity, frequency, and impact scores

        Args:
            keyword_score: High-risk keyword score (0-10)
            user_impact_score: Multi-user impact score (0-10)
            escalation_score: Escalation score (0-10)
            component_freq: Component frequency (0-1)
            entity_freq: Entity frequency (0-3)
            time_cluster_score: Time clustering score (1-3)
            weights: Component weight configuration (optional)
                {
                    'keyword': 5.0,
                    'multi_user': 3.0,
                    'escalation': 2.0,
                    'component_freq': 5.0,
                    'entity_freq': 3.0,
                    'time_cluster': 2.0
                }
            overall_weights: Overall weight configuration (optional)
                {
                    'severityWeight': 0.6,
                    'frequencyWeight': 0.4
                }

        Returns:
            (severity_score, frequency_score, impact_score) tuple

        Formula:
            severity_score = keyword * w_keyword + user_impact * w_multi_user + escalation * w_escalation
            frequency_score = config_item * w_config_item + role_component * w_role_component + time_cluster * w_time_cluster

            If overall_weights provided:
                impact_score = severity_score * severityWeight + frequency_score * frequencyWeight
            Else (backward compatible):
                impact_score = sqrt(severity_score^2 + frequency_score^2)
        """
        # Default component weights
        default_weights = {
            'keyword': 5.0,
            'multi_user': 3.0,
            'escalation': 2.0,
            'component_freq': 5.0,
            'entity_freq': 3.0,
            'time_cluster': 2.0
        }
        weights = {**default_weights, **(weights or {})}

        # Calculate severity score (weighted sum)
        severity_score = round(
            keyword_score * weights['keyword'] +
            user_impact_score * weights['multi_user'] +
            escalation_score * weights['escalation'], 2
        )

        # Calculate frequency score (weighted sum)
        frequency_score = round(
            component_freq * weights['component_freq'] +
            entity_freq * weights['entity_freq'] +
            time_cluster_score * weights['time_cluster'], 2
        )

        # Calculate impact score (with overall weights or Euclidean distance)
        if overall_weights:
            # Use overall weights configuration
            severity_weight = overall_weights.get('severityWeight', 0.6)
            frequency_weight = overall_weights.get('frequencyWeight', 0.4)
            impact_score = round(
                severity_score * severity_weight + frequency_score * frequency_weight, 2
            )
            log_info(
                f"Impact score calculated with overall weights: "
                f"severity={severity_score} * {severity_weight} + "
                f"frequency={frequency_score} * {frequency_weight} = {impact_score}"
            )
        else:
            # Backward compatible: use Euclidean distance
            impact_score = round(math.sqrt(severity_score**2 + frequency_score**2), 2)

        return severity_score, frequency_score, impact_score

    # ==================== Risk Level Determination ====================

    def determine_risk_levels(self, impact_scores: List[float], use_kmeans: bool = True) -> Dict[int, str]:
        """
        Determine risk levels for a batch of tickets

        Args:
            impact_scores: List of impact scores
            use_kmeans: Whether to use KMeans clustering (default: True)

        Returns:
            Dictionary mapping index to risk level
            {0: '高風險', 1: '中風險', ...}

        Strategy:
            - If use_kmeans=True and data meets criteria: Use KMeans clustering (adaptive)
            - Otherwise: Use fixed thresholds

        KMeans Criteria (all must be met):
            - Count >= 4 records
            - Range >= 5.0
            - StdDev >= 3.0
        """
        if not impact_scores:
            return {}

        # Check if KMeans clustering is appropriate
        should_use_kmeans = (
            use_kmeans and
            len(impact_scores) >= self.KMEANS_MIN_COUNT and
            (max(impact_scores) - min(impact_scores)) >= self.KMEANS_MIN_RANGE and
            np.std(impact_scores) >= self.KMEANS_MIN_STDDEV
        )

        if should_use_kmeans:
            return self._determine_risk_levels_kmeans(impact_scores)
        else:
            return self._determine_risk_levels_fixed(impact_scores)

    def _determine_risk_levels_kmeans(self, impact_scores: List[float]) -> Dict[int, str]:
        """
        Determine risk levels using KMeans clustering (adaptive thresholds)

        Args:
            impact_scores: List of impact scores

        Returns:
            Dictionary mapping index to risk level
        """
        log_info(f"使用 KMeans 分群進行風險等級判定，共 {len(impact_scores)} 筆")

        # Perform KMeans clustering with 4 clusters
        kmeans = KMeans(n_clusters=4, random_state=42)
        labels = kmeans.fit_predict(np.array(impact_scores).reshape(-1, 1))
        centroids = kmeans.cluster_centers_.flatten()

        log_info(f"📌 KMeans 分群中心：{sorted(centroids, reverse=True)}")

        # Map cluster centroids to risk levels (descending order)
        label_map = {}
        for i, idx in enumerate(np.argsort(centroids)[::-1]):
            label_map[idx] = ['高風險', '中風險', '低風險', '忽略'][i]

        # Create result mapping
        result = {}
        for i, label in enumerate(labels):
            result[i] = label_map[label]

        log_info(f"✅ KMeans 分群完成")
        return result

    def _determine_risk_levels_fixed(self, impact_scores: List[float]) -> Dict[int, str]:
        """
        Determine risk levels using fixed thresholds (fallback)

        Args:
            impact_scores: List of impact scores

        Returns:
            Dictionary mapping index to risk level

        Thresholds:
            - >= 20.0: 高風險
            - >= 10.0: 中風險
            - >= 5.0: 低風險
            - < 5.0: 忽略
        """
        log_info(f"使用固定門檻進行風險等級判定，共 {len(impact_scores)} 筆")

        result = {}
        for i, score in enumerate(impact_scores):
            result[i] = self.get_risk_level(score)

        return result

    def get_risk_level(self, score: float) -> str:
        """
        Get risk level from impact score (fixed threshold)

        Args:
            score: Impact score

        Returns:
            Risk level: '高風險', '中風險', '低風險', '忽略'
        """
        if score >= self.HIGH_RISK_THRESHOLD:
            return '高風險'
        elif score >= self.MEDIUM_RISK_THRESHOLD:
            return '中風險'
        elif score >= self.LOW_RISK_THRESHOLD:
            return '低風險'
        else:
            return '忽略'

    # ==================== Component Score Calculation ====================

    def calculate_component_scores(
        self,
        text: str,
        high_risk_examples: List[str],
        high_risk_embeddings: np.ndarray,
        escalation_examples: List[str],
        escalation_embeddings: np.ndarray,
        multi_user_examples: List[str],
        multi_user_embeddings: np.ndarray
    ) -> Dict[str, float]:
        """
        Calculate component risk scores (keyword, escalation, multi-user)

        Args:
            text: Text to analyze
            high_risk_examples: High-risk example sentences
            high_risk_embeddings: High-risk embeddings
            escalation_examples: Escalation example sentences
            escalation_embeddings: Escalation embeddings
            multi_user_examples: Multi-user example sentences
            multi_user_embeddings: Multi-user embeddings

        Returns:
            {
                "keyword_score": 0.0-10.0,
                "escalation_score": 0.0-10.0,
                "user_impact_score": 0.0-10.0
            }
        """
        from SmartScoring import is_high_risk, is_escalated, is_multi_user

        keyword_score = is_high_risk(text, high_risk_examples, high_risk_embeddings)
        escalation_score = is_escalated(text, escalation_examples, escalation_embeddings)
        user_impact_score = is_multi_user(text, multi_user_examples, multi_user_embeddings)

        return {
            "keyword_score": keyword_score,
            "escalation_score": escalation_score,
            "user_impact_score": user_impact_score
        }

    # ==================== Frequency Score Calculation ====================

    def calculate_frequency_components(
        self,
        component_count: int,
        component_max: int,
        entity_count: int,
        time_cluster_count: int
    ) -> Dict[str, float]:
        """
        Calculate frequency-related components

        Args:
            component_count: Count of this component
            component_max: Maximum count among all components
            entity_count: Count of this entity
            time_cluster_count: Count of events in 24-hour window

        Returns:
            {
                "component_freq": 0.0-1.0,
                "entity_freq": 0-3,
                "time_cluster_score": 1-3
            }
        """
        # Component frequency (normalized)
        component_freq = (
            component_count / component_max
            if component_max > 0 else 0
        )

        # Entity frequency (categorical)
        if entity_count >= 5:
            entity_freq = 3
        elif entity_count >= 3:
            entity_freq = 2
        elif entity_count == 2:
            entity_freq = 1
        else:
            entity_freq = 0

        # Time cluster score (categorical)
        if time_cluster_count >= 3:
            time_cluster_score = 3
        elif time_cluster_count == 2:
            time_cluster_score = 2
        else:
            time_cluster_score = 1

        return {
            "component_freq": component_freq,
            "entity_freq": entity_freq,
            "time_cluster_score": time_cluster_score
        }

    # ==================== Normalization ====================

    def normalize_scores(self, severity_score: float, frequency_score: float, impact_score: float) -> Dict[str, float]:
        """
        Normalize scores to 0-1 range

        Args:
            severity_score: Raw severity score
            frequency_score: Raw frequency score
            impact_score: Raw impact score

        Returns:
            {
                "severityScoreNorm": 0.0-1.0,
                "frequencyScoreNorm": 0.0-1.0,
                "impactScoreNorm": 0.0-1.0
            }

        Normalization factors:
            - Severity: / 10.0 (max severity_score ≈ 100 → normalized to 10)
            - Frequency: / 20.0 (max frequency_score ≈ 40 → normalized to 2)
            - Impact: / 30.0 (max impact_score ≈ sqrt(100^2 + 40^2) ≈ 108 → normalized to ~3.6)
        """
        return {
            "severityScoreNorm": round(severity_score / 10, 2),
            "frequencyScoreNorm": round(frequency_score / 20, 2),
            "impactScoreNorm": round(impact_score / 30, 2)
        }

    # ==================== Multi-Stage Risk Scoring (Phase 3) ====================

    def calculate_risk_with_new_algorithm(
        self,
        text: str,
        frequency_data: Optional[Dict] = None
    ) -> Dict:
        """
        Calculate risk using the new multi-stage algorithm.

        Reference: CISA NCISS + OWASP Risk Rating + Risk Matrix

        Args:
            text: Text to analyze
            frequency_data: Optional frequency metrics
                {
                    "component_freq": 0.0-1.0,
                    "entity_freq": 0.0-1.0,
                    "temporal_cluster": 0.0-1.0
                }

        Returns:
            Combined format with both new and legacy fields:
            {
                # New fields (Phase 3)
                "final_score": 0, 25, 50, 75, or 100,
                "risk_level": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
                "risk_level_cn": "低風險" | "中風險" | "高風險" | "極高風險",
                "severity_details": {...},
                "frequency_details": {...},
                "explanation": "...",

                # Legacy fields (backward compatible)
                "severity": 0.0-1.0,
                "frequency": 0.0-1.0,
                "impactScore": 0-100,
                "riskLevel": "高風險" | "中風險" | "低風險" | "忽略"
            }
        """
        from SmartScoring import calculate_risk_score

        # Get new algorithm result
        new_result = calculate_risk_score(text, frequency_data)

        # Map new risk levels to Chinese legacy format
        risk_level_map = {
            "CRITICAL": "高風險",
            "HIGH": "高風險",
            "MEDIUM": "中風險",
            "LOW": "低風險"
        }
        legacy_risk_level = risk_level_map.get(new_result["risk_level"], "中風險")

        # Build combined response
        return {
            # New fields
            "final_score": new_result["final_score"],
            "risk_level": new_result["risk_level"],
            "risk_level_cn": new_result["risk_level_cn"],
            "severity_details": new_result["severity"],
            "frequency_details": new_result["frequency"],
            "explanation": new_result["explanation"],

            # Legacy fields (for backward compatibility)
            "severity": new_result["severity"]["details"]["severity_value"] / 3.0,
            "frequency": new_result["frequency"]["value"],
            "impactScore": new_result["final_score"],
            "riskLevel": legacy_risk_level
        }

    def calculate_severity_from_text(self, text: str) -> Tuple[str, Dict]:
        """
        Calculate severity level from text using new algorithm.

        Args:
            text: Text to analyze

        Returns:
            (severity_level, details_dict) tuple
        """
        from SmartScoring import calculate_severity_level
        return calculate_severity_level(text)
