#!/bin/sh
# Container entrypoint for the OpenCode engine.
set -eu

export VAULT_PATH="${VAULT_PATH:-/app/vault}"
export RUNTIME_DIR="${RUNTIME_DIR:-$HOME/.dbrain}"
export AGENT_ENGINE="${AGENT_ENGINE:-opencode}"
export OPENCODE_MODEL="${OPENCODE_MODEL:-opencode-go/deepseek-v4.1-flash}"

mkdir -p "$RUNTIME_DIR" "$HOME/.config/opencode" "$HOME/.local/share/opencode"

# A bind-mounted vault must already exist: creating a misspelled path would
# silently seed an empty vault that nobody sees in Obsidian.
if [ ! -d "$VAULT_PATH" ]; then
  echo "ERROR: VAULT_PATH does not exist inside the container: $VAULT_PATH"
  echo "Check the bind mount and the exact (case-sensitive) directory name."
  echo "Container kept alive for inspection."
  exec sleep infinity
fi

# Changing the vault changes the OpenCode workspace, so the stored session id
# would point at another directory. Drop it (context lives in the vault files).
STATE_FILE="$RUNTIME_DIR/vault.path"
if [ -f "$STATE_FILE" ] && [ "$(cat "$STATE_FILE")" != "$VAULT_PATH" ]; then
  echo "Vault path changed; clearing stored OpenCode session ids"
  rm -f "$RUNTIME_DIR/session.id" "$RUNTIME_DIR/cron/session.id"
fi
printf '%s\n' "$VAULT_PATH" > "$STATE_FILE"

# Seed the repository template (skills, MEMORY.md, goals, daily…) into a
# custom vault, never overwriting notes that are already there.
if [ ! -e "$VAULT_PATH/MEMORY.md" ]; then
  echo "Seeding vault template into $VAULT_PATH"
  cp -an /app/vault/. "$VAULT_PATH"/ || {
    echo "WARNING: could not seed the vault (permission denied?)."
    echo "On the host run: chown -R 1000:1000 $VAULT_PATH"
  }
fi

if [ ! -w "$VAULT_PATH" ]; then
  echo "WARNING: $VAULT_PATH is not writable by uid $(id -u) gid $(id -g)."
  echo "On the host run: chown -R 1000:1000 $VAULT_PATH"
fi

# Global OpenCode config: d-brain persona, the vault persona (if any) and the
# workspace path rules last, so they win over paths written for the old layout.
python - "$VAULT_PATH" <<'PY'
import json
import os
import sys

vault = sys.argv[1]
instructions = [
    "/app/deploy/brain-system-opencode.md",
    "/app/deploy/opencode-workspace.md",
]
vault_persona = os.path.join(vault, ".claude", "CLAUDE.md")
if os.path.exists(vault_persona):
    instructions.insert(1, vault_persona)

config_dir = os.path.expanduser("~/.config/opencode")
os.makedirs(config_dir, exist_ok=True)
with open(os.path.join(config_dir, "opencode.json"), "w", encoding="utf-8") as fh:
    json.dump(
        {"$schema": "https://opencode.ai/config.json", "instructions": instructions},
        fh,
        indent=2,
    )
    fh.write("\n")
PY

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

STT_PROVIDER="${STT_PROVIDER:-deepgram}"
missing=""
[ -n "${TELEGRAM_BOT_TOKEN:-}" ] || missing="TELEGRAM_BOT_TOKEN"
case "$STT_PROVIDER" in
  elevenlabs)
    [ -n "${ELEVENLABS_API_KEY:-}" ] || missing="${missing:+$missing, }ELEVENLABS_API_KEY"
    ;;
  deepgram)
    [ -n "${DEEPGRAM_API_KEY:-}" ] || missing="${missing:+$missing, }DEEPGRAM_API_KEY"
    ;;
  *)
    missing="${missing:+$missing, }STT_PROVIDER=$STT_PROVIDER"
    ;;
esac

if [ -n "$missing" ]; then
  echo "agent-second-brain: missing $missing (STT_PROVIDER=$STT_PROVIDER)."
  echo "Fill the missing values in Easypanel > this service > Environment, then restart."
  echo "OpenCode login (once; alternative to OPENCODE_GO_API_KEY):"
  echo "  opencode auth login"
  echo "Container kept alive for configuration."
  exec sleep infinity
fi

exec uv run --no-sync python -m d_brain
