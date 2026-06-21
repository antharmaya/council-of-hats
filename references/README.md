# Decision Log Schema

Location: `~/.hermes/decisions/decision_log.db`

## Schema

```sql
CREATE TABLE decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern TEXT NOT NULL,           -- pattern name (tradeoff_matrix, etc.)
    question TEXT NOT NULL,          -- the question asked
    answer TEXT NOT NULL,            -- the user's answer
    context TEXT,                    -- surrounding decision context
    session_id TEXT,                 -- Hermes session ID
    confidence REAL DEFAULT 1.0,     -- user's stated confidence
    created_at TEXT DEFAULT (datetime('now')),
    reviewed INTEGER DEFAULT 0,
    archived INTEGER DEFAULT 0
);

CREATE INDEX idx_decisions_pattern ON decisions(pattern);
CREATE INDEX idx_decisions_created ON decisions(created_at);
```
