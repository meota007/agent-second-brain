"""Tests for the durable pending-message queue."""

import asyncio


def test_add_peek_drop_fifo(tmp_path):
    from d_brain.services.pending import PendingQueue

    q = PendingQueue(tmp_path)
    assert len(q) == 0
    assert q.peek() is None

    q.add(chat_id=1, user_id=2, text="primeiro")
    q.add(chat_id=1, user_id=2, text="segundo")

    assert len(q) == 2
    assert q.peek()["text"] == "primeiro"
    q.drop_first()
    assert q.peek()["text"] == "segundo"
    q.drop_first()
    assert len(q) == 0


def test_queue_survives_new_instance(tmp_path):
    """The file (not process memory) is the source of truth — a restart keeps
    the queued message."""
    from d_brain.services.pending import PendingQueue

    PendingQueue(tmp_path).add(chat_id=1, user_id=2, text="durável")
    assert PendingQueue(tmp_path).peek()["text"] == "durável"


def test_corrupt_file_starts_empty(tmp_path):
    from d_brain.services.pending import PendingQueue

    (tmp_path / "pending.json").write_text("not json")
    q = PendingQueue(tmp_path)
    assert len(q) == 0
    q.add(chat_id=1, user_id=1, text="ok")
    assert q.peek()["text"] == "ok"


def test_drain_delivers_once_turn_is_over(tmp_path, monkeypatch):
    from d_brain.bot.handlers import chat
    from d_brain.services.pending import PendingQueue

    class FakeBot:
        def __init__(self):
            self.messages: list[tuple[int, str]] = []

        async def send_message(self, chat_id, text, **kwargs):
            self.messages.append((chat_id, text))

        async def send_chat_action(self, chat_id, action):
            pass

    class Manager:
        def __init__(self):
            self.active = True
            self.sent: list[tuple[int, str]] = []

        def is_turn_active(self) -> bool:
            return self.active

        async def send_message(self, user_id: int, prompt: str) -> str:
            self.sent.append((user_id, prompt))
            return "resposta"

    queue = PendingQueue(tmp_path)
    queue.add(chat_id=10, user_id=1, text="mensagem guardada")
    mgr = Manager()
    monkeypatch.setattr(chat, "_get_manager", lambda: mgr)
    monkeypatch.setattr(chat, "_get_pending", lambda: queue)
    bot = FakeBot()

    async def run():
        task = asyncio.create_task(chat.run_pending_queue(bot, poll_seconds=0.01))
        await asyncio.sleep(0.05)
        assert mgr.sent == []  # turn still active — nothing delivered
        mgr.active = False
        await asyncio.sleep(0.15)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    asyncio.run(run())
    assert mgr.sent == [(1, "mensagem guardada")]
    assert len(queue) == 0
    assert bot.messages and "resposta" in bot.messages[0][1]
