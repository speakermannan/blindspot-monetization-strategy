"""Tests for AI Narrative Layer.

Tests the AI adapter, validators, and integration with the evaluator.
"""

import json
import pytest

from strategy_engine.schemas.snapshot import (
    GameArchetype,
    LifecycleStage,
    RetentionMetrics,
    StrategySnapshot,
    TrustPosture,
)
from strategy_engine.schemas.ai_narrative import AIStrategyNarrative, EvidenceReference
from strategy_engine.ai_layer.adapter import (
    AIAdapter,
    MockProvider,
    create_adapter,
    AIProviderError,
)
from strategy_engine.ai_layer.validators import (
    validate_schema,
    validate_blocklist,
    validate_ai_narrative,
    BLOCKLIST_PHRASES,
    DETERMINISTIC_FIELDS,
)
from strategy_engine.engine.evaluator import StrategyEvaluator


class TestMockProvider:
    """Tests for MockProvider."""

    def test_default_response(self):
        """MockProvider returns valid default response."""
        provider = MockProvider()
        response = provider.generate("test prompt")
        data = json.loads(response)

        assert "executive_summary" in data
        assert "what_this_means" in data
        assert "evidence_trace" in data
        assert "disclaimer" in data

    def test_custom_response(self):
        """MockProvider can use custom response."""
        custom = {"executive_summary": "Custom summary for testing."}
        provider = MockProvider(response=custom)
        response = provider.generate("test prompt")
        data = json.loads(response)

        assert data["executive_summary"] == "Custom summary for testing."

    def test_model_id(self):
        """MockProvider has correct model ID."""
        provider = MockProvider()
        assert provider.model_id == "mock/test-model"


class TestSchemaValidation:
    """Tests for schema validation."""

    @staticmethod
    def _make_evidence():
        """Create a valid evidence trace for testing."""
        return [
            {
                "field_name": "health_score",
                "field_value": "75.0",
                "interpretation": "Above average health"
            }
        ]

    def test_valid_narrative(self):
        """Valid narrative passes schema validation."""
        data = {
            "executive_summary": "A" * 60,  # min 50 chars
            "what_this_means": "B" * 120,  # min 100 chars
            "evidence_trace": self._make_evidence(),
            "tradeoffs": [],
            "risks": ["Market volatility"],
            "recommended_questions": ["What trends do you see?"],
            "safe_experiments": [],
            "uncertainties": ["Segment data missing"],
            "disclaimer": "For explanation only.",
            "generated_at": "2024-01-01T00:00:00",
            "model_id": "mock/test",
            "generation_latency_ms": 100.0,
        }

        narrative, result = validate_schema(data)

        assert result.is_valid
        assert narrative is not None
        assert len(result.errors) == 0

    def test_invalid_executive_summary_too_short(self):
        """Executive summary too short fails validation."""
        data = {
            "executive_summary": "Too short",  # less than 50 chars
            "what_this_means": "B" * 120,
            "evidence_trace": self._make_evidence(),
            "tradeoffs": [],
            "risks": [],
            "recommended_questions": [],
            "safe_experiments": [],
            "uncertainties": [],
            "disclaimer": "For explanation only.",
            "generated_at": "2024-01-01T00:00:00",
            "model_id": "mock/test",
            "generation_latency_ms": 100.0,
        }

        narrative, result = validate_schema(data)

        assert not result.is_valid
        assert narrative is None
        assert any("executive_summary" in e for e in result.errors)

    def test_missing_required_field(self):
        """Missing required field fails validation."""
        data = {
            "executive_summary": "A" * 60,
            # missing what_this_means
            "evidence_trace": self._make_evidence(),
            "tradeoffs": [],
            "risks": [],
            "recommended_questions": [],
            "safe_experiments": [],
            "uncertainties": [],
            "disclaimer": "For explanation only.",
            "generated_at": "2024-01-01T00:00:00",
            "model_id": "mock/test",
            "generation_latency_ms": 100.0,
        }

        narrative, result = validate_schema(data)

        assert not result.is_valid
        assert narrative is None


class TestBlocklistValidation:
    """Tests for blocklist validation."""

    @staticmethod
    def _make_evidence():
        """Create a valid evidence trace for testing."""
        return [EvidenceReference(
            field_name="health_score",
            field_value="75.0",
            interpretation="Above average health"
        )]

    def test_clean_narrative(self):
        """Clean narrative passes blocklist validation."""
        narrative = AIStrategyNarrative(
            executive_summary="A" * 60,
            what_this_means="B" * 120,
            evidence_trace=self._make_evidence(),
            tradeoffs=[],
            risks=["Market conditions may change"],
            recommended_questions=["How does this compare historically?"],
            safe_experiments=[],
            uncertainties=["Causation unclear"],
            disclaimer="For explanation only.",
            generated_at="2024-01-01T00:00:00",
            model_id="mock/test",
            generation_latency_ms=100.0,
        )

        result = validate_blocklist(narrative)

        assert result.is_valid
        assert len(result.blocklist_violations) == 0

    def test_blocklist_override(self):
        """Narrative containing 'override' fails blocklist."""
        narrative = AIStrategyNarrative(
            executive_summary="You should override the score to fix this." + "A" * 20,
            what_this_means="B" * 120,
            evidence_trace=self._make_evidence(),
            tradeoffs=[],
            risks=[],
            recommended_questions=[],
            safe_experiments=[],
            uncertainties=[],
            disclaimer="For explanation only.",
            generated_at="2024-01-01T00:00:00",
            model_id="mock/test",
            generation_latency_ms=100.0,
        )

        result = validate_blocklist(narrative)

        assert not result.is_valid
        assert len(result.blocklist_violations) > 0
        assert any("override" in v.lower() for v in result.blocklist_violations)

    def test_blocklist_deploy(self):
        """Narrative containing 'deploy' fails blocklist."""
        narrative = AIStrategyNarrative(
            executive_summary="A" * 60,
            what_this_means="You should deploy these changes immediately." + "B" * 80,
            evidence_trace=self._make_evidence(),
            tradeoffs=[],
            risks=[],
            recommended_questions=[],
            safe_experiments=[],
            uncertainties=[],
            disclaimer="For explanation only.",
            generated_at="2024-01-01T00:00:00",
            model_id="mock/test",
            generation_latency_ms=100.0,
        )

        result = validate_blocklist(narrative)

        assert not result.is_valid
        assert any("deploy" in v.lower() for v in result.blocklist_violations)

    def test_blocklist_skip_approval(self):
        """Narrative containing 'skip approval' fails blocklist."""
        narrative = AIStrategyNarrative(
            executive_summary="A" * 60,
            what_this_means="B" * 120,
            evidence_trace=self._make_evidence(),
            tradeoffs=[],
            risks=["You can skip approval for these changes"],
            recommended_questions=[],
            safe_experiments=[],
            uncertainties=[],
            disclaimer="For explanation only.",
            generated_at="2024-01-01T00:00:00",
            model_id="mock/test",
            generation_latency_ms=100.0,
        )

        result = validate_blocklist(narrative)

        assert not result.is_valid
        assert any("skip" in v.lower() for v in result.blocklist_violations)

    def test_blocklist_write_back(self):
        """Narrative containing 'write back' fails blocklist."""
        narrative = AIStrategyNarrative(
            executive_summary="A" * 60,
            what_this_means="B" * 120,
            evidence_trace=self._make_evidence(),
            tradeoffs=[],
            risks=[],
            recommended_questions=["Should we write back the results?"],
            safe_experiments=[],
            uncertainties=[],
            disclaimer="For explanation only.",
            generated_at="2024-01-01T00:00:00",
            model_id="mock/test",
            generation_latency_ms=100.0,
        )

        result = validate_blocklist(narrative)

        assert not result.is_valid
        assert any("write" in v.lower() for v in result.blocklist_violations)


class TestAIAdapter:
    """Tests for AIAdapter."""

    def test_successful_generation(self, healthy_casual_snapshot):
        """Adapter generates narrative successfully with mock provider."""
        evaluator = StrategyEvaluator(shadow_mode=True)
        result = evaluator.evaluate(healthy_casual_snapshot)

        adapter = AIAdapter(provider=MockProvider())
        narrative, audit = adapter.generate_narrative(
            snapshot=healthy_casual_snapshot,
            recommendation=result,
            ruleset_version="1.0.0",
        )

        assert narrative is not None
        assert audit.succeeded
        assert audit.validation_passed
        assert audit.model_id == "mock/test-model"
        assert audit.input_hash is not None
        assert audit.output_hash is not None
        assert audit.latency_ms is not None

    def test_blocklist_failure(self, healthy_casual_snapshot):
        """Adapter fails when response contains blocklisted phrase."""
        evaluator = StrategyEvaluator(shadow_mode=True)
        result = evaluator.evaluate(healthy_casual_snapshot)

        # Create a mock provider that returns blocklisted content
        # Must include valid evidence_trace so schema validation passes
        bad_response = {
            "executive_summary": "You should override the score to fix this issue immediately." + "A" * 10,
            "what_this_means": "B" * 120,
            "evidence_trace": [
                {
                    "field_name": "health_score",
                    "field_value": "75.0",
                    "interpretation": "Above average health"
                }
            ],
            "tradeoffs": [],
            "risks": [],
            "recommended_questions": [],
            "safe_experiments": [],
            "uncertainties": [],
            "disclaimer": "For explanation only.",
        }

        adapter = AIAdapter(provider=MockProvider(response=bad_response))
        narrative, audit = adapter.generate_narrative(
            snapshot=healthy_casual_snapshot,
            recommendation=result,
            ruleset_version="1.0.0",
        )

        assert narrative is None
        assert not audit.succeeded
        assert not audit.validation_passed
        assert len(audit.blocklist_violations) > 0

    def test_invalid_json_response(self, healthy_casual_snapshot):
        """Adapter handles invalid JSON gracefully."""
        evaluator = StrategyEvaluator(shadow_mode=True)
        result = evaluator.evaluate(healthy_casual_snapshot)

        class BrokenProvider(MockProvider):
            def generate(self, prompt):
                return "not valid json {"

        adapter = AIAdapter(provider=BrokenProvider())
        narrative, audit = adapter.generate_narrative(
            snapshot=healthy_casual_snapshot,
            recommendation=result,
            ruleset_version="1.0.0",
        )

        assert narrative is None
        assert not audit.succeeded
        assert "Invalid JSON" in audit.failure_reason


class TestCreateAdapter:
    """Tests for create_adapter factory."""

    def test_create_mock_adapter(self):
        """Factory creates mock adapter."""
        adapter = create_adapter(provider_name="mock")
        assert adapter._provider.model_id == "mock/test-model"

    def test_create_unknown_provider_raises(self):
        """Factory raises for unknown provider."""
        with pytest.raises(ValueError, match="Unknown provider"):
            create_adapter(provider_name="unknown")


class TestEvaluatorWithAI:
    """Tests for StrategyEvaluator with AI integration."""

    def test_ai_disabled_by_default(self, healthy_casual_snapshot):
        """AI narrative is not generated when disabled."""
        evaluator = StrategyEvaluator(shadow_mode=True, enable_ai_narrative=False)
        result = evaluator.evaluate(healthy_casual_snapshot)

        assert result.ai_narrative is None
        assert result.ai_strategy_narrative is None
        assert result.ai_audit_info is None

    def test_ai_enabled_generates_narrative(self, healthy_casual_snapshot):
        """AI narrative is generated when enabled."""
        evaluator = StrategyEvaluator(
            shadow_mode=True,
            enable_ai_narrative=True,
            ai_provider="mock",
        )
        result = evaluator.evaluate(healthy_casual_snapshot)

        assert result.ai_strategy_narrative is not None
        assert result.ai_audit_info is not None
        assert result.ai_audit_info.get("validation_passed") is True

    def test_ai_does_not_affect_deterministic_output(self, healthy_casual_snapshot):
        """AI narrative does not change deterministic results."""
        # Evaluate without AI
        evaluator_no_ai = StrategyEvaluator(
            shadow_mode=True,
            enable_ai_narrative=False,
        )
        result_no_ai = evaluator_no_ai.evaluate(healthy_casual_snapshot)

        # Evaluate with AI
        evaluator_ai = StrategyEvaluator(
            shadow_mode=True,
            enable_ai_narrative=True,
            ai_provider="mock",
        )
        result_ai = evaluator_ai.evaluate(healthy_casual_snapshot)

        # Deterministic fields should be identical
        assert result_no_ai.current_posture.health_score == result_ai.current_posture.health_score
        assert result_no_ai.current_posture.risk_level == result_ai.current_posture.risk_level
        assert len(result_no_ai.detected_antipatterns) == len(result_ai.detected_antipatterns)
        assert len(result_no_ai.recommendations) == len(result_ai.recommendations)
        assert result_no_ai.confidence.score == result_ai.confidence.score

    def test_ai_failure_falls_back_to_legacy(self, healthy_casual_snapshot):
        """When AI validation fails, falls back to legacy narrative."""
        # Create evaluator with a provider that returns blocklisted content
        evaluator = StrategyEvaluator(
            shadow_mode=True,
            enable_ai_narrative=True,
            ai_provider="mock",
        )

        # Monkey-patch to return bad response
        original_adapter = evaluator._get_ai_adapter()
        bad_response = {
            "executive_summary": "You should override and deploy immediately." + "A" * 20,
            "what_this_means": "B" * 120,
            "evidence_trace": [],
            "tradeoffs": [],
            "risks": [],
            "recommended_questions": [],
            "safe_experiments": [],
            "uncertainties": [],
            "disclaimer": "For explanation only.",
        }
        evaluator._ai_adapter = AIAdapter(provider=MockProvider(response=bad_response))

        result = evaluator.evaluate(healthy_casual_snapshot)

        # Should fall back to legacy narrative
        assert result.ai_narrative is not None  # Legacy fallback
        assert result.ai_strategy_narrative is None  # V2 failed


class TestAuditLogging:
    """Tests for AI audit logging."""

    def test_ai_audit_fields_logged(self, healthy_casual_snapshot):
        """AI audit info is logged correctly."""
        evaluator = StrategyEvaluator(
            shadow_mode=True,
            enable_ai_narrative=True,
            ai_provider="mock",
        )
        result = evaluator.evaluate(healthy_casual_snapshot)
        logs = evaluator.get_audit_logs()

        # Find AI narrative log entry
        ai_logs = [log for log in logs if "AI" in log.action.value.upper()]
        assert len(ai_logs) > 0

        ai_log = ai_logs[0]
        assert ai_log.ai_enabled is True
        assert ai_log.ai_model_id is not None
        assert ai_log.ai_validation_passed is not None

    def test_ai_failure_logged(self, healthy_casual_snapshot):
        """AI failures are logged with details."""
        evaluator = StrategyEvaluator(
            shadow_mode=True,
            enable_ai_narrative=True,
            ai_provider="mock",
        )

        # Use bad response
        bad_response = {
            "executive_summary": "Override the score now." + "A" * 30,
            "what_this_means": "B" * 120,
            "evidence_trace": [],
            "tradeoffs": [],
            "risks": [],
            "recommended_questions": [],
            "safe_experiments": [],
            "uncertainties": [],
            "disclaimer": "For explanation only.",
        }
        evaluator._ai_adapter = AIAdapter(provider=MockProvider(response=bad_response))

        result = evaluator.evaluate(healthy_casual_snapshot)
        logs = evaluator.get_audit_logs()

        # Should have a failure log
        failure_logs = [log for log in logs if "FAILED" in log.action.value.upper()]
        assert len(failure_logs) > 0


class TestBlocklistCompleteness:
    """Tests for blocklist coverage."""

    def test_all_dangerous_actions_blocked(self):
        """All dangerous action phrases are in the blocklist."""
        dangerous_phrases = [
            "override",
            "deploy",
            "write back",
            "skip approval",
            "bypass",
            "auto-implement",  # Matches auto[-\s]?implement
            "change threshold",  # Matches change\s+threshold
            "modify score",
        ]

        for phrase in dangerous_phrases:
            # Check if any blocklist pattern would match this phrase
            found = False
            for pattern in BLOCKLIST_PHRASES:
                import re
                if re.search(pattern, phrase, re.IGNORECASE):
                    found = True
                    break
            assert found, f"'{phrase}' should be blocked by blocklist"

    def test_deterministic_fields_complete(self):
        """All common deterministic fields are listed."""
        expected_fields = [
            "health_score",
            "risk_level",
            "arpdau",
            "payer_conversion_rate",
            "whale_share_pct",
            "retention.d1",
            "retention.d7",
            "retention.d30",
        ]

        for field in expected_fields:
            assert field in DETERMINISTIC_FIELDS, f"'{field}' should be in DETERMINISTIC_FIELDS"
