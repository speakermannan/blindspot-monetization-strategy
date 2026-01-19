"""Tests for anti-pattern detection."""

import pytest

from strategy_engine.schemas.snapshot import (
    GameArchetype,
    LifecycleStage,
    RetentionMetrics,
    StrategySnapshot,
    TrustPosture,
)
from strategy_engine.engine.antipatterns import AntipatternDetector, AntipatternId


class TestAntipatternDetector:
    """Tests for AntipatternDetector."""

    def test_no_antipatterns_healthy_snapshot(self, healthy_casual_snapshot):
        """Healthy snapshot should have no anti-patterns."""
        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(healthy_casual_snapshot)

        assert len(antipatterns) == 0

    def test_predatory_loop_detection(self, predatory_snapshot):
        """Predatory loop should be detected."""
        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(predatory_snapshot)

        pattern_ids = [ap.pattern_id for ap in antipatterns]
        assert AntipatternId.PREDATORY_LOOP.value in pattern_ids

    def test_whale_dependency_detection(self, whale_dependent_snapshot):
        """Whale dependency should be detected."""
        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(whale_dependent_snapshot)

        pattern_ids = [ap.pattern_id for ap in antipatterns]
        assert AntipatternId.WHALE_DEPENDENCY.value in pattern_ids

    def test_excessive_friction_detection(self, excessive_friction_snapshot):
        """Excessive friction should be detected."""
        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(excessive_friction_snapshot)

        pattern_ids = [ap.pattern_id for ap in antipatterns]
        assert AntipatternId.EXCESSIVE_FRICTION.value in pattern_ids

    def test_aggressive_monetization_early_detection(self):
        """Aggressive monetization in soft launch should be detected."""
        snapshot = StrategySnapshot(
            game_id="test-aggressive-early",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.SOFT_LAUNCH,
            trust_posture=TrustPosture.BALANCED,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=30.0,
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.0,
            complaint_rate=0.5,
            offer_frequency_daily=8.0,  # Too high for soft launch
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(snapshot)

        pattern_ids = [ap.pattern_id for ap in antipatterns]
        assert AntipatternId.AGGRESSIVE_MONETIZATION_EARLY.value in pattern_ids

    def test_reward_imbalance_detection(self):
        """Reward imbalance should be detected."""
        snapshot = StrategySnapshot(
            game_id="test-reward-imbalance",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.MATURITY,
            trust_posture=TrustPosture.BALANCED,
            arpdau=0.20,
            payer_conversion_rate=15.0,  # Very high conversion
            whale_share_pct=40.0,
            retention=RetentionMetrics(d1=35.0, d7=12.0, d30=4.0),  # Poor D7
            refund_rate=1.5,
            complaint_rate=0.8,
            offer_frequency_daily=5.0,
            friction_score=6.0,
            avg_session_length_min=8.0,
            economy_inflation_index=1.05,
        )

        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(snapshot)

        pattern_ids = [ap.pattern_id for ap in antipatterns]
        assert AntipatternId.REWARD_IMBALANCE.value in pattern_ids

    def test_economy_hyperinflation_detection(self):
        """Economy hyperinflation should be detected."""
        snapshot = StrategySnapshot(
            game_id="test-hyperinflation",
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
            economy_inflation_index=1.35,  # Very high inflation
        )

        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(snapshot)

        pattern_ids = [ap.pattern_id for ap in antipatterns]
        assert AntipatternId.ECONOMY_HYPERINFLATION.value in pattern_ids

    def test_context_requirements_respected(self):
        """Anti-patterns with context requirements should only trigger in correct context."""
        # Aggressive monetization early should NOT trigger in maturity
        snapshot = StrategySnapshot(
            game_id="test-context",
            archetype=GameArchetype.CASUAL,
            lifecycle_stage=LifecycleStage.MATURITY,  # Not soft launch
            trust_posture=TrustPosture.BALANCED,
            arpdau=0.10,
            payer_conversion_rate=3.0,
            whale_share_pct=30.0,
            retention=RetentionMetrics(d1=40.0, d7=15.0, d30=5.0),
            refund_rate=1.0,
            complaint_rate=0.5,
            offer_frequency_daily=8.0,  # High, but OK for maturity
            friction_score=5.0,
            avg_session_length_min=10.0,
            economy_inflation_index=1.0,
        )

        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(snapshot)

        pattern_ids = [ap.pattern_id for ap in antipatterns]
        assert AntipatternId.AGGRESSIVE_MONETIZATION_EARLY.value not in pattern_ids

    def test_severity_included(self, predatory_snapshot):
        """Detected anti-patterns should include severity."""
        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(predatory_snapshot)

        for ap in antipatterns:
            assert ap.severity is not None
            assert ap.severity.value in ["info", "warning", "severe", "critical"]

    def test_evidence_included(self, predatory_snapshot):
        """Detected anti-patterns should include evidence."""
        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(predatory_snapshot)

        for ap in antipatterns:
            assert ap.evidence is not None
            assert len(ap.evidence) > 0

    def test_threshold_breached_description(self, predatory_snapshot):
        """Detected anti-patterns should describe threshold breach."""
        detector = AntipatternDetector()
        antipatterns, _ = detector.detect_antipatterns(predatory_snapshot)

        for ap in antipatterns:
            assert ap.threshold_breached is not None
            assert len(ap.threshold_breached) > 0

    def test_explanation_steps_generated(self, predatory_snapshot):
        """Detection should generate explanation steps."""
        detector = AntipatternDetector()
        _, steps = detector.detect_antipatterns(predatory_snapshot)

        assert len(steps) > 0
        assert all(step.component == "AntipatternDetector" for step in steps)

    def test_determinism(self, predatory_snapshot):
        """Same input should produce identical anti-patterns."""
        detector = AntipatternDetector()

        antipatterns1, _ = detector.detect_antipatterns(predatory_snapshot)
        antipatterns2, _ = detector.detect_antipatterns(predatory_snapshot)

        ids1 = sorted([ap.pattern_id for ap in antipatterns1])
        ids2 = sorted([ap.pattern_id for ap in antipatterns2])

        assert ids1 == ids2

    def test_get_rule_definitions(self):
        """Should return all rule definitions."""
        detector = AntipatternDetector()
        rules = detector.get_rule_definitions()

        assert len(rules) > 0
        assert all("pattern_id" in r for r in rules)
        assert all("name" in r for r in rules)
        assert all("conditions" in r for r in rules)
