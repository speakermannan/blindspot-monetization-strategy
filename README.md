# Blind Spot 3 — Strategy Ownership

**A governance-first monetization strategy engine for game studios.**

Blind Spot 3 is an opinionated, deterministic strategy evaluator that helps studios decide:
- What monetization strategy posture to run (and what to stop)
- Whether the current strategy is drifting into harmful/low-trust patterns
- What the next strategic move should be

**WITHOUT pushing changes automatically into production.**

---

## 🎯 What This Is (and Isn't)

### This IS:
- A **strategy recommendation engine** that evaluates monetization posture
- **Deterministic** — same inputs always produce same outputs
- **Governance-first** — all recommendations require human approval
- **Auditable** — full explanation traces and versioned rulesets
- **Read-only** — produces recommendations, never executes changes

### This is NOT:
- **Blind Spot 1** (Decision Ownership) — per-player decision execution
- **Blind Spot 2** (System-Level Intelligence) — analytics dashboards
- An AI that makes monetization decisions
- A system that auto-writes to production configs

---

## 📐 Architecture: Separation of Concerns

```
┌─────────────────────────────────────────────────────────────────────┐
│                    BLIND SPOT ARCHITECTURE                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │  BLIND SPOT 1    │  │  BLIND SPOT 2    │  │  BLIND SPOT 3    │  │
│  │ Decision Owner.  │  │ System Intel.    │  │ Strategy Owner.  │  │
│  ├──────────────────┤  ├──────────────────┤  ├──────────────────┤  │
│  │ Per-player       │  │ Read-only        │  │ Strategy         │  │
│  │ decisions        │  │ analytics        │  │ recommendations  │  │
│  │                  │  │                  │  │                  │  │
│  │ • Offer timing   │  │ • Cohort views   │  │ • Posture eval   │  │
│  │ • Pricing        │  │ • Anomaly detect │  │ • Anti-patterns  │  │
│  │ • Targeting      │  │ • Trend analysis │  │ • Bounded recs   │  │
│  │                  │  │                  │  │                  │  │
│  │ EXECUTES         │  │ DISPLAYS         │  │ RECOMMENDS       │  │
│  │ (with guardrails)│  │ (read-only)      │  │ (human approval) │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Hard separation constraints:**
- Blind Spot 3 has NO code paths to Blind Spot 1's decision engine
- Blind Spot 3 has NO code paths to Blind Spot 2's analytics
- Blind Spot 3 reads snapshots and outputs recommendations ONLY

---

## 🚀 Quick Start

### Installation

```bash
# Clone and install
cd vgame-monetization-strategy
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

### CLI Usage

```bash
# Evaluate a snapshot
strategy-engine evaluate samples/snapshot_healthy_casual.json --pretty

# Run in shadow mode (simulation)
strategy-engine evaluate samples/snapshot_predatory_f2p.json --shadow-mode --pretty

# Validate determinism
strategy-engine validate samples/snapshot_healthy_casual.json

# View anti-pattern rules
strategy-engine rules

# View input schema
strategy-engine schema

# Query audit logs
strategy-engine audit --start-date 2024-01-01 --end-date 2024-12-31
```

### Streamlit UI

```bash
# Run the strategy review UI
streamlit run ui/streamlit_app.py
```

The UI provides:
- Input form for strategy snapshots
- JSON upload capability
- Visual evaluation results
- Anti-pattern highlighting
- Recommendation details
- Audit trail viewing

---

## 📊 How It Works

### Input: StrategySnapshot

```json
{
  "game_id": "puzzle-quest-123",
  "archetype": "casual",
  "lifecycle_stage": "maturity",
  "trust_posture": "balanced",
  "arpdau": 0.15,
  "payer_conversion_rate": 3.5,
  "whale_share_pct": 45.0,
  "retention": {"d1": 42.0, "d7": 18.0, "d30": 8.0},
  "refund_rate": 1.2,
  "complaint_rate": 0.5,
  "offer_frequency_daily": 4.0,
  "friction_score": 5.5,
  "avg_session_length_min": 12.0,
  "economy_inflation_index": 1.05
}
```

### Output: StrategyRecommendation

```json
{
  "evaluation_id": "eval-abc123",
  "ruleset_version": "1.0.0",
  "current_posture": {
    "health_score": 72.5,
    "risk_level": "medium",
    "lifecycle_fit": 85.0,
    "trust_alignment": 70.0
  },
  "detected_antipatterns": [...],
  "recommendations": [...],
  "confidence": {
    "score": 85.0,
    "calibration_note": "High confidence based on complete data"
  },
  "explanation_trace": [...]
}
```

### Deterministic Scoring (0-100)

| Component | Max Score | What It Measures |
|-----------|-----------|------------------|
| Retention | 25 | D1/D7/D30 vs archetype thresholds |
| Monetization | 25 | ARPDAU, conversion, whale dependency |
| Trust | 25 | Refunds, complaints, friction vs posture |
| Economy | 25 | Inflation index, offer frequency |

### Anti-Pattern Detection

| Pattern | Severity | Trigger Conditions |
|---------|----------|-------------------|
| PREDATORY_LOOP | Critical | whale >50% AND friction >7 AND offers >8 |
| WHALE_DEPENDENCY | Severe | whale_share >60% |
| EXCESSIVE_FRICTION | Severe | friction >8 AND session <5min |
| REWARD_IMBALANCE | Severe | D7 <20% AND conversion >10% |
| AGGRESSIVE_EARLY | Warning | soft_launch AND offers >5 |
| ECONOMY_HYPERINFLATION | Critical | inflation >1.20 |

---

## ⚖️ Governance Model

### Audit Logging

All evaluations are logged with:
- Unique evaluation ID
- Input/output hashes for reproducibility
- Duration metrics
- Ruleset version used
- Full explanation trace

```bash
# Export audit logs for compliance
strategy-engine audit --export compliance_report.json
```

### Ruleset Versioning

- Rules are explicit JSON definitions
- Changes require new version numbers
- Previous versions are preserved
- Deprecation is tracked, not deletion

### Shadow Mode

Test rule changes safely:
```bash
# Compare shadow vs production
strategy-engine compare samples/snapshot_predatory_f2p.json
```

### AI Layer (Optional, Flag-Gated)

The AI summarizer is:
- **Disabled by default**
- **Read-only** — never modifies recommendations
- **Transparent** — clearly marked as AI-generated
- Used only for human-readable narrative generation

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_scoring.py -v

# Run with coverage
pytest tests/ --cov=src/strategy_engine
```

---

## 📁 Project Structure

```
vgame-monetization-strategy/
├── src/strategy_engine/
│   ├── schemas/           # Pydantic schemas
│   │   ├── snapshot.py    # StrategySnapshot input
│   │   ├── recommendation.py  # StrategyRecommendation output
│   │   ├── ruleset.py     # RuleSet definitions
│   │   └── audit.py       # AuditLog entries
│   ├── engine/            # Core evaluation logic
│   │   ├── scoring.py     # Health score calculation
│   │   ├── antipatterns.py    # Anti-pattern detection
│   │   ├── recommender.py # Recommendation generation
│   │   └── evaluator.py   # Main orchestrator
│   ├── governance/        # Governance components
│   │   ├── audit_logger.py
│   │   ├── rule_versioning.py
│   │   └── shadow_mode.py
│   ├── ai_layer/          # Optional AI components
│   │   └── summarizer.py
│   └── cli.py             # CLI entrypoint
├── ui/
│   └── streamlit_app.py   # Strategy review UI
├── rulesets/
│   └── v1.0.0.json        # Current ruleset
├── samples/               # Sample snapshots
├── tests/                 # Unit tests
└── audit_logs/            # Runtime audit storage
```

---

## 📈 Maturity Roadmap

### Phase 1 (Current)
- ✅ Deterministic strategy rubric
- ✅ Bounded recommendations
- ✅ Full auditability
- ✅ CLI and Streamlit UI

### Phase 2 (Future)
- Threshold learning (human-approved)
- Rule tuning from outcomes
- Enhanced explanation narratives

### Phase 3 (Future)
- Bounded optimization (human-approved)
- Portfolio strategy support
- Cross-game pattern detection

---

## 🔒 Design Principles

1. **Deterministic truth first** — AI is amplification only
2. **AI never replaces human judgment prematurely**
3. **Clear separation of concerns** — strategy vs insight vs execution
4. **Strong governance, auditability, and restraint**
5. **CTO/founder-grade thinking** — no demo hype
6. **No write-back** — output is recommendations + rationale + evidence + risk

---

## 🤝 Contributing

1. All rule changes require explicit review
2. Tests must pass for all changes
3. Determinism validation is mandatory
4. No automatic threshold learning without approval

---

## 📄 License

MIT License — See LICENSE file for details.
