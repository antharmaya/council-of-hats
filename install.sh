#!/usr/bin/env bash
set -euo pipefail

# Council of Hats — install script
# Installs the council-decision-layer and privacy-ethics-checklist skills into
# Hermes Agent from a pinned release tag (not from main).
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/antharmaya/council-of-hats/v0.2.1/install.sh | bash
#
# Overrides:
#   COUNCIL_VERSION=v0.2.1        release tag to install
#   HERMES_SKILLS_DIR=~/.hermes/skills

COUNCIL_VERSION="${COUNCIL_VERSION:-v0.2.1}"
HERMES_SKILLS_DIR="${HERMES_SKILLS_DIR:-$HOME/.hermes/skills}"
DECISIONS_DIR="$HOME/.hermes/decisions"   # where tools/question_engine.py writes its log
TARBALL="https://github.com/antharmaya/council-of-hats/archive/refs/tags/${COUNCIL_VERSION}.tar.gz"

for bin in curl tar python3; do
    command -v "$bin" >/dev/null 2>&1 || { echo "error: $bin is required" >&2; exit 1; }
done

TMP_DIR=$(mktemp -d)
STAGES=()
cleanup() { rm -rf "$TMP_DIR" ${STAGES[@]+"${STAGES[@]}"}; }
trap cleanup EXIT

echo "Installing Council of Hats ${COUNCIL_VERSION}"
echo "-> downloading $TARBALL"
curl -fsSL "$TARBALL" | tar -xz -C "$TMP_DIR" --strip-components=1 || {
    echo "error: could not download ${COUNCIL_VERSION} (does the tag exist?)" >&2
    exit 1
}
SRC="$TMP_DIR"
for required in SKILL.md tools/question_engine.py privacy-ethics-checklist/SKILL.md; do
    [ -e "$SRC/$required" ] || { echo "error: archive is missing $required" >&2; exit 1; }
done

mkdir -p "$HERMES_SKILLS_DIR"

# Replace a skill directory as a unit: stage next to the target, then swap with
# two renames on the same filesystem. Re-running never nests or leaves old files.
replace_dir() {
    local name="$1"; shift
    local target="$HERMES_SKILLS_DIR/$name"
    local stage="$HERMES_SKILLS_DIR/.${name}.new.$$"
    local old="$HERMES_SKILLS_DIR/.${name}.old.$$"
    STAGES+=("$stage")
    rm -rf "$stage"
    mkdir -p "$stage"
    for item in "$@"; do
        # optional files (LICENSE, CHANGELOG.md) may be absent in older tags
        if [ -e "$item" ]; then cp -R "$item" "$stage/"; fi
    done
    if [ -e "$target" ]; then
        mv "$target" "$old"
    fi
    mv "$stage" "$target"
    rm -rf "$old"
    echo "-> installed $target"
}

replace_dir council-decision-layer \
    "$SRC/SKILL.md" "$SRC/README.md" "$SRC/LICENSE" "$SRC/CHANGELOG.md" \
    "$SRC/patterns" "$SRC/references" "$SRC/tools"
replace_dir privacy-ethics-checklist "$SRC/privacy-ethics-checklist/SKILL.md"

# Initialise the decision log with the engine's own schema (single source of truth).
mkdir -p "$DECISIONS_DIR"
python3 - "$HERMES_SKILLS_DIR/council-decision-layer" "$DECISIONS_DIR/decision_log.db" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from tools.question_engine import _init_db
_init_db(Path(sys.argv[2])).close()
print(f"-> decision log ready at {sys.argv[2]}")
PY

CLI="python3 $HERMES_SKILLS_DIR/council-decision-layer/tools/cli.py"
echo ""
echo "Council of Hats ${COUNCIL_VERSION} installed."
echo ""
echo "Next steps:"
echo "  1. Convene from the shell:   $CLI convene \"Cloudflare vs Vercel for the API\""
echo "  2. Review logged decisions:  $CLI review"
echo "  3. Inside Hermes:            hermes chat -s council-decision-layer -q \"Convene the council: Cloudflare vs Vercel\""
