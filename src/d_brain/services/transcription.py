"""Speech-to-text providers: Deepgram and ElevenLabs.

The bot only needs a `transcribe(audio_bytes) -> str` interface; the provider
is selected by STT_PROVIDER so switching vendors does not touch the handlers.
"""

import logging
from typing import Any

import httpx
from deepgram import AsyncDeepgramClient

logger = logging.getLogger(__name__)

ELEVENLABS_STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"


class DeepgramTranscriber:
    """Service for transcribing audio using Deepgram Nova-3."""

    def __init__(self, api_key: str, *, language: str = "pt") -> None:
        self.client = AsyncDeepgramClient(api_key=api_key)
        self.language = language

    async def transcribe(self, audio_bytes: bytes) -> str:
        """Transcribe audio bytes to text.

        Args:
            audio_bytes: Audio file content

        Returns:
            Transcribed text

        Raises:
            Exception: If transcription fails
        """
        logger.info(
            "Starting Deepgram transcription, audio size: %d bytes",
            len(audio_bytes),
        )

        kwargs: dict[str, Any] = {
            "model": "nova-3",
            "punctuate": True,
            "smart_format": True,
        }
        if self.language:
            kwargs["language"] = self.language

        response = await self.client.listen.v1.media.transcribe_file(
            request=audio_bytes,
            **kwargs,
        )

        transcript = (
            response.results.channels[0].alternatives[0].transcript
            if response.results
            and response.results.channels
            and response.results.channels[0].alternatives
            else ""
        )

        logger.info("Deepgram transcription complete: %d chars", len(transcript))
        return transcript


class ElevenLabsTranscriber:
    """Transcribe audio with ElevenLabs Scribe (batch STT API)."""

    def __init__(
        self,
        api_key: str,
        *,
        model: str = "scribe_v3",
        language: str = "pt",
        base_url: str = ELEVENLABS_STT_URL,
        client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.api_key = api_key
        self.model = model
        # ElevenLabs accepts ISO-639-1/3 codes, not locale tags like pt-BR.
        self.language = language.split("-", 1)[0].lower() if language else ""
        self.base_url = base_url
        self._client = client
        self.timeout = timeout

    async def transcribe(self, audio_bytes: bytes) -> str:
        """Transcribe audio bytes to text via POST /v1/speech-to-text."""
        logger.info(
            "Starting ElevenLabs transcription, audio size: %d bytes",
            len(audio_bytes),
        )

        data: dict[str, str] = {"model_id": self.model}
        if self.language:
            data["language_code"] = self.language

        files = {"file": ("audio.ogg", audio_bytes, "audio/ogg")}
        headers = {"xi-api-key": self.api_key}

        if self._client is not None:
            response = await self._client.post(
                self.base_url,
                headers=headers,
                data=data,
                files=files,
                timeout=self.timeout,
            )
        else:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.base_url,
                    headers=headers,
                    data=data,
                    files=files,
                )

        if response.status_code >= 400:
            detail = " ".join((response.text or "").split())[:300]
            raise RuntimeError(
                f"ElevenLabs transcription failed ({response.status_code}): {detail}"
            )

        payload = response.json()
        transcript = (payload.get("text") or "").strip()
        logger.info("ElevenLabs transcription complete: %d chars", len(transcript))
        return transcript


def create_transcriber(settings: Any) -> DeepgramTranscriber | ElevenLabsTranscriber:
    """Build the transcriber selected by STT_PROVIDER (default: deepgram)."""
    provider = (
        getattr(settings, "stt_provider", "deepgram") or "deepgram"
    ).strip().lower()
    language = getattr(settings, "stt_language", "pt") or ""

    if provider == "elevenlabs":
        api_key = getattr(settings, "elevenlabs_api_key", "") or ""
        if not api_key:
            raise RuntimeError(
                "ELEVENLABS_API_KEY is not set (STT_PROVIDER=elevenlabs)"
            )
        return ElevenLabsTranscriber(
            api_key,
            model=getattr(settings, "elevenlabs_stt_model", "scribe_v3")
            or "scribe_v3",
            language=language,
        )

    if provider == "deepgram":
        api_key = getattr(settings, "deepgram_api_key", "") or ""
        if not api_key:
            raise RuntimeError("DEEPGRAM_API_KEY is not set (STT_PROVIDER=deepgram)")
        return DeepgramTranscriber(api_key, language=language)

    raise RuntimeError(
        f"unknown STT_PROVIDER={provider!r} (expected 'deepgram' or 'elevenlabs')"
    )
