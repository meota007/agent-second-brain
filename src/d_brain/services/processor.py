"""Claude processing service.

Migrated from spawning `claude --print -p` per call to driving a shared
persistent interactive ClaudeSession (tmux). This keeps usage on the
subscription after the 2026-06-15 Agent SDK billing change. The public
methods and their {report|error} return shape are unchanged so the bot
handlers don't need to change.
"""

import logging
from datetime import date
from pathlib import Path
from typing import Any

from d_brain.services.claude_session import DEFAULT_TIMEOUT, AskResult

logger = logging.getLogger(__name__)

# User-facing messages for non-ok session outcomes (Telegram HTML).
_STATUS_MESSAGES = {
    "rate_limited": "⏳ <b>Limite da assinatura atingido.</b> Volto quando renovar.",
    "logged_out": (
        "🔑 <b>A sessão precisa entrar de novo.</b> Admin: <code>dbrain login</code>."
    ),
    "timeout": "⌛ <b>Tempo de resposta esgotado.</b> Tente de novo.",
    "error": "❌ <b>Erro na sessão.</b> Tente mais tarde.",
}


class ClaudeProcessor:
    """Builds prompts and runs them through the shared brain session."""

    def __init__(
        self,
        vault_path: Path,
        session: Any | None = None,
    ) -> None:
        self.vault_path = Path(vault_path)
        self.session = session

    # ── result mapping ───────────────────────────────────────────────

    def _to_report(self, res: AskResult) -> dict[str, Any]:
        if res.ok:
            return {"report": res.reply or "", "processed_entries": 1}
        logger.error("session returned %s: %s", res.status, res.detail)
        return {
            "error": _STATUS_MESSAGES.get(res.status, res.detail or "session error"),
            "processed_entries": 0,
        }

    def _ask(self, prompt: str, *, wrap: bool = True) -> dict[str, Any]:
        if self.session is None:
            return {"error": "session not configured", "processed_entries": 0}
        # maint- tag: chat steering must never inject user text into a
        # pipeline turn (see ClaudeSession.is_steerable_turn).
        return self._to_report(
            self.session.ask(
                prompt, timeout=DEFAULT_TIMEOUT, wrap=wrap,
                request_id="maint-process",
            )
        )

    # ── content helpers (unchanged) ──────────────────────────────────

    def _load_skill_content(self) -> str:
        skill_path = self.vault_path / ".claude/skills/dbrain-processor/SKILL.md"
        return skill_path.read_text() if skill_path.exists() else ""

    # ── public operations ────────────────────────────────────────────

    def process_daily(self, day: date | None = None) -> dict[str, Any]:
        if day is None:
            day = date.today()
        daily_file = self.vault_path / "daily" / f"{day.isoformat()}.md"
        if not daily_file.exists():
            logger.warning("No daily file for %s", day)
            return {"error": f"No daily file for {day}", "processed_entries": 0}

        skill_content = self._load_skill_content()
        prompt = f"""Hoje é {day}. Faça o processamento diário.

=== SKILL INSTRUCTIONS ===
{skill_content}
=== END SKILL ===

NÚCLEO DO PROCESSAMENTO:
1. Crie cards a partir das notas do dia usando o template autograph
   (.claude/skills/autograph/ — type, description-snippet, tags, status)
2. Ligue os cards com wiki-links aos hubs e vizinhos
3. Gere o resumo do dia → atualize MEMORY.md / handoff.md pelas regras da skill

CRITICAL OUTPUT FORMAT:
- Return ONLY raw HTML for Telegram (parse_mode=HTML)
- NO markdown: no **, no ## , no ```, no tables
- Start directly with 📊 <b>Processamento de {day}</b>
- Allowed tags: <b>, <i>, <code>, <s>, <u>
- If entries already processed, return status report in same HTML format"""
        return self._ask(prompt, wrap=True)
