"""Tests for speech-to-text provider selection and ElevenLabs parsing."""

import httpx
import pytest

from d_brain.config import Settings
from d_brain.services.transcription import (
    DeepgramTranscriber,
    ElevenLabsTranscriber,
    create_transcriber,
)


def _settings(**over):
    base = dict(telegram_bot_token="t", deepgram_api_key="d", _env_file=None)
    base.update(over)
    return Settings(**base)


@pytest.mark.asyncio
async def test_elevenlabs_transcribe_posts_multipart_and_returns_text():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["key"] = request.headers.get("xi-api-key")
        seen["body"] = request.read()
        return httpx.Response(
            200, json={"text": "  olá mundo  ", "language_code": "pt"}
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        transcriber = ElevenLabsTranscriber(
            "el-key", model="scribe_v3", language="pt-BR", client=client
        )
        assert await transcriber.transcribe(b"OggS") == "olá mundo"

    assert seen["url"] == "https://api.elevenlabs.io/v1/speech-to-text"
    assert seen["key"] == "el-key"
    body = seen["body"]
    assert isinstance(body, bytes)
    assert b'name="model_id"' in body
    assert b"scribe_v3" in body
    assert b'name="language_code"' in body
    assert b'name="file"' in body


@pytest.mark.asyncio
async def test_elevenlabs_error_is_raised_without_leaking_key():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["xi-api-key"] == "secret-key"
        return httpx.Response(401, json={"detail": "invalid key"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        transcriber = ElevenLabsTranscriber("secret-key", client=client)
        with pytest.raises(RuntimeError, match="ElevenLabs transcription failed") as exc:
            await transcriber.transcribe(b"OggS")
    assert "secret-key" not in str(exc.value)


def test_factory_selects_elevenlabs():
    settings = _settings(stt_provider="elevenlabs", elevenlabs_api_key="el-key")
    assert isinstance(create_transcriber(settings), ElevenLabsTranscriber)


def test_factory_selects_deepgram_by_default():
    settings = _settings()
    assert isinstance(create_transcriber(settings), DeepgramTranscriber)


def test_factory_requires_selected_provider_key():
    settings = _settings(stt_provider="elevenlabs", elevenlabs_api_key="")
    with pytest.raises(RuntimeError, match="ELEVENLABS_API_KEY"):
        create_transcriber(settings)


def test_factory_rejects_unknown_provider():
    settings = _settings(stt_provider="whisper")
    with pytest.raises(RuntimeError, match="unknown STT_PROVIDER"):
        create_transcriber(settings)
