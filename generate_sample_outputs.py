#!/usr/bin/env python3
"""Generate sample outputs for all snapshot files."""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from strategy_engine.schemas.snapshot import StrategySnapshot
from strategy_engine.engine.evaluator import StrategyEvaluator


def main():
    samples_dir = Path(__file__).parent / "samples"
    outputs_dir = samples_dir / "outputs"
    outputs_dir.mkdir(exist_ok=True)

    evaluator = StrategyEvaluator(shadow_mode=False, enable_ai_narrative=True)

    snapshot_files = list(samples_dir.glob("snapshot_*.json"))

    for snapshot_file in snapshot_files:
        print(f"Processing {snapshot_file.name}...")

        with open(snapshot_file, "r") as f:
            snapshot_data = json.load(f)

        snapshot = StrategySnapshot.model_validate(snapshot_data)
        result = evaluator.evaluate(snapshot)

        output_file = outputs_dir / f"recommendation_{snapshot_file.stem.replace('snapshot_', '')}.json"
        with open(output_file, "w") as f:
            f.write(result.model_dump_json(indent=2))

        print(f"  -> Health Score: {result.current_posture.health_score:.1f}")
        print(f"  -> Risk Level: {result.current_posture.risk_level.value}")
        print(f"  -> Anti-patterns: {len(result.detected_antipatterns)}")
        print(f"  -> Recommendations: {len(result.recommendations)}")
        print(f"  -> Output: {output_file.name}")
        print()

    print(f"Generated {len(snapshot_files)} recommendation files in {outputs_dir}")


if __name__ == "__main__":
    main()
