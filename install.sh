#!/usr/bin/env bash
set -euo pipefail

# Council Decision Layer — Install Script
# Installs the council-decision-layer skill into Hermes Agent.
# Usage: curl -fsSL https://raw.githubusercontent.com/antharmaya/council-decision-layer/main/install.sh | bash

HERMES_SKILLS_DIR="${HERMES_SKILLS_DIR:-$HOME/.hermes/skills}"
COUNCIL_DECISIONS_DIR="${COUNCIL_DECISIONS_DIR:-$HOME/.hermes/decisions}"
REPO="https://github.com/antharmaya/council-decision-layer.git"
TMP_DIR=$(mktemp -d)

cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

echo "📦 Installing Council Decision Layer..."

# Clone the repo
echo "→ Cloning from $REPO"
git clone --depth 1 "$REPO" "$TMP_DIR" 2>/dev/null || {
    echo "❌ Failed to clone repository"
    exit 1
}

# Create skills directory
mkdir -p "$HERMES_SKILLS_DIR"

# Copy skill files
echo "→ Installing skill to $HERMES_SKILLS_DIR"
cp -r "$TMP_DIR" "$HERMES_SKILLS_DIR/council-decision-layer"

# Copy privacy-ethics-checklist skill
echo "→ Installing privacy-ethics-checklist skill"
cp -r "$TMP_DIR/privacy-ethics-checklist" "$HERMES_SKILLS_DIR/"

# Create decisions directory
echo "→ Creating decision log directory"
mkdir -p "$COUNCIL_DECISIONS_DIR"

# Initialize the database
echo "→ Initializing decision log database"
python3 -c "
import sqlite3
from pathlib import Path
db_path = Path('$COUNCIL_DECISIONS_DIR') / 'decision_log.db'
conn = sqlite3.connect(str(db_path))
conn.execute('''CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    context TEXT,
    session_id TEXT,
    confidence REAL DEFAULT 1.0,
    created_at TEXT DEFAULT (datetime(\"now\")),
    reviewed INTEGER DEFAULT 0,
    archived INTEGER DEFAULT 0
)''')
conn.execute('CREATE INDEX IF NOT EXISTS idx_decisions_pattern ON decisions(pattern)')
conn.execute('CREATE INDEX IF NOT EXISTS idx_decisions_created ON decisions(created_at)')
conn.commit()
conn.close()
print('✅ Database initialized')
"

echo ""
echo "✅ Council Decision Layer installed successfully!"
echo ""
echo "Next steps:"
echo "  1. Restart Hermes Agent to load the skill"
echo "  2. Try: hermes tool ask_structured_question --pattern tradeoff_matrix"
echo "  3. Review decisions: hermes tool ask_structured_question --review"
