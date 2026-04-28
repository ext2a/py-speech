from dataclasses import dataclass
import io
import wave

from openai import AsyncOpenAI

from app.core.config import get_settings


@dataclass
class SttSegment:
    start_ms: int
    end_ms: int
    text: str
    confidence: float | None = None


class SpeechToTextService:
    def __init__(self) -> None:
        self._whisper_model = None
        self._openai_client: AsyncOpenAI | None = None

    async def transcribe(self, pcm16_16khz: bytes, window_start_ms: int) -> list[SttSegment]:
        if not pcm16_16khz:
            return []

        settings = get_settings()

        if settings.stt_provider == "local_whisper":
            return await self._local_whisper(pcm16_16khz, window_start_ms)

        if settings.stt_provider == "openai":
            return await self._openai_transcribe(pcm16_16khz, window_start_ms)

        duration_ms = _pcm_duration_ms(pcm16_16khz)
        return [
            SttSegment(
                start_ms=window_start_ms,
                end_ms=window_start_ms + duration_ms,
                text="こんにちは、ご連絡ありがとうございます",
                confidence=0.9,
            )
        ]

    async def _local_whisper(self, pcm16_16khz: bytes, window_start_ms: int) -> list[SttSegment]:
        try:
            import numpy as np
            import torch
            import whisper
        except ImportError as exc:
            raise RuntimeError(
                "Install openai-whisper, numpy, and torch to use STT_PROVIDER=local_whisper"
            ) from exc

        settings = get_settings()

        if self._whisper_model is None:
            self._whisper_model = whisper.load_model(settings.whisper_model)

        audio = np.frombuffer(pcm16_16khz, dtype=np.int16).astype("float32") / 32768.0
        use_fp16 = torch.cuda.is_available()

        result = self._whisper_model.transcribe(
            audio,
            language="ja",
            fp16=use_fp16,
        )

        segments: list[SttSegment] = []

        for segment in result.get("segments", []):
            text = segment.get("text", "").strip()
            if not text:
                continue

            segments.append(
                SttSegment(
                    start_ms=window_start_ms + int(segment["start"] * 1000),
                    end_ms=window_start_ms + int(segment["end"] * 1000),
                    text=text,
                    confidence=None,
                )
            )

        return segments

    async def _openai_transcribe(self, pcm16_16khz: bytes, window_start_ms: int) -> list[SttSegment]:
        settings = get_settings()

        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required for STT_PROVIDER=openai")

        if self._openai_client is None:
            self._openai_client = AsyncOpenAI(api_key=settings.openai_api_key)

        wav = io.BytesIO()
        with wave.open(wav, "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(16000)
            file.writeframes(pcm16_16khz)

        wav.seek(0)
        wav.name = "audio.wav"

        result = await self._openai_client.audio.transcriptions.create(
            model=settings.openai_transcribe_model,
            file=wav,
            language="ja",
        )

        text = getattr(result, "text", "").strip()
        if not text:
            return []

        duration_ms = _pcm_duration_ms(pcm16_16khz)

        return [
            SttSegment(
                start_ms=window_start_ms,
                end_ms=window_start_ms + duration_ms,
                text=text,
                confidence=None,
            )
        ]


def _pcm_duration_ms(pcm16_16khz: bytes) -> int:
    samples = len(pcm16_16khz) // 2
    return int(samples / 16000 * 1000)