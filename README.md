# Council Decision Layer

[![Hermes Skill](https://img.shields.io/badge/Hermes-Skill-blue)](https://hermes-agent.nousresearch.com)
[![Version](https://img.shields.io/badge/version-0.1.0-green)]()
[![License](https://img.shields.io/badge/license-MIT-lightgrey)]()

Structured decision-making layer for **Hermes Agent** — bringing DDIA-derived patterns,
trade-off analysis, failure mode triage, ethics gates, and agent trajectory evaluation
to your AI agent.

> **Part of the antharmaya ecosystem.** Works alongside
> [Memory Bridge](https://github.com/antharmaya/mem-bridge) for full decision traceability.

---

## What You Get

### 5 Decision Patterns

| Pattern | Source | Use Case |
|---------|--------|----------|
| **Trade-Off Matrix** | DDIA Ch.1 | Technology choices, build-vs-buy |
| **Failure Modes** | DDIA Ch.9 | Outage analysis, resilience design |
| **End-to-End Verification** | DDIA Ch.13 | Data integrity, trust-but-verify |
| **Ethics Triage** | DDIA Ch.14 | Privacy, consent, data minimization |
| **AgentOps Trajectory** | Google Agent Guide | Agent reasoning quality evaluation |

### Tools

- **`ask_structured_question`** — Determinstic (no LLM) question engine that presents
  3-5 structured questions per pattern and logs answers to a local SQLite database.

### Privacy & Ethics Checklist

Mandatory pre-build gate before any feature touching user data. Integrated as a
Hermes skill for automatic detection and prompting.

### Decision Log

Every decision is logged to `~/.hermes/decisions/decision_log.db` with pattern,
question, answer, context, session ID, confidence, and review status.

---

## Installation

### Via Hermes CLI (if hosted on agentskills.io)

```bash
hermes skills install council-decision-layer
```

### Direct Install

```bash
curl -fsSL https://raw.githubusercontent.com/antharmaya/council-decision-layer/main/install.sh | bash
```

### Manual Install

```bash
git clone https://github.com/antharmaya/council-decision-layer.git
cd council-decision-layer
./install.sh
```

**Requirements:**
- Hermes Agent v0.16.0+
- Python 3.11+ (stdlib only)
- No API keys needed
- No external services

---

## Usage

Once installed, Hermes automatically triggers the council decision layer when
it detects decision-relevant context. You can also invoke it directly:

```bash
# Ask a structured question for a decision pattern
hermes tool ask_structured_question --pattern tradeoff_matrix --context "Cloudflare vs Vercel"

# Review outstanding decisions
hermes tool ask_structured_question --review
```

The question engine will:
1. Present 3-5 structured questions
2. Log your answers to `~/.hermes/decisions/decision_log.db`
3. Track review status for follow-up

---

## Project Structure

```
council-decision-layer/
├── SKILL.md                          # Main Hermes skill definition
├── patterns/
│   ├── tradeoff_matrix.md            # DDIA Ch.1: trade-off analysis
│   ├── failure_modes.md              # DDIA Ch.9: failure mode triage
│   ├── end_to_end.md                 # DDIA Ch.13: data integrity
│   ├── ethics_triage.md              # DDIA Ch.14: privacy & ethics
│   └── agentops_trajectory.md        # Google Agent Guide: reasoning eval
├── privacy-ethics-checklist/
│   └── SKILL.md                      # Pre-build privacy gate
├── tools/
│   ├── __init__.py
│   └── question_engine.py            # Deterministic question engine + SQLite log
├── tests/
│   ├── __init__.py
│   └── test_question_engine.py       # 22 comprehensive tests
├── references/
│   ├── source_mapping.md             # Which book → which pattern
│   └── README.md                     # Decision log schema reference
├── README.md
└── install.sh
```

---

## Development

### Running Tests

```bash
cd council-decision-layer
pip install pytest
pytest tests/ -v
```

### Adding a New Pattern

1. Create `patterns/your_pattern.md` with structured questions
2. Register it in `tools/question_engine.py` in the `PATTERNS` dict
3. Add it to `references/source_mapping.md`
4. Write tests in `tests/test_question_engine.py`

---

## Integration with Memory Bridge

The Council Decision Layer shares pattern names with [Memory Bridge](https://github.com/antharmaya/mem-bridge)
(`framework_used` enum). Decisions made via this layer are tracked in the bridge's
`structured_decisions` table for outcome verification.

Together they form a closed loop:
1. **Decide** (Council Layer) — structured questions with rationale
2. **Remember** (Memory Bridge) — decisions extracted and stored
3. **Verify** (Memory Bridge cron) — check if past decisions worked out

---

## License

MIT — antharmaya
