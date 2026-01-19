"""Pytest fixtures for Strategy Engine tests."""

import sys
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from strategy_engine.schemas.snapshot import (
    GameArchetype,
    LifecycleStage,
    RetentionMetrics,
    StrategySnapshot,
    TrustPosture,
)


@pytest.fixture
def healthy_casual_snapshot() -> StrategySnapshot:
    """A healthy casual game snapshot."""
    return StrategySnapshot(
        game_id="test-healthy-casual",
        archetype=GameArchetype.CASUAL,
        lifecycle_stage=LifecycleStage.MATURITY,
        trust_posture=TrustPosture.BALANCED,
        arpdau=0.12,
        payer_conversion_rate=3.2,
        whale_share_pct=32.0,
        retention=RetentionMetrics(d1=45.0, d7=20.0, d30=9.0),
        refund_rate=0.8,
        complaint_rate=0.3,
        offer_frequency_daily=3.5,
        friction_score=4.0,
        avg_session_length_min=15.0,
        economy_inflation_index=1.02,
    )


@pytest.fixture
def predatory_snapshot() -> StrategySnapshot:
    """A snapshot with multiple predatory patterns."""
    return StrategySnapshot(
        game_id="test-predatory",
        archetype=GameArchetype.MIDCORE,
        lifecycle_stage=LifecycleStage.MATURITY,
        trust_posture=TrustPosture.AGGRESSIVE,
        arpdau=0.85,
        payer_conversion_rate=15.0,
        whale_share_pct=72.0,
        retention=RetentionMetrics(d1=35.0, d7=12.0, d30=4.0),
        refund_rate=4.5,
        complaint_rate=2.8,
        offer_frequency_daily=12.0,
        friction_score=8.5,
        avg_session_length_min=8.0,
        economy_inflation_index=1.18,
    )


@pytest.fixture
def soft_launch_snapshot() -> StrategySnapshot:
    """A soft launch snapshot."""
    return StrategySnapshot(
        game_id="test-soft-launch",
        archetype=GameArchetype.CASUAL,
        lifecycle_stage=LifecycleStage.SOFT_LAUNCH,
        trust_posture=TrustPosture.CONSERVATIVE,
        arpdau=0.05,
        payer_conversion_rate=1.8,
        whale_share_pct=25.0,
        retention=RetentionMetrics(d1=48.0, d7=22.0, d30=10.0),
        refund_rate=0.5,
        complaint_rate=0.2,
        offer_frequency_daily=2.0,
        friction_score=3.0,
        avg_session_length_min=18.0,
        economy_inflation_index=1.0,
    )


@pytest.fixture
def whale_dependent_snapshot() -> StrategySnapshot:
    """A whale-dependent snapshot."""
    return StrategySnapshot(
        game_id="test-whale-dependent",
        archetype=GameArchetype.CASUAL,
        lifecycle_stage=LifecycleStage.MATURITY,
        trust_posture=TrustPosture.AGGRESSIVE,
        arpdau=0.45,
        payer_conversion_rate=8.0,
        whale_share_pct=65.0,
        retention=RetentionMetrics(d1=38.0, d7=15.0, d30=6.0),
        refund_rate=2.5,
        complaint_rate=1.2,
        offer_frequency_daily=8.0,
        friction_score=7.0,
        avg_session_length_min=22.0,
        economy_inflation_index=1.12,
    )


@pytest.fixture
def excessive_friction_snapshot() -> StrategySnapshot:
    """A snapshot with excessive friction pattern."""
    return StrategySnapshot(
        game_id="test-excessive-friction",
        archetype=GameArchetype.CASUAL,
        lifecycle_stage=LifecycleStage.MATURITY,
        trust_posture=TrustPosture.BALANCED,
        arpdau=0.10,
        payer_conversion_rate=4.0,
        whale_share_pct=35.0,
        retention=RetentionMetrics(d1=30.0, d7=10.0, d30=4.0),
        refund_rate=1.5,
        complaint_rate=1.0,
        offer_frequency_daily=5.0,
        friction_score=9.0,  # Very high friction
        avg_session_length_min=3.0,  # Very short sessions
        economy_inflation_index=1.05,
    )
