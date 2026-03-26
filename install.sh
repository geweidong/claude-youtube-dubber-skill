#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_LINK="$HOME/.claude/skills/claude-youtube-dubber-skill"

mkdir -p "$HOME/.claude/skills"
ln -sfn "$ROOT_DIR" "$SKILL_LINK"

if [[ ! -d "$ROOT_DIR/.venv" ]]; then
  python3 -m venv "$ROOT_DIR/.venv"
fi

"$ROOT_DIR/.venv/bin/pip" install --upgrade pip
"$ROOT_DIR/.venv/bin/pip" install -r "$ROOT_DIR/requirements.txt"
"$ROOT_DIR/.venv/bin/pip" install -e "$ROOT_DIR"

cat <<EOF
Installed skill link:
  $SKILL_LINK -> $ROOT_DIR

Next steps:
1. Copy .env.example to .env and fill in API keys
2. Install system dependencies: ffmpeg, yt-dlp
3. Optional: put valid YouTube cookies into $ROOT_DIR/cookies.txt
4. In Claude, use:
   /youtube https://www.youtube.com/watch?v=nxwkn9Dt9-I 东北口音
EOF
