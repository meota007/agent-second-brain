#!/bin/sh
# Container entrypoint for the OpenCode engine.
set -eu

export VAULT_PATH="${VAULT_PATH:-/app/vault}"
export RUNTIME_DIR="${RUNTIME_DIR:-$HOME/.dbrain}"
export AGENT_ENGINE="${AGENT_ENGINE:-opencode}"
export OPENCODE_MODEL="${OPENCODE_MODEL:-opencode-go/deepseek-v4.1-flash}"

mkdir -p "$VAULT_PATH" "$RUNTIME_DIR" "$HOME/.config/opencode" "$HOME/.local/share/opencode"

# Global OpenCode config: the d-brain persona plus the vault persona. The
# vault's .claude/skills are discovered automatically (project compatibility).
cat > "$HOME/.config/opencode/opencode.json" <<JSON
{
  "\$schema": "https://opencode.ai/config.json",
  "instructions": [
    "/app/deploy/brain-system-opencode.md",
    "$VAULT_PATH/.claude/CLAUDE.md"
  ]
}
JSON

# Credentials: prefer the env-provided OpenCode Go key; otherwise keep the
# auth.json the user created with `opencode auth login` in the data volume.
if [ -n "${OPENCODE_GO_API_KEY:-}" ]; then
  python - "$OPENCODE_GO_API_KEY" <<'PY'
import json
import os
import sys

path = os.path.expanduser("~/.local/share/opencode/auth.json")
os.makedirs(os.path.dirname(path), exist_ok=True)
try:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
except (OSError, json.JSONDecodeError):
    data = {}
data["opencode-go"] = {"type": "api", "key": sys.argv[1]}
tmp = path + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(data, fh)
os.chmod(tmp, 0o600)
os.replace(tmp, path)
PY
fi

if [ -z "${TELEGRAM_BOT_TOKEN:-}" ] || [ -z "${DEEPGRAM_API_KEY:-}" ]; then
  echo "agent-second-brain: TELEGRAM_BOT_TOKEN and/or DEEPGRAM_API_KEY are empty."
  echo "Fill them in Easypanel > this service > Environment, then restart."
  echo "OpenCode login (once; alternative to OPENCODE_GO_API_KEY):"
  echo "  opencode auth login"
  echo "Container kept alive for configuration."
  exec sleep infinity
fi

exec uv run python -m d_brain
