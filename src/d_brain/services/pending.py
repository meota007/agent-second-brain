"""Durable queue for messages that arrive while maintenance holds the session.

The nightly pipeline and the doctor run in the shared brain session; while one
of them is in flight, user text must NOT be injected into that turn. Instead of
telling the user to resend (which would duplicate the daily entry), the text is
persisted in the runtime dir and drained as soon as the session is free — the
file survives bot restarts.
"""

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class PendingQueue:
    """FIFO backed by a JSON file in the runtime dir (atomic writes)."""

    def __init__(self, runtime_dir: Path | str) -> None:
        self.path = Path(runtime_dir) / "pending.json"

    def _read(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except (OSError, json.JSONDecodeError):
            logger.exception("pending queue unreadable — starting empty")
            return []
        return data if isinstance(data, list) else []

    def _write(self, items: list[dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(tmp, self.path)

    def add(self, *, chat_id: int, user_id: int, text: str) -> None:
        items = self._read()
        items.append({"chat_id": chat_id, "user_id": user_id, "text": text})
        self._write(items)

    def peek(self) -> dict[str, Any] | None:
        items = self._read()
        return items[0] if items else None

    def drop_first(self) -> None:
        items = self._read()
        if items:
            self._write(items[1:])

    def __len__(self) -> int:
        return len(self._read())
