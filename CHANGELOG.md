# Changelog

## v0.2.1 (2026-10-14) — Installer and docs fixes

- `install.sh` installs a pinned release tag (`COUNCIL_VERSION`, default `v0.2.1`)
  from the release archive instead of cloning `main`; no `.git` directory is copied.
- Each skill directory is staged and swapped in with renames, so re-running the
  installer replaces the old copy instead of nesting a second one inside it.
- The decision log is initialised with the engine's own schema (`_init_db`).
- Docs: removed the `hermes tool ask_structured_question` examples (Hermes has no
  `tool` subcommand and the engine has no such function); documented
  `hermes chat -s council-decision-layer` and the bundled `tools/cli.py`.
- CI: pytest on Python 3.11–3.13 and `bash -n install.sh`.

## v0.2.0 (2026-06-23) — A real council: convene + synthesize (7.8 → 9)

Council of Hats becomes what its name implies — multi-perspective parallel
thinking with a conductor that synthesizes — instead of five isolated question
sets. Research-grounded in de Bono's Six Thinking Hats (a Blue-Hat conductor that
frames, deploys hats, and synthesizes) and mature decision frameworks
(reversibility, pre-mortem, second-order thinking).

- **3 universal lenses** (breadth, generic — no book refs): `reversibility`
  (one-way vs two-way door), `pre_mortem` (assume it failed — why?), `second_order`
  ("and then what?"). Now 8 hats total alongside the 5 expert hats.
- **`convene(decision)`** — the Blue-Hat conductor: deterministically selects the
  hats a decision needs (high-stakes/irreversible always get reversibility +
  pre-mortem) and lays out their questions for independent (parallel) answering.
- **`synthesize(answers)`** — the depth jump: deterministic decision-readiness
  score + **flags** (blind spots) + **blockers** (hard stops, e.g. user data with
  no consent) + a recommendation (READY / CAUTION / NOT READY / BLOCKED). Turns a
  questionnaire into decision support — still no LLM, so it can't drift.
- **FTS5 search** over the decision log (`search_decisions`), trigram + typo-tolerant
  fuzzy fallback.
- **CLI** (`council convene|search|patterns|stats|review`) + pyproject packaging
  (`council` console script).
- Tests: 38 → 45.

## v0.1.1 (2026-06-21) — Genericize provenance + schema-safe init

- Removed book-specific references (replaced with generic discipline labels).
- Schema-safe `_init_db`: an incompatible older decision log is archived, not crashed.
- Removed unused imports; install URLs point at `antharmaya/council-of-hats`.

## v0.1.0 — Initial release

- 5 decision patterns, deterministic no-LLM question engine, SQLite decision log,
  privacy/ethics checklist skill.
