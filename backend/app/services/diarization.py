from dataclasses import dataclass

from app.core.config import get_settings


@dataclass
class DiarizedTurn:
    speaker: str
    start_ms: int
    end_ms: int


class DiarizationService:
    async def diarize(self, pcm16_16khz: bytes, window_start_ms: int) -> list[DiarizedTurn]:
        settings = get_settings()
        if settings.diarization_provider == "pyannote":
            return await self._pyannote(pcm16_16khz, window_start_ms)
        speaker = "Speaker 1" if (window_start_ms // 2500) % 2 == 0 else "Speaker 2"
        return [DiarizedTurn(speaker, window_start_ms, window_start_ms + 2500)]

    async def _pyannote(self, pcm16_16khz: bytes, window_start_ms: int) -> list[DiarizedTurn]:
        try:
            import numpy as np
            import torch
            from pyannote.audio import Pipeline
        except ImportError as exc:
            raise RuntimeError("Install pyannote.audio to use DIARIZATION_PROVIDER=pyannote") from exc

        settings = get_settings()
        if not settings.pyannote_auth_token:
            raise RuntimeError("PYANNOTE_AUTH_TOKEN is required for pyannote diarization")

        pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=settings.pyannote_auth_token)
        waveform = np.frombuffer(pcm16_16khz, dtype=np.int16).astype("float32") / 32768.0
        diarization = pipeline({"waveform": torch.from_numpy(waveform.reshape(1, -1)), "sample_rate": 16000})
        turns: list[DiarizedTurn] = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            turns.append(
                DiarizedTurn(
                    speaker=speaker,
                    start_ms=window_start_ms + int(turn.start * 1000),
                    end_ms=window_start_ms + int(turn.end * 1000),
                )
            )
        return turns


def speaker_for_segment(start_ms: int, end_ms: int, turns: list[DiarizedTurn]) -> str:
    best_speaker = "Speaker 1"
    best_overlap = -1
    for turn in turns:
        overlap = min(end_ms, turn.end_ms) - max(start_ms, turn.start_ms)
        if overlap > best_overlap:
            best_overlap = overlap
            best_speaker = turn.speaker
    return best_speaker
