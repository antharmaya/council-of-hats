---
name: council-decision-layer
description: Structured, multi-perspective decision-making for Hermes Agent — convene the right "hats" (trade-offs, failure modes, end-to-end, ethics, reversibility, pre-mortem, second-order, agent trajectory), then synthesize a decision-readiness verdict. Deterministic, no LLM.
version: 0.2.1
author: antharmaya
hermes-tool: true
trigger_on:
  - "(?:trade.?off|decision|pros? and cons?|architecture.*decision|which (?:one|approach))"
  - "(?:failure.?mode|blast.?radius|resilience|fault.?tolerance|outage)"
  - "(?:end.?to.?end|trust.?but.?verify|data.*integrity|data.*loss)"
  - "(?:ethics?|privacy|consent|data.*minimization|legal|pii)"
  - "(?:irreversible|one.?way door|migration|production deploy|launch)"
  - "(?:pre.?mortem|what could go wrong|risk|high.?stakes)"
  - "(?:second.?order|and then what|downstream|side.?effect|incentive)"
  - "(?:agent.?ops|trajectory|reasoning.*eval)"
toolset: council
---

# Council of Hats

Structured, **multi-perspective** decision-making for Hermes — parallel thinking,
made operational. Instead of answering from one angle, the council **convenes the
hats a decision actually needs**, interrogates it through each, then **synthesizes**
a decision-readiness verdict (with the blind spots and blockers surfaced, not
smoothed over). Deterministic — **no LLM in the decision path**, so it can't drift.

## The hats (8)

**Expert hats** — `tradeoff_matrix` · `failure_modes` · `end_to_end` · `ethics_triage` · `agentops_trajectory`
**Universal lenses** — `reversibility` (one-way vs two-way door) · `pre_mortem` (assume it failed) · `second_order` (and then what?)

## Workflow

1. **Detect** — Hermes auto-detects decision-relevant context via `trigger_on`.
2. **Convene** — `convene(decision)` picks the right hats (high-stakes/irreversible
   decisions always get `reversibility` + `pre_mortem`) and lays out their questions.
3. **Deliberate** — answer each hat **independently** (parallel thinking — don't let
   one lens bias another). For high-stakes calls, run each hat as an isolated subagent.
4. **Synthesize** — `synthesize(answers)` returns a readiness score, **flags**
   (blind spots) and **blockers** (hard stops), and a recommendation
   (READY / PROCEED WITH CAUTION / NOT READY / BLOCKED).
5. **Log & search** — answers go to `~/.hermes/decisions/decision_log.db`;
   `search_decisions()` does typo-tolerant FTS over past decisions.

## Tools

Python API on `tools.question_engine.QuestionEngine`:

- `convene(decision)` — select hats + present their questions.
- `synthesize(answers_by_pattern)` — deterministic decision-readiness verdict.
- `get_questions(pattern)` — one hat's questions (direct).
- `log_decision(pattern, question, answer, context)` — record an answer.
- `search_decisions(query)` — full-text search the decision log.

CLI mirror (`python3 tools/cli.py` from this skill directory): `council convene "<decision>"`, `council search "<q>"`, `council patterns`, `council stats`, `council review`.

## Dependencies

- Hermes Agent v0.16.0+
- Python 3.11+ (stdlib only) — no API keys, no external services, no model calls.
