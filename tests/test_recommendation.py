"""Tests for recommendation generation and output structure."""

import pytest

from strategy_engine.schemas.snapshot import StrategySnapshot
from strategy_engine.schemas.recommendation import StrategyRecommendation, Priority
from strategy_engine.engine.evaluator import StrategyEvaluator
from strategy_engine.governance.shadow_mode import ShadowModeRunner


class TestRecommendationGeneration:
    """Tests for recommendation generation."""

    def test_recommendations_bounded(self, predatory_snapshot):
        """Recommendations should be bounded to max 5."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(predatory_snapshot)

        assert len(result.recommendations) <= 5

    def test_recommendations_prioritized(self, predatory_snapshot):
        """Recommendations should be sorted by priority."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(predatory_snapshot)

        if len(result.recommendations) > 1:
            priority_order = {
                Priority.URGENT: 0,
                Priority.HIGH: 1,
                Priority.MEDIUM: 2,
                Priority.LOW: 3,
            }
            priorities = [priority_order[r.priority] for r in result.recommendations]
            assert priorities == sorted(priorities)

    def test_recommendations_have_required_fields(self, predatory_snapshot):
        """Recommendations should have all required fields."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(predatory_snapshot)

        for rec in result.recommendations:
            assert rec.action_id is not None
            assert rec.priority is not None
            assert rec.action is not None
            assert rec.rationale is not None
            assert rec.expected_impact is not None
            assert rec.risk_if_ignored is not None
            assert rec.requires_approval is True  # All require approval
            assert rec.suggested_timeline is not None

    def test_no_recommendations_healthy_snapshot(self, healthy_casual_snapshot):
        """Healthy snapshot may have few or no recommendations."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(healthy_casual_snapshot)

        # Healthy snapshots should have minimal recommendations
        # (may have some optimization suggestions)
        assert len(result.recommendations) <= 2

    def test_recommendations_from_antipatterns(self, predatory_snapshot):
        """Detected anti-patterns should generate recommendations."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(predatory_snapshot)

        # Predatory snapshot has anti-patterns, so should have recommendations
        assert len(result.recommendations) > 0


class TestOutputStructure:
    """Tests for output structure and determinism."""

    def test_output_has_required_fields(self, healthy_casual_snapshot):
        """Output should have all required fields."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(healthy_casual_snapshot)

        # Identification
        assert result.evaluation_id is not None
        assert result.timestamp is not None
        assert result.ruleset_version is not None
        assert result.game_id == healthy_casual_snapshot.game_id

        # Posture
        assert result.current_posture is not None
        assert 0 <= result.current_posture.health_score <= 100
        assert result.current_posture.risk_level is not None

        # Confidence
        assert result.confidence is not None
        assert 0 <= result.confidence.score <= 100
        assert result.confidence.calibration_note is not None

        # Explanation trace
        assert result.explanation_trace is not None
        assert len(result.explanation_trace) > 0

    def test_posture_components_sum_correctly(self, healthy_casual_snapshot):
        """Posture component scores should sum to health score."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(healthy_casual_snapshot)

        component_sum = (
            result.current_posture.retention_score
            + result.current_posture.monetization_score
            + result.current_posture.trust_score
            + result.current_posture.economy_score
        )

        assert abs(result.current_posture.health_score - component_sum) < 0.1

    def test_shadow_mode_flag(self, healthy_casual_snapshot):
        """Shadow mode should be correctly flagged."""
        # Regular evaluation
        evaluator = StrategyEvaluator(shadow_mode=False)
        result = evaluator.evaluate(healthy_casual_snapshot)
        assert result.shadow_mode is False

        # Shadow mode evaluation
        runner = ShadowModeRunner()
        shadow_result = runner.evaluate(healthy_casual_snapshot)
        assert shadow_result.shadow_mode is True

    def test_output_determinism(self, healthy_casual_snapshot):
        """Same input should produce deterministic output."""
        evaluator = StrategyEvaluator()

        result1 = evaluator.evaluate(healthy_casual_snapshot)
        result2 = evaluator.evaluate(healthy_casual_snapshot)

        # Core values should be identical
        assert result1.current_posture.health_score == result2.current_posture.health_score
        assert result1.current_posture.risk_level == result2.current_posture.risk_level
        assert len(result1.detected_antipatterns) == len(result2.detected_antipatterns)
        assert len(result1.recommendations) == len(result2.recommendations)

        # Anti-pattern IDs should match
        ids1 = sorted([ap.pattern_id for ap in result1.detected_antipatterns])
        ids2 = sorted([ap.pattern_id for ap in result2.detected_antipatterns])
        assert ids1 == ids2

    def test_determinism_validation(self, healthy_casual_snapshot):
        """Shadow mode determinism validation should pass."""
        runner = ShadowModeRunner()
        validation = runner.validate_determinism(healthy_casual_snapshot, iterations=3)

        assert validation["is_deterministic"] is True
        assert validation["iterations"] == 3

    def test_audit_logs_generated(self, healthy_casual_snapshot):
        """Evaluation should generate audit logs."""
        evaluator = StrategyEvaluator()
        evaluator.evaluate(healthy_casual_snapshot)

        logs = evaluator.get_audit_logs()
        assert len(logs) > 0

        # Should have at least start and complete logs
        actions = [log.action.value for log in logs]
        assert "evaluation_started" in actions
        assert "evaluation_completed" in actions

    def test_explanation_trace_steps(self, healthy_casual_snapshot):
        """Explanation trace should have meaningful steps."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(healthy_casual_snapshot)

        for step in result.explanation_trace:
            assert step.step_number > 0
            assert step.component is not None
            assert step.operation is not None
            assert step.inputs is not None
            assert step.output is not None

    def test_confidence_calibration(self, healthy_casual_snapshot):
        """Confidence should include calibration note."""
        evaluator = StrategyEvaluator()
        result = evaluator.evaluate(healthy_casual_snapshot)

        assert result.confidence.calibration_note is not None
        assert len(result.confidence.calibration_note) > 0
        assert result.confidence.data_completeness == 100.0  # All required fields present

    def test_ai_narrative_disabled_by_default(self, healthy_casual_snapshot):
        """AI narrative should be disabled by default."""
        evaluator = StrategyEvaluator(enable_ai_narrative=False)
        result = evaluator.evaluate(healthy_casual_snapshot)

        assert result.ai_narrative is None
        assert result.ai_questions is None

    def test_ai_narrative_when_enabled(self, healthy_casual_snapshot):
        """AI narrative should be generated when enabled."""
        evaluator = StrategyEvaluator(enable_ai_narrative=True)
        result = evaluator.evaluate(healthy_casual_snapshot)

        assert result.ai_narrative is not None
        assert len(result.ai_narrative) > 0


class TestShadowModeComparison:
    """Tests for shadow mode comparison functionality."""

    def test_comparison_structure(self, healthy_casual_snapshot):
        """Comparison should have expected structure."""
        runner = ShadowModeRunner()
        comparison = runner.compare_with_production(healthy_casual_snapshot)

        assert "health_score" in comparison
        assert "shadow" in comparison["health_score"]
        assert "production" in comparison["health_score"]
        assert "difference" in comparison["health_score"]

        assert "risk_level" in comparison
        assert "antipatterns" in comparison
        assert "recommendations" in comparison

    def test_batch_shadow_test(self, healthy_casual_snapshot, predatory_snapshot):
        """Batch shadow test should work with multiple snapshots."""
        runner = ShadowModeRunner()
        result = runner.batch_shadow_test([healthy_casual_snapshot, predatory_snapshot])

        assert result["total_snapshots"] == 2
        assert result["shadow_mode"] is True
        assert "statistics" in result
        assert "results" in result
        assert len(result["results"]) == 2
