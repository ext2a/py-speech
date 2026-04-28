import asyncio
import logging
from datetime import datetime, timezone

from app.models.schemas import ClientEvent, LiveSummary, TranscriptSegment
from app.services.bus import event_bus
from app.services.diarization import DiarizationService, speaker_for_segment
from app.services.openai_client import SummaryService, TranslationService
from app.services.persistence import repository
from app.services.stt import SpeechToTextService
from app.services.storage import audio_storage

logger = logging.getLogger(__name__)


class CallPipeline:
    def __init__(self, call_sid: str, window_ms: int = 2500) -> None:
        self.call_sid = call_sid
        self.window_ms = window_ms

        self.audio_queue: asyncio.Queue[tuple[int, bytes]] = asyncio.Queue()
        self._closed = asyncio.Event()
        self._finalized = False
        self._task: asyncio.Task | None = None

        self._buffer = bytearray()
        self._buffer_start_ms = 0

        self._live_summary = LiveSummary()
        self._segments_since_summary: list[TranscriptSegment] = []

        self._stt = SpeechToTextService()
        self._diarization = DiarizationService()
        self._translation = TranslationService()
        self._summary = SummaryService()

    def start(self) -> None:
        if self._task and not self._task.done():
            return

        self._task = asyncio.create_task(self._run())

    async def add_audio(self, timestamp_ms: int, pcm16_16khz: bytes) -> None:
        if self._closed.is_set():
            logger.warning("Ignoring audio for closed pipeline call_sid=%s", self.call_sid)
            return

        if not pcm16_16khz:
            return

        audio_storage.append(self.call_sid, pcm16_16khz)
        await self.audio_queue.put((timestamp_ms, pcm16_16khz))

    async def close(self) -> None:
        if self._closed.is_set():
            return

        self._closed.set()
        await self.audio_queue.put((-1, b""))

        if self._task:
            await self._task

    async def _run(self) -> None:
        try:
            while True:
                timestamp_ms, chunk = await self.audio_queue.get()

                try:
                    if timestamp_ms < 0:
                        if self._buffer:
                            await self._process_window(bytes(self._buffer), self._buffer_start_ms)
                            self._buffer.clear()
                        break

                    if timestamp_ms >= 0 and not self._buffer:
                        self._buffer_start_ms = timestamp_ms

                    if chunk:
                        self._buffer.extend(chunk)

                    should_process = len(self._buffer) >= self._bytes_for_window()

                    if should_process:
                        await self._process_window(bytes(self._buffer), self._buffer_start_ms)
                        self._buffer.clear()

                finally:
                    self.audio_queue.task_done()

        except asyncio.CancelledError:
            logger.info("Call pipeline cancelled call_sid=%s", self.call_sid)
            raise

        except Exception:
            logger.exception("Call pipeline failed call_sid=%s", self.call_sid)
            raise

    def _bytes_for_window(self) -> int:
        return int(16000 * 2 * (self.window_ms / 1000))

    async def _process_window(self, pcm: bytes, window_start_ms: int) -> None:
        if not pcm:
            return

        stt_task = asyncio.create_task(self._stt.transcribe(pcm, window_start_ms))
        diarization_task = asyncio.create_task(self._diarization.diarize(pcm, window_start_ms))

        try:
            stt_segments, turns = await asyncio.gather(stt_task, diarization_task)
        except Exception:
            logger.exception("Audio window processing failed call_sid=%s", self.call_sid)
            raise

        if not stt_segments:
            return

        context = repository.get_segments(self.call_sid)

        for stt_segment in stt_segments:
            speaker = speaker_for_segment(stt_segment.start_ms, stt_segment.end_ms, turns)

            english = await self._translation.translate(
                speaker=speaker,
                text=stt_segment.text,
                context=context,
            )

            segment = TranscriptSegment(
                call_sid=self.call_sid,
                speaker=speaker,
                start_ms=stt_segment.start_ms,
                end_ms=stt_segment.end_ms,
                japanese_text=stt_segment.text,
                english_text=english,
                confidence=stt_segment.confidence,
            )

            repository.add_segment(segment)
            context.append(segment)
            self._segments_since_summary.append(segment)

            await event_bus.publish(
                self.call_sid,
                ClientEvent(
                    type="transcript.segment",
                    payload=segment.model_dump(),
                ),
            )

        if self._segments_since_summary and self._should_refresh_summary():
            await self._publish_live_summary()

    async def _publish_live_summary(self) -> None:
        self._live_summary = await self._summary.update_live_summary(
            self._live_summary,
            self._segments_since_summary,
        )

        self._segments_since_summary.clear()

        await event_bus.publish(
            self.call_sid,
            ClientEvent(
                type="summary.live",
                payload=self._live_summary.model_dump(),
            ),
        )

    def _should_refresh_summary(self) -> bool:
        # Production target is 2-3 minutes.
        # This scaffold refreshes every 3 segments so the UI can be tested quickly.
        return len(self._segments_since_summary) >= 3

    async def finalize(self, duration_seconds: int | None = None) -> None:
        if self._finalized:
            return

        self._finalized = True

        await self.close()

        if self._segments_since_summary:
            await self._publish_live_summary()

        audio_uri = audio_storage.upload_raw_audio(self.call_sid)
        if audio_uri:
            logger.info("Uploaded raw audio call_sid=%s uri=%s", self.call_sid, audio_uri)

        segments = repository.get_segments(self.call_sid)

        summary = await self._summary.final_summary(
            call_sid=self.call_sid,
            date=datetime.now(timezone.utc).date().isoformat(),
            duration_seconds=duration_seconds,
            segments=segments,
        )

        repository.save_final_summary(summary)

        await event_bus.publish(
            self.call_sid,
            ClientEvent(
                type="summary.final",
                payload=summary.model_dump(),
            ),
        )


class PipelineRegistry:
    def __init__(self) -> None:
        self._pipelines: dict[str, CallPipeline] = {}

    def get_or_create(self, call_sid: str) -> CallPipeline:
        pipeline = self._pipelines.get(call_sid)

        if pipeline is None:
            pipeline = CallPipeline(call_sid)
            pipeline.start()
            self._pipelines[call_sid] = pipeline

        return pipeline

    async def complete(self, call_sid: str, duration_seconds: int | None = None) -> None:
        pipeline = self._pipelines.pop(call_sid, None)

        if pipeline is None:
            logger.warning("Complete called for unknown call_sid=%s", call_sid)
            return

        try:
            await pipeline.finalize(duration_seconds)
        except Exception:
            logger.exception("Pipeline finalize failed call_sid=%s", call_sid)
            raise


pipeline_registry = PipelineRegistry()
