from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class CallStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"


class TranscriptSegment(BaseModel):
    call_sid: str
    speaker: str
    start_ms: int
    end_ms: int
    japanese_text: str
    english_text: str
    confidence: float | None = None


class LiveSummary(BaseModel):
    action_items: list[str] = Field(default_factory=list)
    decisions: list[str] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class FinalSummary(BaseModel):
    call_sid: str
    date: str
    duration_seconds: int | None = None
    speakers: list[str] = Field(default_factory=lambda: ["Speaker 1", "Speaker 2"])
    action_items: list[str] = Field(default_factory=list)
    decisions: list[str] = Field(default_factory=list)


class ClientEvent(BaseModel):
    type: str
    payload: dict
