#!/usr/bin/env bash
# Daily run: Claude Code makes the next topic in topics.md, in English and Hindi, and publishes to the Drive folder.
# Started by Windows Task Scheduler:  wsl.exe -d Ubuntu -- bash -lc "~/video-engine/scripts/daily.sh"
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
mkdir -p logs
LOG="logs/$(date +%F).log"
exec >>"$LOG" 2>&1
echo "=== start $(date) ==="

# Settings live in scripts/settings.env (not committed); see scripts/settings.example.env
[ -f scripts/settings.env ] && source scripts/settings.env
: "${VENGINE_PUBLISH_DIR:?set VENGINE_PUBLISH_DIR in scripts/settings.env}"
export VENGINE_PUBLISH_DIR
export VENGINE_JOBS="${VENGINE_JOBS:-$(( $(nproc) > 2 ? $(nproc) - 1 : 1 ))}"

git pull --ff-only || echo "git pull failed; continuing with local copy"

claude -p "$(cat scripts/daily_prompt.md)" \
  --allowedTools "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch,TodoWrite" \
  --max-turns 400

echo "=== end $(date) ==="
