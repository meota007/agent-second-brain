"""Pure parsing helpers for `opencode run --format json` output.

Split out from opencode_session.py so the fragile event interpretation can be
unit-tested without subprocesses or POSIX-only modules (mirrors the
tmux_parse / claude_session split).
"""

import json
import re
from collections.abc import Iterator

# A run is one JSON object per line; anything else (banners, warnings) is
# ignored. We never trust a single shape: text parts are grouped by the
# assistant message they belong to and the LAST message carrying text wins,
# because earlier text belongs to intermediate tool-calling steps.
_MARKER_RE = re.compile(
    r"^[ \t]*<<<[RE]:[A-Za-z0-9_-]+>>>[ \t]*\r?\n?", re.MULTILINE
)

_LOGGED_OUT = (
    "unauthorized",
    "not logged in",
    "no credentials",
    "missing_authorization",
    "invalid api key",
    "401",
    "opencode auth login",
)
_RATE_LIMITED = (
    "rate limit",
    "rate_limited",
    "429",
    "quota exceeded",
    "insufficient balance",
    "insufficient credits",
    "out of credits",
)


def strip_markers(text: str) -> str:
    """Remove d-brain reply markers if a model emits them anyway."""
    return _MARKER_RE.sub("", text).strip()


def iter_events(stdout: str) -> Iterator[dict]:
    for line in stdout.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            yield event


def extract_reply(stdout: str) -> tuple[str, str | None]:
    """Return (final_reply_text, session_id) from `opencode run --format json`.

    Text is grouped per assistant message. The last group is the final answer;
    text from tool-calling steps is deliberately dropped.
    """
    session_id: str | None = None
    by_message: dict[str, list[str]] = {}
    order: list[str] = []

    for event in iter_events(stdout):
        sid = event.get("sessionID")
        if isinstance(sid, str) and sid:
            session_id = sid
        if event.get("type") != "text":
            continue
        part = event.get("part")
        if not isinstance(part, dict) or part.get("type") != "text":
            continue
        text = part.get("text")
        if not isinstance(text, str) or not text:
            continue
        message_id = part.get("messageID") or event.get("messageID") or ""
        if not isinstance(message_id, str):
            message_id = str(message_id)
        if message_id not in by_message:
            by_message[message_id] = []
            order.append(message_id)
        by_message[message_id].append(text)

    if not order:
        return "", session_id
    return strip_markers("\n".join(by_message[order[-1]])), session_id


def classify_failure(stderr: str, stdout: str) -> tuple[str, str]:
    """Map a failed run to (AskResult status, short detail).

    Only precise needles are used: the CLI prints routine progress on stderr,
    so a bare "auth" or "limit" would misclassify healthy runs.
    """
    blob = f"{stderr}\n{stdout}".lower()
    if any(needle in blob for needle in _LOGGED_OUT):
        return "logged_out", _tail(blob)
    if any(needle in blob for needle in _RATE_LIMITED):
        return "rate_limited", _tail(blob)
    return "error", _tail(blob)


def _tail(blob: str, limit: int = 500) -> str:
    text = " ".join(blob.split())
    return text[-limit:]
