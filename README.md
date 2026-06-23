# Council of Hats

[![Hermes Skill](https://img.shields.io/badge/Hermes-Skill-blue)](https://hermes-agent.nousresearch.com)
[![Version](https://img.shields.io/badge/version-0.2.0-green)]()
[![License](https://img.shields.io/badge/license-MIT-lightgrey)]()

Structured, **multi-perspective** decision-making for **Hermes Agent** (and any
AI agent). Convene the hats a decision actually needs — trade-offs, failure modes,
end-to-end integrity, ethics, reversibility, pre-mortem, second-order effects,
agent trajectory — interrogate it through each in parallel, then **synthesize a
decision-readiness verdict**. Eight deterministic hats, **no LLM in the decision
path** (so it can't drift), backed by a local, searchable decision log.

> **Part of the antharmaya ecosystem.** Works alongside
> [Memory Bridge](https://github.com/antharmaya/mem-bridge) for full decision traceability.

---

## What You Get

### 8 Hats — multi-perspective deliberation

**Expert hats**

| Hat | Discipline | Use Case |
|-----|-----------|----------|
| **Trade-Off Matrix** | Systems trade-off analysis | Technology choices, build-vs-buy |
| **Failure Modes** | Distributed failure analysis | Outage analysis, resilience design |
| **End-to-End Verification** | End-to-end integrity | Data integrity, trust-but-verify |
| **Ethics Triage** | Privacy & ethics review | Privacy, consent, data minimization |
| **AgentOps Trajectory** | Agent trajectory evaluation | Agent reasoning quality |

**Universal lenses** (any high-stakes decision)

| Hat | Lens | Asks |
|-----|------|------|
| **Reversibility** | One-way vs two-way door | How hard is this to undo? |
| **Pre-Mortem** | Assume it failed | It's 6 months later and this failed — why? |
| **Second-Order** | And then what? | First effect → next effect → who else is hit |

### Convene → Deliberate → Synthesize

- **`convene(decision)`** — the conductor picks the hats this decision needs
  (high-stakes/irreversible calls always get Reversibility + Pre-Mortem) and lays
  out their questions. Answer each **independently** (parallel thinking).
- **`synthesize(answers)`** — a deterministic decision-readiness verdict: a score,
  **flags** (blind spots), **blockers** (hard stops — e.g. user data with no
  consent), and a recommendation (READY / CAUTION / NOT READY / BLOCKED). No LLM,
  so it can't hallucinate or drift.

### Tools & CLI

- **`convene`**, **`synthesize`**, **`ask_structured_question`**, **`search_decisions`**
  (typo-tolerant FTS over the log).
- CLI: `council convene "<decision>"` · `council search "<q>"` · `council patterns`
  · `council stats` · `council review`.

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
curl -fsSL https://raw.githubusercontent.com/antharmaya/council-of-hats/main/install.sh | bash
```

### Manual Install

```bash
git clone https://github.com/antharmaya/council-of-hats.git
cd council-of-hats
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
│   ├── tradeoff_matrix.md            # Systems trade-off analysis
│   ├── failure_modes.md              # Distributed failure analysis
│   ├── end_to_end.md                 # End-to-end integrity
│   ├── ethics_triage.md              # Privacy & ethics review
│   └── agentops_trajectory.md        # Agent trajectory evaluation
├── privacy-ethics-checklist/
│   └── SKILL.md                      # Pre-build privacy gate
├── tools/
│   ├── __init__.py
│   └── question_engine.py            # Deterministic question engine + SQLite log
├── tests/
│   ├── __init__.py
│   └── test_question_engine.py       # 45 comprehensive tests
├── references/
│   ├── source_mapping.md             # Which discipline → which pattern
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
