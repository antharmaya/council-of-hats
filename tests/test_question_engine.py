"""
Comprehensive tests for the Council Decision Layer.

Tests cover:
- Question engine: pattern lookup, question structure, edge cases
- Decision log: CRUD operations, persistence, indexing
- Edge cases: unknown patterns, empty answers, concurrent access
- All 5 patterns have correct question structure
"""

import json
import os
import sqlite3
import tempfile
from pathlib import Path
from datetime import datetime, timezone

import pytest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.question_engine import (
    QuestionEngine,
    PATTERNS,
    _init_db,
    _get_db_path,
)


# ══════════════════════════════════════════════════════════════════════════
#  FIXTURES
# ══════════════════════════════════════════════════════════════════════════


@pytest.fixture
def engine():
    """Create a QuestionEngine with a temporary database."""
    db_path = Path(tempfile.gettempdir()) / f"council-test-{os.getpid()}.db"
    if db_path.exists():
        db_path.unlink()
    eng = QuestionEngine(db_path=db_path)
    yield eng
    eng.close()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def populated_engine(engine):
    """Engine with sample decisions already logged."""
    engine.log_decision(
        "tradeoff_matrix", "Cloud vs self-host?",
        "Cloud — Workers for edge, Vercel for frontend.",
        context="PhotoSelect backend decision",
        session_id="test-sess-001",
    )
    engine.log_decision(
        "failure_modes", "Blast radius?",
        "Single user session, ~50 users max.",
        context="Initial deployment",
        session_id="test-sess-001",
    )
    engine.log_decision(
        "ethics_triage", "Data type?",
        "PII — email addresses and session cookies.",
        context="User auth feature",
        session_id="test-sess-002",
    )
    return engine


# ══════════════════════════════════════════════════════════════════════════
#  TEST: PATTERN REGISTRY
# ══════════════════════════════════════════════════════════════════════════


class TestPatternRegistry:
    """Test that all patterns are properly registered."""

    def test_all_patterns_defined(self):
        """All expected patterns must exist — 5 expert hats + 3 universal lenses."""
        expected = {"tradeoff_matrix", "failure_modes", "end_to_end",
                    "ethics_triage", "agentops_trajectory",
                    "reversibility", "pre_mortem", "second_order"}
        assert set(PATTERNS.keys()) == expected, \
            f"Missing patterns: {expected - set(PATTERNS.keys())}"

    def test_each_pattern_has_metadata(self):
        """Every pattern must have name, source, and questions."""
        for name, pattern in PATTERNS.items():
            assert "name" in pattern, f"{name} missing 'name'"
            assert "source" in pattern, f"{name} missing 'source'"
            assert "questions" in pattern, f"{name} missing 'questions'"

    def test_each_pattern_has_at_least_3_questions(self):
        """Every pattern must have 3-6 questions."""
        for name, pattern in PATTERNS.items():
            q_count = len(pattern["questions"])
            assert 3 <= q_count <= 6, \
                f"{name} has {q_count} questions (expected 3-6)"

    def test_all_question_types_valid(self):
        """Each question must have valid type and required fields."""
        valid_types = {"choice", "scale", "open"}
        for name, pattern in PATTERNS.items():
            for q in pattern["questions"]:
                assert "id" in q, f"{name} question missing 'id'"
                assert "type" in q, f"{name} question {q['id']} missing 'type'"
                assert q["type"] in valid_types, \
                    f"{name} question {q['id']} has invalid type '{q['type']}'"
                assert "text" in q, f"{name} question {q['id']} missing 'text'"

    def test_choice_questions_have_options(self):
        """Choice-type questions must have an options list."""
        for name, pattern in PATTERNS.items():
            for q in pattern["questions"]:
                if q["type"] == "choice":
                    assert "options" in q, \
                        f"{name} choice question {q['id']} missing 'options'"
                    assert len(q["options"]) >= 1

    def test_scale_questions_have_min_max(self):
        """Scale-type questions must have min and max."""
        for name, pattern in PATTERNS.items():
            for q in pattern["questions"]:
                if q["type"] == "scale":
                    assert "min" in q, f"{name} scale {q['id']} missing 'min'"
                    assert "max" in q, f"{name} scale {q['id']} missing 'max'"
                    assert q["min"] < q["max"]


# ══════════════════════════════════════════════════════════════════════════
#  TEST: QUESTION ENGINE
# ══════════════════════════════════════════════════════════════════════════


class TestQuestionEngine:
    """Test the QuestionEngine query methods."""

    def test_get_patterns_returns_all(self, engine):
        """get_patterns() returns all 8 patterns with metadata."""
        patterns = engine.get_patterns()
        assert len(patterns) == 8
        for name, meta in patterns.items():
            assert "name" in meta
            assert "source" in meta

    def test_get_questions_valid_pattern(self, engine):
        """get_questions() returns correct questions for valid pattern."""
        questions = engine.get_questions("tradeoff_matrix")
        assert len(questions) >= 3
        assert any(q["id"] == "comparison" for q in questions)

    def test_get_questions_invalid_pattern(self, engine):
        """get_questions() raises ValueError for unknown pattern."""
        with pytest.raises(ValueError, match="Unknown pattern"):
            engine.get_questions("nonexistent_pattern")

    def test_get_questions_for_each_pattern(self, engine):
        """All 5 patterns return valid questions."""
        for pattern in PATTERNS:
            questions = engine.get_questions(pattern)
            assert len(questions) >= 3
            for q in questions:
                assert q["type"] in ("choice", "scale", "open")

    def test_get_questions_immutable(self, engine):
        """Returned questions should not mutate the registry."""
        questions = engine.get_questions("tradeoff_matrix")
        original_count = len(questions)
        questions.append({"id": "fake", "type": "open", "text": "Fake?"})
        assert len(engine.get_questions("tradeoff_matrix")) == original_count


# ══════════════════════════════════════════════════════════════════════════
#  TEST: DECISION LOG CRUD
# ══════════════════════════════════════════════════════════════════════════


class TestDecisionLog:
    """Test SQLite-backed decision log operations."""

    def test_log_decision_returns_id(self, engine):
        """log_decision() returns a positive integer ID."""
        decision_id = engine.log_decision(
            "tradeoff_matrix", "Question?", "Answer"
        )
        assert isinstance(decision_id, int)
        assert decision_id > 0

    def test_log_and_retrieve(self, engine):
        """A logged decision can be retrieved by ID."""
        decision_id = engine.log_decision(
            "tradeoff_matrix",
            "Cloud vs self-host?",
            "Cloudflare Workers",
            context="API layer decision",
            session_id="test-001",
            confidence=0.85,
        )
        retrieved = engine.get_decision(decision_id)
        assert retrieved is not None
        assert retrieved["pattern"] == "tradeoff_matrix"
        assert retrieved["question"] == "Cloud vs self-host?"
        assert retrieved["answer"] == "Cloudflare Workers"
        assert retrieved["context"] == "API layer decision"
        assert retrieved["session_id"] == "test-001"
        assert retrieved["confidence"] == 0.85
        assert retrieved["reviewed"] == 0

    def test_get_nonexistent_decision(self, engine):
        """get_decision() returns None for nonexistent ID."""
        assert engine.get_decision(99999) is None

    def test_log_multiple_decisions(self, populated_engine):
        """Multiple decisions can be logged and counted."""
        stats = populated_engine.stats()
        assert stats["total_decisions"] == 3

    def test_get_decisions_by_pattern(self, populated_engine):
        """Filter decisions by pattern name."""
        decisions = populated_engine.get_decisions_by_pattern("tradeoff_matrix")
        assert len(decisions) == 1
        assert decisions[0]["pattern"] == "tradeoff_matrix"

        decisions = populated_engine.get_decisions_by_pattern("failure_modes")
        assert len(decisions) == 1

    def test_get_decisions_by_pattern_empty(self, engine):
        """Getting decisions for a pattern with no entries returns empty list."""
        decisions = engine.get_decisions_by_pattern("end_to_end")
        assert decisions == []

    def test_mark_reviewed(self, populated_engine):
        """Marking a decision as reviewed updates the flag."""
        unreviewed = populated_engine.get_unreviewed()
        assert len(unreviewed) == 3

        populated_engine.mark_reviewed(unreviewed[0]["id"])
        still_unreviewed = populated_engine.get_unreviewed()
        assert len(still_unreviewed) == 2

        # Verify the flag was persisted
        retrieved = populated_engine.get_decision(unreviewed[0]["id"])
        assert retrieved["reviewed"] == 1

    def test_get_unreviewed_order(self, populated_engine):
        """get_unreviewed() returns oldest first."""
        unreviewed = populated_engine.get_unreviewed()
        assert len(unreviewed) == 3
        # First logged should be first returned
        assert unreviewed[0]["pattern"] == "tradeoff_matrix"

    def test_stats_summary(self, populated_engine):
        """stats() returns correct summary."""
        stats = populated_engine.stats()
        assert stats["total_decisions"] == 3
        assert "tradeoff_matrix" in stats["by_pattern"]
        assert stats["by_pattern"]["tradeoff_matrix"] == 1
        assert stats["unreviewed"] == 3
        assert stats["db_path"] is not None

    def test_empty_stats(self, engine):
        """stats() on empty engine returns zeros."""
        stats = engine.stats()
        assert stats["total_decisions"] == 0
        assert stats["by_pattern"] == {}
        assert stats["unreviewed"] == 0


# ══════════════════════════════════════════════════════════════════════════
#  TEST: DATABASE INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════


class TestDatabaseInit:
    """Test SQLite schema creation and initialization."""

    def test_init_creates_tables(self, tmp_path):
        """_init_db() creates the decisions table."""
        db_path = tmp_path / "test_decisions.db"
        conn = _init_db(db_path)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = [t[0] for t in tables]
        assert "decisions" in table_names
        conn.close()

    def test_init_creates_indexes(self, tmp_path):
        """_init_db() creates indexes."""
        db_path = tmp_path / "test_indexes.db"
        conn = _init_db(db_path)
        indexes = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index'"
        ).fetchall()
        index_names = [i[0] for i in indexes]
        assert "idx_decisions_pattern" in index_names
        assert "idx_decisions_created" in index_names
        conn.close()

    def test_init_idempotent(self, tmp_path):
        """Calling _init_db() multiple times doesn't error."""
        db_path = tmp_path / "test_idempotent.db"
        conn1 = _init_db(db_path)
        conn1.close()
        conn2 = _init_db(db_path)
        conn2.close()  # Should not raise

    def test_db_schema_version(self, engine):
        """Database should have the expected columns."""
        decision_id = engine.log_decision("test", "Q", "A")
        retrieved = engine.get_decision(decision_id)
        expected_cols = {
            "id", "pattern", "question", "answer", "context",
            "session_id", "confidence", "created_at", "reviewed", "archived",
        }
        assert set(retrieved.keys()) == expected_cols, \
            f"Missing columns: {expected_cols - set(retrieved.keys())}"


# ══════════════════════════════════════════════════════════════════════════
#  TEST: EDGE CASES & INPUT VALIDATION
# ══════════════════════════════════════════════════════════════════════════


class TestEdgeCases:
    """Test edge cases and input validation."""

    def test_empty_answer(self, engine):
        """Empty string answers should be valid."""
        decision_id = engine.log_decision("test", "Q?", "")
        retrieved = engine.get_decision(decision_id)
        assert retrieved["answer"] == ""

    def test_long_content(self, engine):
        """Long answers should be storable."""
        long_answer = "X" * 10000
        decision_id = engine.log_decision(
            "tradeoff_matrix", "Long answer test?", long_answer
        )
        retrieved = engine.get_decision(decision_id)
        assert len(retrieved["answer"]) == 10000

    def test_unicode_answers(self, engine):
        """Unicode characters should be preserved."""
        answer = "世界 — नमस्ते — مرحبا"
        decision_id = engine.log_decision("ethics_triage", "Language?", answer)
        retrieved = engine.get_decision(decision_id)
        assert retrieved["answer"] == answer

    def test_special_characters_in_context(self, engine):
        """Special SQL characters in context should not break queries."""
        context = "It's a test with 'quotes' and \"double quotes\" and % and _"
        decision_id = engine.log_decision(
            "tradeoff_matrix", "SQL injection?", "No injection", context=context
        )
        retrieved = engine.get_decision(decision_id)
        assert retrieved["context"] == context

    def test_null_context_and_session(self, engine):
        """Context and session_id should be nullable."""
        decision_id = engine.log_decision("test", "Q?", "A")
        retrieved = engine.get_decision(decision_id)
        assert retrieved["context"] is None
        assert retrieved["session_id"] is None

    def test_negative_confidence(self, engine):
        """Negative confidence should be allowed (validation is app-level)."""
        decision_id = engine.log_decision("test", "Q?", "A", confidence=-1.0)
        retrieved = engine.get_decision(decision_id)
        assert retrieved["confidence"] == -1.0

    def test_high_confidence(self, engine):
        """High confidence values should be stored as-is."""
        decision_id = engine.log_decision("test", "Q?", "A", confidence=999.0)
        retrieved = engine.get_decision(decision_id)
        assert retrieved["confidence"] == 999.0

    def test_engine_close_then_reopen(self, tmp_path):
        """Engine should persist data across close/reopen."""
        db_path = tmp_path / "persist.db"
        eng1 = QuestionEngine(db_path=db_path)
        eng1.log_decision("tradeoff_matrix", "Q?", "A1")
        eng1.close()

        eng2 = QuestionEngine(db_path=db_path)
        stats = eng2.stats()
        assert stats["total_decisions"] == 1
        eng2.close()


# ══════════════════════════════════════════════════════════════════════════
#  TEST: TRADEOFF MATRIX SPECIFIC
# ══════════════════════════════════════════════════════════════════════════


class TestTradeoffMatrix:
    """Pattern-specific question structure tests."""

    def test_first_question_is_comparison(self, engine):
        """First tradeoff_matrix question should be a choice about what to compare."""
        questions = engine.get_questions("tradeoff_matrix")
        assert questions[0]["id"] == "comparison"
        assert questions[0]["type"] == "choice"

    def test_has_confidence_question(self, engine):
        """Every pattern should end with a confidence question."""
        questions = engine.get_questions("tradeoff_matrix")
        assert any(q["id"] == "confidence" for q in questions)
        assert questions[-1]["id"] == "confidence"


# ══════════════════════════════════════════════════════════════════════════
#  TEST: INTEGRATION — FULL WORKFLOW
# ══════════════════════════════════════════════════════════════════════════


class TestFullWorkflow:
    """End-to-end workflow test: load pattern → ask → log → review."""

    def test_complete_decision_workflow(self, engine):
        """Simulate a full decision cycle for one pattern."""
        # 1. Load pattern
        questions = engine.get_questions("tradeoff_matrix")
        assert len(questions) >= 3

        # 2. Answer each question
        decision_ids = []
        for q in questions:
            answer = f"Answer for {q['id']}"
            did = engine.log_decision(
                pattern="tradeoff_matrix",
                question=q["text"],
                answer=answer,
                context="Full workflow test",
                session_id="workflow-test",
                confidence=8.0 if q["id"] == "confidence" else None,
            )
            decision_ids.append(did)

        # 3. Verify all logged
        assert len(decision_ids) == len(questions)
        stats = engine.stats()
        assert stats["total_decisions"] == len(questions)
        assert stats["by_pattern"]["tradeoff_matrix"] == len(questions)

        # 4. Review all
        unreviewed = engine.get_unreviewed()
        for d in unreviewed:
            engine.mark_reviewed(d["id"])

        # 5. Verify no unreviewed remaining
        assert len(engine.get_unreviewed()) == 0

    def test_multi_pattern_workflow(self, engine):
        """Run decisions across multiple patterns."""
        patterns = ["tradeoff_matrix", "failure_modes", "end_to_end"]
        for pattern in patterns:
            questions = engine.get_questions(pattern)
            for q in questions[:2]:  # log 2 per pattern
                engine.log_decision(pattern, q["text"], f"Ans for {q['id']}")

        stats = engine.stats()
        assert stats["total_decisions"] == 6  # 3 patterns × 2 questions
        assert all(p in stats["by_pattern"] for p in patterns)


class TestLegacySchemaMigration:
    """An incompatible older decision_log.db must not crash the engine."""

    def test_legacy_schema_archived_not_dropped(self, tmp_path):
        db = tmp_path / "decision_log.db"
        # Simulate an older, incompatible schema (no created_at column) with data.
        conn = sqlite3.connect(str(db))
        conn.execute("CREATE TABLE decisions (id INTEGER PRIMARY KEY, timestamp TEXT, summary TEXT)")
        conn.execute("INSERT INTO decisions (timestamp, summary) VALUES ('t', 'old row')")
        conn.commit()
        conn.close()

        # Initializing the engine must succeed (archive legacy, build current schema).
        engine = QuestionEngine(db_path=db)
        did = engine.log_decision("tradeoff_matrix", "Q?", "A!")
        assert did >= 1
        assert engine.stats()["total_decisions"] == 1
        engine.close()

        # Legacy data preserved under a decisions_legacy_* table.
        conn = sqlite3.connect(str(db))
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        legacy = [t for t in tables if t.startswith("decisions_legacy_")]
        assert legacy, "legacy table should be archived, not dropped"
        assert conn.execute(f"SELECT COUNT(*) FROM {legacy[0]}").fetchone()[0] == 1
        conn.close()


class TestConveneAndSynthesis:
    """v0.2.0 — multi-hat convene, deterministic synthesis, FTS search."""

    def test_new_universal_lenses_exist(self, engine):
        for hat in ("reversibility", "pre_mortem", "second_order"):
            qs = engine.get_questions(hat)
            assert len(qs) >= 3

    def test_convene_picks_safety_hats_for_high_stakes(self, engine):
        c = engine.convene("Run an irreversible production schema migration")
        assert "reversibility" in c["hats"] and "pre_mortem" in c["hats"]
        assert all(h in c["deliberation"] for h in c["hats"])

    def test_convene_default_council_when_no_match(self, engine):
        c = engine.convene("xyzzy")
        assert len(c["hats"]) >= 1  # never empty

    def test_synthesize_flags_risky_decision(self, engine):
        v = engine.synthesize({
            "reversibility": {"door": "one-way (hard/impossible to undo)", "confidence": 4},
            "pre_mortem": {"failure_story": "", "early_warning": ""},
            "failure_modes": {"mitigation": "no mitigation", "confidence": 3},
        })
        assert v["recommendation"].startswith("NOT READY")
        assert v["readiness_score"] is not None and v["readiness_score"] < 6
        assert any("one-way" in f.lower() for f in v["flags"])

    def test_synthesize_blocks_on_ethics(self, engine):
        v = engine.synthesize({
            "ethics_triage": {"data_type": "personally identifiable info",
                              "consent": "no consent collected"},
        })
        assert v["recommendation"].startswith("BLOCKED")
        assert v["blockers"]

    def test_synthesize_clean_decision_ready(self, engine):
        v = engine.synthesize({"tradeoff_matrix": {"deprioritized": "ops simplicity", "confidence": 9}})
        assert v["recommendation"] == "READY"
        assert v["readiness_score"] == 9.0

    def test_search_exact_and_typo(self, engine):
        engine.log_decision("reversibility", "one-way?",
                            "Use Cloudflare R2 for object storage — two-way door")
        assert len(engine.search_decisions("cloudflare")) >= 1
        # trigram fuzzy fallback tolerates the typo
        assert len(engine.search_decisions("clouflare")) >= 1
