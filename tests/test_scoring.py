"""Tests for the deterministic scoring engine."""

import pytest

from strategy_engine.schemas.snapshot import (
    GameArchetype,
    LifecycleStage,
    RetentionMetrics,
    StrategySnapshot,
    TrustPosture,
)
from strategy_engine.engine.scoring import HealthScorer


class TestHealthScorer:
    """Tests for HealthScorer."""

    def test_health_score_range(self, healthy_casual_snapshot):
        """Health score should be between 0 and 100."""
        scorer = HealthScorer()
        score, components, _ = scorer.calculate_health_score(healthy_casual_snapshot)

        assert 0 <= score <= 100
        assert all(0 <= c.score <= c.max_score for c in components.values())

    def test_component_scores_sum_to_total(self, healthy_casual_snapshot):
        """Component scores should sum to total health score."""
        scorer = HealthScorer()
        score, components, _ = scorer.calculate_health_score(healthy_casual_snapshot)

        component_sum = sum(c.score for c in components.values())
        assert abs(score - component_sum) < 0.01  # Allow small floating point error

    def test_healthy_snapshot_high_score(self, healthy_casual_snapshot):
        """Healthy snapshot should have high health score."""
        scorer = HealthScorer()
        score, _, _ = scorer.calculate_health_score(healthy_casual_snapshot)

        assert score >= 70  # Healthy should be at least 70

    def test_predatory_snapshot_low_score(self, predatory_snapshot):
        """Predatory snapshot should have lower health score."""
        scorer = HealthScorer()
        score, _, _ = scorer.calculate_health_score(predatory_snapshot)

        # Predatory patterns should reduce score
        assert score < 70

    def test_retention_scoring_archetype_aware(self):
        """Retention scoring should use archetype-specific thresholds."""
        scorer = HealthScorer()

        # Same retention values, different archetypes
        casual_snapshot = StrategySnapshot(
            game_id="test-casual",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.MATURITY,
            trust_posture=TrustPosture.BALANCED,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=30.0,
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.0,
            complaint_rate=0.5,
            offer_frequency_daily=4.0,
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        hardcore_snapshot = StrategySnapshot(
            game_id="test-hardcore",
            archetype=GameArchetype.HARDCORE,
            lifecycle_stage=LifecycleStage.MATURITY,
            trust_posture=TrustPosture.BALANCED,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=30.0,
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.0,
            complaint_rate=0.5,
            offer_frequency_daily=4.0,
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        _, casual_components, _ = scorer.calculate_health_score(casual_snapshot)
        _, hardcore_components, _ = scorer.calculate_health_score(hardcore_snapshot)

        # Hardcore has higher expectations, so same retention = lower score
        assert casual_components["retention"].score > hardcore_components["retention"].score

    def test_whale_share_penalty(self):
        """High whale share should reduce monetization score."""
        scorer = HealthScorer()

        low_whale = StrategySnapshot(
            game_id="test-low-whale",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.MATURITY,
            trust_posture=TrustPosture.BALANCED,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=25.0,  # Low whale share
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.0,
            complaint_rate=0.5,
            offer_frequency_daily=4.0,
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        high_whale = StrategySnapshot(
            game_id="test-high-whale",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.MATURITY,
            trust_posture=TrustPosture.BALANCED,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=70.0,  # High whale share
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.0,
            complaint_rate=0.5,
            offer_frequency_daily=4.0,
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        _, low_components, _ = scorer.calculate_health_score(low_whale)
        _, high_components, _ = scorer.calculate_health_score(high_whale)

        assert low_components["monetization"].score > high_components["monetization"].score

    def test_trust_scoring_posture_aware(self):
        """Trust scoring should use posture-specific thresholds."""
        scorer = HealthScorer()

        # Same trust metrics, different postures
        conservative = StrategySnapshot(
            game_id="test-conservative",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.MATURITY,
            trust_posture=TrustPosture.CONSERVATIVE,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=30.0,
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.5,  # Same metrics
            complaint_rate=0.8,
            offer_frequency_daily=4.0,
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        aggressive = StrategySnapshot(
            game_id="test-aggressive",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.MATURITY,
            trust_posture=TrustPosture.AGGRESSIVE,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=30.0,
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.5,  # Same metrics
            complaint_rate=0.8,
            offer_frequency_daily=4.0,
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        _, cons_components, _ = scorer.calculate_health_score(conservative)
        _, aggr_components, _ = scorer.calculate_health_score(aggressive)

        # Same metrics should score worse against conservative thresholds
        assert cons_components["trust"].score < aggr_components["trust"].score

    def test_lifecycle_fit_calculation(self, soft_launch_snapshot):
        """Lifecycle fit should be calculated correctly."""
        scorer = HealthScorer()
        fit = scorer.calculate_lifecycle_fit(soft_launch_snapshot)

        assert 0 <= fit <= 100

    def test_trust_alignment_calculation(self, healthy_casual_snapshot):
        """Trust alignment should be calculated correctly."""
        scorer = HealthScorer()
        alignment = scorer.calculate_trust_alignment(healthy_casual_snapshot)

        assert 0 <= alignment <= 100

    def test_explanation_steps_generated(self, healthy_casual_snapshot):
        """Scoring should generate explanation steps."""
        scorer = HealthScorer()
        _, _, steps = scorer.calculate_health_score(healthy_casual_snapshot)

        assert len(steps) > 0
        assert all(step.step_number > 0 for step in steps)
        assert all(step.component == "HealthScorer" for step in steps)

    def test_determinism(self, healthy_casual_snapshot):
        """Same input should produce identical output."""
        scorer = HealthScorer()

        score1, components1, _ = scorer.calculate_health_score(healthy_casual_snapshot)
        score2, components2, _ = scorer.calculate_health_score(healthy_casual_snapshot)

        assert score1 == score2
        for key in components1:
            assert components1[key].score == components2[key].score
