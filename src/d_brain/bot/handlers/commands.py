"""Command handlers for /start, /help, /status, /new, /compact."""

from datetime import date

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from d_brain.bot.keyboards import get_main_keyboard
from d_brain.config import get_settings
from d_brain.services.chat_session import ChatSessionManager
from d_brain.services.session import SessionStore
from d_brain.services.storage import VaultStorage

router = Router(name="commands")


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    """Handle /start command."""
    await message.answer(
        "<b>d-brain</b> — assistente pessoal\n\n"
        "Só me escrever — eu respondo.\n"
        "Áudio, texto, foto, encaminhados — aceito tudo.\n\n"
        "<b>Comandos:</b>\n"
        "/new — novo chat\n"
        "/compact — compactar o contexto\n"
        "/status — status do dia\n"
        "/process — processar as notas\n"
        "/help — ajuda",
        reply_markup=get_main_keyboard(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Handle /help command."""
    await message.answer(
        "<b>d-brain — assistente pessoal</b>\n\n"
        "Mande o que quiser — o agente processa e responde.\n\n"
        "🎤 Áudio — transcrevo e processo\n"
        "💬 Texto — processo como está\n\n"
        "<b>Comandos:</b>\n"
        "/new — novo chat (zera a sessão)\n"
        "/compact — compactar o contexto da sessão\n"
        "/status — status de hoje\n"
        "/process — processar as notas do dia"
    )


@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    """Handle /status command."""
    user_id = message.from_user.id if message.from_user else 0
    settings = get_settings()
    storage = VaultStorage(settings.vault_path)

    # Log command
    session = SessionStore(settings.vault_path)
    session.append(user_id, "command", cmd="/status")

    today = date.today()
    content = storage.read_daily(today)

    if not content:
        await message.answer(f"📅 <b>{today}</b>\n\nNenhuma nota ainda.")
        return

    lines = content.strip().split("\n")
    entries = [line for line in lines if line.startswith("## ")]

    voice_count = sum(1 for e in entries if "[voice]" in e)
    text_count = sum(1 for e in entries if "[text]" in e)
    photo_count = sum(1 for e in entries if "[photo]" in e)
    forward_count = sum(1 for e in entries if "[forward]" in e)

    total = len(entries)

    # Get weekly stats from session
    week_stats = ""
    stats = session.get_stats(user_id, days=7)
    if stats:
        week_stats = "\n\n<b>Nos últimos 7 dias:</b>"
        for entry_type, count in sorted(stats.items()):
            week_stats += f"\n• {entry_type}: {count}"

    await message.answer(
        f"📅 <b>{today}</b>\n\n"
        f"Total de notas: <b>{total}</b>\n"
        f"- 🎤 Áudios: {voice_count}\n"
        f"- 💬 Textos: {text_count}\n"
        f"- 📷 Fotos: {photo_count}\n"
        f"- ↩️ Encaminhados: {forward_count}"
        f"{week_stats}"
    )


@router.message(Command("new"))
async def cmd_new(message: Message) -> None:
    """Start fresh Claude session."""
    if not message.from_user:
        return

    settings = get_settings()
    manager = ChatSessionManager(settings.vault_path)
    manager.reset(message.from_user.id)

    await message.answer("Nova sessão. Contexto limpo.")


@router.message(Command("compact"))
async def cmd_compact(message: Message) -> None:
    """Compact current session context."""
    if not message.from_user:
        return

    settings = get_settings()
    manager = ChatSessionManager(settings.vault_path)

    await message.chat.do(action="typing")
    summary = await manager.compact(message.from_user.id)

    if summary and len(summary) > 500:
        summary_text = summary[:500] + "..."
    else:
        summary_text = summary or "Sem resumo."

    await message.answer(f"Contexto compactado.\n\n<i>{summary_text}</i>")
