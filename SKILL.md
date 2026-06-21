---
name: council-decision-layer
description: Structured decision-making framework for Hermes Agent — trade-off analysis, failure mode triage, end-to-end verification, and ethics gates
version: 0.1.0
author: antharmaya
hermes-tool: true
trigger_on:
  - "(?:trade.?off|decision|pros? and cons?|architecture.*decision|arch.*decision)"
  - "(?:failure.?mode|blast.?radius|resilience|fault.?tolerance)"
  - "(?:end.?to.?end|trust.?but.?verify|verify|data.*loss)"
  - "(?:ethics?|privacy|consent|data.*minimization|legal)"
  - "(?:agent.?ops|trajectory|reasoning.*eval|quality.*score)"
toolset: council
---

# Council Decision Layer

A structured decision-making skill for Hermes Agent. It distills established systems-engineering and AgentOps practice into five deterministic question patterns — so high-stakes decisions get interrogated, not just made.

## When to Use

| Trigger | Pattern to Load |
|---------|----------------|
| Technology choice / build-vs-buy | `patterns/tradeoff_matrix.md` |
| System failure / outage analysis | `patterns/failure_modes.md` |
| Data integrity / verification | `patterns/end_to_end.md` |
| Privacy / consent / legal | `patterns/ethics_triage.md` |
| Agent reasoning quality | `patterns/agentops_trajectory.md` |

## Workflow

1. **Detect** — Hermes auto-detects decision-relevant context via `trigger_on` patterns
2. **Load** — Loads the appropriate pattern from `patterns/`
3. **Question** — `ask_structured_question` tool presents structured questions
4. **Log** — Answers logged to `~/.hermes/decisions/decision_log.db`
5. **Review** — Weekly cron reviews outstanding decisions

## Tools

- `ask_structured_question` (toolset: `council`) — Given a pattern name + context, presents 3-5 structured questions and logs answers

## Dependencies

- Hermes Agent v0.16.0+
- Python 3.11+ (stdlib only)
- No API keys, no external services
