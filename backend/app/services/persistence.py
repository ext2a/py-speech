from datetime import datetime, timezone

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.core.config import get_settings
from app.models.schemas import FinalSummary, LiveSummary, TranscriptSegment


class Repository:
    def __init__(self) -> None:
        settings = get_settings()
        self.engine: Engine | None = create_engine(settings.database_url) if settings.database_url else None
        self.memory_segments: dict[str, list[TranscriptSegment]] = {}
        self.memory_summaries: dict[str, FinalSummary | LiveSummary] = {}
        self.memory_calls: dict[str, dict] = {}

    def add_segment(self, segment: TranscriptSegment) -> None:
        self.memory_segments.setdefault(segment.call_sid, []).append(segment)

        if not self.engine:
            return

        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    insert into transcript_segments
                    (call_sid, speaker, start_ms, end_ms, japanese_text, english_text, confidence)
                    values (:call_sid, :speaker, :start_ms, :end_ms, :japanese_text, :english_text, :confidence)
                    """
                ),
                segment.model_dump(),
            )

    def get_segments(self, call_sid: str) -> list[TranscriptSegment]:
        if not self.engine:
            return self.memory_segments.get(call_sid, [])

        with self.engine.begin() as conn:
            rows = conn.execute(
                text(
                    """
                    select call_sid, speaker, start_ms, end_ms, japanese_text, english_text, confidence
                    from transcript_segments
                    where call_sid = :call_sid
                    order by start_ms
                    """
                ),
                {"call_sid": call_sid},
            ).mappings()

            return [TranscriptSegment(**row) for row in rows]

    def upsert_call(
        self,
        call_sid: str,
        status: str,
        from_number: str | None = None,
        to_number: str | None = None,
    ) -> None:
        now = datetime.now(timezone.utc)

        self.memory_calls[call_sid] = {
            **self.memory_calls.get(call_sid, {}),
            "call_sid": call_sid,
            "status": status,
            "from_number": from_number or self.memory_calls.get(call_sid, {}).get("from_number"),
            "to_number": to_number or self.memory_calls.get(call_sid, {}).get("to_number"),
            "updated_at": now,
        }

        if not self.engine:
            return

        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    insert into calls (call_sid, status, from_number, to_number, started_at, updated_at)
                    values (:call_sid, :status, :from_number, :to_number, :started_at, :updated_at)
                    on conflict (call_sid) do update set
                      status = excluded.status,
                      from_number = coalesce(excluded.from_number, calls.from_number),
                      to_number = coalesce(excluded.to_number, calls.to_number),
                      updated_at = excluded.updated_at
                    """
                ),
                {
                    "call_sid": call_sid,
                    "status": status,
                    "from_number": from_number,
                    "to_number": to_number,
                    "started_at": now,
                    "updated_at": now,
                },
            )

    def save_final_summary(self, summary: FinalSummary) -> None:
        self.memory_summaries[summary.call_sid] = summary

        if not self.engine:
            return

        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    insert into summaries (call_sid, type, content)
                    values (:call_sid, 'final', cast(:content as jsonb))
                    on conflict (call_sid, type) do update set
                      content = excluded.content,
                      created_at = now()
                    """
                ),
                {
                    "call_sid": summary.call_sid,
                    "content": summary.model_dump_json(),
                },
            )


repository = Repository()