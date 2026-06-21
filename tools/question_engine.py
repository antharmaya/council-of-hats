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
