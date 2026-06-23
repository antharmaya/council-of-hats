"""
Question Engine — Council Decision Layer

Deterministic, no-LLM structured question engine for the decision patterns.
Presents 3-5 structured questions per pattern and logs answers to SQLite.

Usage:
    from tools.question_engine import QuestionEngine
    engine = QuestionEngine()
    questions = engine.get_questions("tradeoff_matrix")
    decision_id = engine.log_decision("tradeoff_matrix", "Question?", "Answer")
"""

import copy
import re
import sqlite3
from pathlib import Path
from typing import Optional

# ── Pattern Registry ──────────────────────────────────────────────────────

PATTERNS = {
    "tradeoff_matrix": {
        "name": "Trade-Off Matrix",
        "source": "Systems trade-off analysis",
        "questions": [
            {
                "id": "comparison",
                "type": "choice",
                "text": "What are we comparing?",
                "options": [
                    "cloud vs self-host", "monolith vs microservices",
                    "SQL vs NoSQL", "sync vs async", "push vs pull",
                    "custom vs off-the-shelf",
                ],
            },
            {
                "id": "constraint",
                "type": "scale",
                "text": "What's the most important constraint?",
                "min": 1,
                "max": 10,
                "labels": {"1": "Dev speed", "5": "Ops simplicity", "10": "Scale perf"},
            },
            {
                "id": "undo_cost",
                "type": "open",
                "text": "How hard is it to undo if this choice is wrong?",
            },
            {
                "id": "deprioritized",
                "type": "open",
                "text": "What are we implicitly deprioritizing?",
            },
            {
                "id": "confidence",
                "type": "scale",
                "text": "Confidence in this decision?",
                "min": 1,
                "max": 10,
            },
        ],
    },
    "failure_modes": {
        "name": "Failure Modes Analysis",
        "source": "Distributed failure analysis",
        "questions": [
            {
                "id": "blast_radius",
                "type": "open",
                "text": "What's the blast radius? How many users affected?",
            },
            {
                "id": "failure_types",
                "type": "choice",
                "text": "What failure modes are we designing for?",
                "options": [
                    "network partition", "slow downstream", "clock skew",
                    "process crash", "OOM", "data corruption",
                    "malicious input", "none — we trust the infra",
                ],
                "multiple": True,
            },
            {
                "id": "mitigation",
                "type": "choice",
                "text": "What's our mitigation strategy?",
                "options": [
                    "retry with backoff", "circuit breaker", "bulkhead",
                    "leader election", "replication", "checksum/validation",
                    "no mitigation",
                ],
            },
            {
                "id": "worst_case",
                "type": "open",
                "text": "What's the worst case we haven't thought of?",
            },
            {
                "id": "confidence",
                "type": "scale",
                "text": "Confidence in failure coverage?",
                "min": 1,
                "max": 10,
            },
        ],
    },
    "end_to_end": {
        "name": "End-to-End Verification",
        "source": "End-to-end integrity",
        "questions": [
            {
                "id": "integrity_contract",
                "type": "open",
                "text": "What's the data integrity contract? (exactly-once, at-least-once?)",
            },
            {
                "id": "silent_corruption",
                "type": "open",
                "text": "Where could silent corruption occur?",
            },
            {
                "id": "verification",
                "type": "choice",
                "text": "What's our verification mechanism?",
                "options": [
                    "application-layer checksums", "idempotency keys",
                    "audit log", "reconciliation job", "manual spot-check",
                    "none",
                ],
            },
            {
                "id": "on_failure",
                "type": "choice",
                "text": "What happens when verification fails?",
                "options": [
                    "alert + halt", "alert + continue",
                    "auto-retry", "degraded mode", "not defined",
                ],
            },
            {
                "id": "confidence",
                "type": "scale",
                "text": "Confidence in data integrity?",
                "min": 1,
                "max": 10,
            },
        ],
    },
    "ethics_triage": {
        "name": "Ethics Triage",
        "source": "Privacy & ethics review",
        "questions": [
            {
                "id": "data_type",
                "type": "choice",
                "text": "What user data does this touch?",
                "options": [
                    "personally identifiable info", "financial data",
                    "health data", "location data", "behavioral data",
                    "no user data — internal only",
                ],
                "multiple": True,
            },
            {
                "id": "data_minimization",
                "type": "scale",
                "text": "Do we actually need this data?",
                "min": 1,
                "max": 10,
                "labels": {"1": "Absolutely need it", "10": "Could delete it"},
            },
            {
                "id": "consent",
                "type": "choice",
                "text": "What's the consent mechanism?",
                "options": [
                    "explicit opt-in", "implicit (part of ToS)",
                    "opt-out", "no consent collected",
                ],
            },
            {
                "id": "retention",
                "type": "open",
                "text": "What's the retention and deletion policy?",
            },
            {
                "id": "worst_case",
                "type": "open",
                "text": "If leaked, what's the worst outcome?",
            },
            {
                "id": "confidence",
                "type": "scale",
                "text": "Confidence in ethical soundness?",
                "min": 1,
                "max": 10,
            },
        ],
    },
    "reversibility": {
        "name": "Reversibility (one-way vs two-way door)",
        "source": "Decision reversibility",
        "questions": [
            {
                "id": "door",
                "type": "choice",
                "text": "Is this a one-way or two-way door?",
                "options": [
                    "two-way (easy to undo)",
                    "two-way but costly to undo",
                    "one-way (hard/impossible to undo)",
                ],
            },
            {
                "id": "undo_cost",
                "type": "open",
                "text": "If wrong, what does it cost to reverse — time, money, trust?",
            },
            {
                "id": "blast_if_wrong",
                "type": "open",
                "text": "Who/what is harmed if this is wrong and we can't undo it?",
            },
            {
                "id": "confidence",
                "type": "scale",
                "text": "Confidence this is the right call?",
                "min": 1,
                "max": 10,
            },
        ],
    },
    "pre_mortem": {
        "name": "Pre-Mortem (assume it failed)",
        "source": "Pre-mortem analysis",
        "questions": [
            {
                "id": "failure_story",
                "type": "open",
                "text": "It's six months later and this decision failed badly. Write the story — what happened?",
            },
            {
                "id": "top_risk",
                "type": "open",
                "text": "Of those failure causes, which is most likely?",
            },
            {
                "id": "early_warning",
                "type": "open",
                "text": "What early signal would tell us it's going wrong — and are we watching for it?",
            },
            {
                "id": "preventable",
                "type": "scale",
                "text": "How preventable is the top risk, if we act now?",
                "min": 1,
                "max": 10,
                "labels": {"1": "Unavoidable", "10": "Fully preventable"},
            },
        ],
    },
    "second_order": {
        "name": "Second-Order Effects (and then what?)",
        "source": "Second-order thinking",
        "questions": [
            {
                "id": "first_order",
                "type": "open",
                "text": "What's the immediate, intended effect?",
            },
            {
                "id": "second_order",
                "type": "open",
                "text": "And then what? What does that effect cause in turn?",
            },
            {
                "id": "third_order",
                "type": "open",
                "text": "And then what after that? Any compounding or delayed consequences?",
            },
            {
                "id": "who_else",
                "type": "open",
                "text": "Who else is affected that isn't in the room?",
            },
        ],
    },
    "agentops_trajectory": {
        "name": "AgentOps Trajectory Evaluation",
        "source": "Agent trajectory evaluation",
        "questions": [
            {
                "id": "reasoning_path",
                "type": "open",
                "text": "What was the agent's reasoning path?",
            },
            {
                "id": "trajectory_score",
                "type": "scale",
                "text": "Trajectory quality score",
                "min": 1,
                "max": 10,
                "labels": {
                    "1": "No reasoning",
                    "5": "Some reasoning, missing alternatives",
                    "10": "Full reasoning + calibration",
                },
            },
            {
                "id": "calibration",
                "type": "choice",
                "text": "Did the agent correctly calibrate its confidence?",
                "options": [
                    "overconfident", "underconfident",
                    "well-calibrated", "no confidence expressed",
                ],
            },
            {
                "id": "improvement",
                "type": "open",
                "text": "What would improve this trajectory?",
            },
            {
                "id": "correctness",
                "type": "choice",
                "text": "Was the final decision correct?",
                "options": [
                    "correct", "partially correct",
                    "incorrect", "cannot determine yet",
                ],
            },
        ],
    },
}


# ── Convene: which hats for which decision (the Blue-Hat conductor) ─────────

HAT_TRIGGERS: dict[str, list[str]] = {
    "tradeoff_matrix": ["vs", "versus", "choose between", "trade-off", "tradeoff",
                        "option", "alternative", "which one", "build vs buy", "or "],
    "failure_modes": ["fail", "outage", "reliability", "resilience", "fault",
                      "crash", "scale", "load", "downtime", "availability"],
    "end_to_end": ["data integrity", "consistency", "exactly-once", "idempoten",
                   "corruption", "pipeline", "reconcile", "sync"],
    "ethics_triage": ["user data", "privacy", "consent", "pii", "personal data",
                      "gdpr", "dpdp", "tracking", "health data", "financial data"],
    "reversibility": ["irreversible", "permanent", "delete", "drop", "migration",
                      "rename", "schema", "production", "deploy", "launch", "rollout"],
    "pre_mortem": ["high-stakes", "risky", "big bet", "launch", "critical", "bet on"],
    "second_order": ["incentive", "policy", "pricing", "long-term", "downstream",
                     "ripple", "side effect", "behaviou", "culture"],
    "agentops_trajectory": ["agent", "trajectory", "reasoning path", "autonomous",
                            "llm decision", "self-improv"],
}

# Words that mark a high-stakes / irreversible decision → always add safety hats.
_HIGH_STAKES = ("irreversible", "permanent", "production", "delete", "drop ",
                "migration", "launch", "deploy", "schema", "payment", "billing",
                "security", "auth", "credential")


def _fts_escape(query: str) -> str:
    """Quote each term so FTS5 treats it as a literal (trigram-safe)."""
    terms = [t for t in re.findall(r"\w+", (query or "").lower()) if t]
    if not terms:
        return '""'
    return " OR ".join(f'"{t}"' for t in terms)


def _trigram_fuzzy(query: str) -> str:
    """Typo-tolerant FTS query: OR the overlapping trigrams of each term."""
    terms = [t for t in re.findall(r"\w+", (query or "").lower()) if len(t) >= 3]
    grams = set()
    for t in terms:
        for i in range(len(t) - 2):
            grams.add(t[i:i + 3])
    return " OR ".join(f'"{g}"' for g in sorted(grams))


# ── Decision Log Database ─────────────────────────────────────────────────

def _get_db_path() -> Path:
    """Get or create the decision log database path."""
    decisions_dir = Path.home() / ".hermes" / "decisions"
    decisions_dir.mkdir(parents=True, exist_ok=True)
    return decisions_dir / "decision_log.db"


def _init_db(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Initialize the SQLite decision log database.

    Schema-safe: if a ``decisions`` table from an incompatible older version
    is found (missing the ``created_at`` column), it is archived to
    ``decisions_legacy_<ts>`` rather than dropped, so no data is lost and the
    current schema can be created cleanly.
    """
    import time

    if db_path is None:
        db_path = _get_db_path()
    conn = sqlite3.connect(str(db_path))

    existing_cols = [r[1] for r in conn.execute("PRAGMA table_info(decisions)").fetchall()]
    if existing_cols and "created_at" not in existing_cols:
        legacy_name = f"decisions_legacy_{int(time.time())}"
        conn.execute(f"ALTER TABLE decisions RENAME TO {legacy_name}")
        conn.commit()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            context TEXT,
            session_id TEXT,
            confidence REAL DEFAULT 1.0,
            created_at TEXT DEFAULT (datetime('now')),
            reviewed INTEGER DEFAULT 0,
            archived INTEGER DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_decisions_pattern
        ON decisions(pattern)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_decisions_created
        ON decisions(created_at)
    """)

    # Full-text search over the decision log (trigram → typo-tolerant, substring).
    conn.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS decisions_fts USING fts5(
            question, answer, context, pattern,
            content='decisions', content_rowid='id', tokenize='trigram'
        )
    """)
    conn.executescript("""
        CREATE TRIGGER IF NOT EXISTS decisions_ai AFTER INSERT ON decisions BEGIN
            INSERT INTO decisions_fts(rowid, question, answer, context, pattern)
            VALUES (new.id, new.question, new.answer, new.context, new.pattern);
        END;
        CREATE TRIGGER IF NOT EXISTS decisions_ad AFTER DELETE ON decisions BEGIN
            INSERT INTO decisions_fts(decisions_fts, rowid, question, answer, context, pattern)
            VALUES ('delete', old.id, old.question, old.answer, old.context, old.pattern);
        END;
        CREATE TRIGGER IF NOT EXISTS decisions_au AFTER UPDATE ON decisions BEGIN
            INSERT INTO decisions_fts(decisions_fts, rowid, question, answer, context, pattern)
            VALUES ('delete', old.id, old.question, old.answer, old.context, old.pattern);
            INSERT INTO decisions_fts(rowid, question, answer, context, pattern)
            VALUES (new.id, new.question, new.answer, new.context, new.pattern);
        END;
    """)
    conn.commit()
    return conn


# ── Question Engine ───────────────────────────────────────────────────────

class QuestionEngine:
    """Deterministic structured question engine for council decision patterns."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or _get_db_path()
        self.conn = _init_db(self.db_path)

    def get_patterns(self) -> dict:
        """Return all available pattern names and metadata."""
        return {
            name: {"name": p["name"], "source": p["source"]}
            for name, p in PATTERNS.items()
        }

    def get_questions(self, pattern: str) -> list:
        """Get structured questions for a given pattern name."""
        if pattern not in PATTERNS:
            raise ValueError(
                f"Unknown pattern '{pattern}'. "
                f"Available: {', '.join(PATTERNS.keys())}"
            )
        return copy.deepcopy(PATTERNS[pattern]["questions"])

    def convene(self, decision: str, max_hats: int = 4) -> dict:
        """The Blue-Hat conductor: pick the hats this decision needs and lay out
        their questions. Answer each hat independently, then call synthesize().

        Selection is deterministic keyword scoring; high-stakes/irreversible
        decisions always get the reversibility + pre-mortem safety hats.
        """
        low = (decision or "").lower()
        scored: dict[str, int] = {}
        for hat, kws in HAT_TRIGGERS.items():
            hits = sum(1 for k in kws if k in low)
            if hits:
                scored[hat] = scored.get(hat, 0) + hits
        if any(w in low for w in _HIGH_STAKES):
            scored["reversibility"] = scored.get("reversibility", 0) + 2
            scored["pre_mortem"] = scored.get("pre_mortem", 0) + 1
        if not scored:  # sensible default council
            scored = {"tradeoff_matrix": 1, "reversibility": 1, "pre_mortem": 1}

        hats = [h for h, _ in sorted(scored.items(), key=lambda kv: -kv[1])][:max_hats]
        return {
            "decision": decision,
            "hats": hats,
            "deliberation": {
                h: {"name": PATTERNS[h]["name"],
                    "questions": copy.deepcopy(PATTERNS[h]["questions"])}
                for h in hats
            },
            "guidance": (
                "Answer each hat independently — don't let one lens bias another "
                "(parallel thinking). Then call synthesize() with the answers."
            ),
        }

    def synthesize(self, answers_by_pattern: dict) -> dict:
        """Aggregate hat answers into a decision-readiness verdict.

        Deterministic: averages the confidence-style scores and applies rules
        that surface blind spots (flags) and hard stops (blockers). Turns a
        questionnaire into actual decision support — no LLM, no drift.
        """
        def num(v):
            try:
                return float(v)
            except (TypeError, ValueError):
                return None

        flags: list[str] = []
        blockers: list[str] = []
        scores: list[float] = []

        for pat, ans in (answers_by_pattern or {}).items():
            if not isinstance(ans, dict):
                continue
            for ck in ("confidence", "preventable", "trajectory_score"):
                n = num(ans.get(ck))
                if n is not None:
                    scores.append(n)

            if pat == "failure_modes" and ans.get("mitigation") == "no mitigation":
                flags.append("Failure modes named but no mitigation chosen.")
            if pat == "end_to_end" and ans.get("on_failure") == "not defined":
                flags.append("No defined behaviour when end-to-end verification fails.")
            if pat == "ethics_triage":
                dt = str(ans.get("data_type", ""))
                if ans.get("consent") == "no consent collected" and "no user data" not in dt:
                    blockers.append("Touches user data with no consent mechanism — ethics blocker.")
            if pat == "reversibility" and str(ans.get("door", "")).startswith("one-way"):
                flags.append("One-way-door decision — demands extra rigor; make sure a pre-mortem was run.")
            if pat == "pre_mortem":
                if not str(ans.get("failure_story", "")).strip():
                    flags.append("Pre-mortem not filled in — write the failure story before committing.")
                elif not str(ans.get("early_warning", "")).strip():
                    flags.append("No early-warning signal identified for the top risk.")
            if pat == "tradeoff_matrix" and not str(ans.get("deprioritized", "")).strip():
                flags.append("Trade-off chosen without naming what's being deprioritized.")

        readiness = round(sum(scores) / len(scores), 1) if scores else None
        if blockers:
            rec = "BLOCKED — resolve blockers before proceeding"
        elif flags and (readiness is None or readiness < 6):
            rec = "NOT READY — address the flags"
        elif flags:
            rec = "PROCEED WITH CAUTION"
        else:
            rec = "READY"

        return {
            "readiness_score": readiness,
            "recommendation": rec,
            "blockers": blockers,
            "flags": flags,
            "hats_synthesized": list((answers_by_pattern or {}).keys()),
        }

    def search_decisions(self, query: str, limit: int = 20) -> list:
        """Full-text search the decision log (trigram FTS, LIKE fallback)."""
        try:
            cur = self.conn.execute(
                "SELECT d.* FROM decisions_fts f JOIN decisions d ON d.id = f.rowid "
                "WHERE decisions_fts MATCH ? ORDER BY rank LIMIT ?",
                (_fts_escape(query), limit),
            )
            cols = [c[0] for c in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            if rows:
                return rows
            # Typo-tolerant fallback: OR the query's trigrams (clouflare→cloudflare).
            fuzzy = _trigram_fuzzy(query)
            if fuzzy:
                cur = self.conn.execute(
                    "SELECT d.* FROM decisions_fts f JOIN decisions d ON d.id = f.rowid "
                    "WHERE decisions_fts MATCH ? ORDER BY rank LIMIT ?", (fuzzy, limit),
                )
                cols = [c[0] for c in cur.description]
                rows = [dict(zip(cols, r)) for r in cur.fetchall()]
                if rows:
                    return rows
        except Exception:
            pass
        like = f"%{query}%"
        cur = self.conn.execute(
            "SELECT * FROM decisions WHERE question LIKE ? OR answer LIKE ? OR context LIKE ? "
            "ORDER BY created_at DESC LIMIT ?", (like, like, like, limit),
        )
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def log_decision(
        self,
        pattern: str,
        question: str,
        answer: str,
        context: Optional[str] = None,
        session_id: Optional[str] = None,
        confidence: float = 1.0,
    ) -> int:
        """Log a decision answer to the database."""
        cur = self.conn.execute(
            """INSERT INTO decisions (pattern, question, answer, context, session_id, confidence)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (pattern, question, answer, context, session_id, confidence),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_decision(self, decision_id: int) -> Optional[dict]:
        """Retrieve a decision by ID."""
        cur = self.conn.execute(
            "SELECT * FROM decisions WHERE id = ?", (decision_id,)
        )
        row = cur.fetchone()
        if row is None:
            return None
        columns = [desc[0] for desc in cur.description]
        return dict(zip(columns, row))

    def get_decisions_by_pattern(self, pattern: str) -> list:
        """Get all decisions for a given pattern."""
        cur = self.conn.execute(
            "SELECT * FROM decisions WHERE pattern = ? ORDER BY created_at DESC",
            (pattern,),
        )
        columns = [desc[0] for desc in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]

    def get_unreviewed(self) -> list:
        """Get all decisions that haven't been reviewed."""
        cur = self.conn.execute(
            "SELECT * FROM decisions WHERE reviewed = 0 ORDER BY created_at ASC"
        )
        columns = [desc[0] for desc in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]

    def mark_reviewed(self, decision_id: int) -> None:
        """Mark a decision as reviewed."""
        self.conn.execute(
            "UPDATE decisions SET reviewed = 1 WHERE id = ?", (decision_id,)
        )
        self.conn.commit()

    def stats(self) -> dict:
        """Get summary statistics."""
        total = self.conn.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]
        by_pattern = self.conn.execute(
            "SELECT pattern, COUNT(*) FROM decisions GROUP BY pattern"
        ).fetchall()
        unreviewed = self.conn.execute(
            "SELECT COUNT(*) FROM decisions WHERE reviewed = 0"
        ).fetchone()[0]
        return {
            "total_decisions": total,
            "by_pattern": dict(by_pattern),
            "unreviewed": unreviewed,
            "db_path": str(self.db_path),
        }

    def close(self) -> None:
        """Close the database connection."""
        self.conn.close()
