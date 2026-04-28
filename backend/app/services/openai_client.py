import json
import logging

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.models.schemas import FinalSummary, LiveSummary, TranscriptSegment

logger = logging.getLogger(__name__)


TRANSLATION_SYSTEM = (
    "You are a professional Japanese-to-English interpreter. "
    "Translate accurately and concisely in a formal business tone. "
    "Preserve speaker names, numbers, dates, and company names if mentioned. "
    "Output only the English translation, nothing else."
)


class TranslationService:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.translation_model
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    async def translate(self, speaker: str, text: str, context: list[TranscriptSegment]) -> str:
        text = text.strip()

        if not text:
            return ""

        if not self.client:
            return f"[mock translation] {text}"

        previous = "\n".join(
            f"{item.speaker}: JA={item.japanese_text} EN={item.english_text}"
            for item in context[-5:]
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": TRANSLATION_SYSTEM},
                    {
                        "role": "user",
                        "content": (
                            f"Context:\n{previous or 'No previous context.'}\n\n"
                            f"Translate this:\n{speaker}: {text}"
                        ),
                    },
                ],
                temperature=0.1,
            )

            content = response.choices[0].message.content
            return content.strip() if content else ""

        except Exception:
            logger.exception("Translation failed for speaker=%s", speaker)
            return "[translation unavailable]"


class SummaryService:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.summary_model
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    async def update_live_summary(
        self,
        current: LiveSummary,
        new_segments: list[TranscriptSegment],
    ) -> LiveSummary:
        if not new_segments:
            return current

        if not self.client:
            for segment in new_segments:
                if "送" in segment.japanese_text or "send" in segment.english_text.lower():
                    item = f"{segment.speaker} follow-up mentioned: {segment.english_text}"
                    if item not in current.action_items:
                        current.action_items.append(item)
            return current

        transcript = "\n".join(
            f"{segment.speaker}: {segment.english_text}"
            for segment in new_segments
            if segment.english_text
        )

        if not transcript:
            return current

        prompt = (
            "Update the existing running call summary using only the new transcript segment. "
            "Return valid JSON with keys action_items and decisions. "
            "Preserve existing valid items. Do not invent facts.\n\n"
            f"Existing action items: {json.dumps(current.action_items, ensure_ascii=False)}\n"
            f"Existing decisions: {json.dumps(current.decisions, ensure_ascii=False)}\n"
            f"New transcript:\n{transcript}"
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You update business call summaries. Output valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
            )

            content = response.choices[0].message.content or "{}"
            data = json.loads(content)

            return LiveSummary(
                action_items=_dedupe(data.get("action_items", [])),
                decisions=_dedupe(data.get("decisions", [])),
            )

        except Exception:
            logger.exception("Live summary update failed")
            return current

    async def final_summary(
        self,
        call_sid: str,
        date: str,
        duration_seconds: int | None,
        segments: list[TranscriptSegment],
    ) -> FinalSummary:
        if not segments:
            return FinalSummary(
                call_sid=call_sid,
                date=date,
                duration_seconds=duration_seconds,
                action_items=[],
                decisions=[],
            )

        if not self.client:
            return FinalSummary(
                call_sid=call_sid,
                date=date,
                duration_seconds=duration_seconds,
                action_items=["No action items detected in mock mode."],
                decisions=["No decisions detected in mock mode."],
            )

        transcript = "\n".join(
            f"{segment.speaker} [{segment.start_ms // 1000}s]: {segment.english_text}"
            for segment in segments
            if segment.english_text
        )

        # Crude safety guard. Replace later with chunked summarization.
        transcript = transcript[-30000:]

        prompt = (
            "Read the following call transcript between Speaker 1 and Speaker 2. "
            "Extract only action items and decisions. "
            "Output valid JSON with keys action_items and decisions. "
            "Each action item must include responsible person, action, and deadline if mentioned. "
            "Do not invent missing deadlines.\n\n"
            f"Call date: {date}\n"
            f"Duration seconds: {duration_seconds}\n"
            f"Transcript:\n{transcript}"
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert meeting summarizer. Output valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
            )

            content = response.choices[0].message.content or "{}"
            data = json.loads(content)

            return FinalSummary(
                call_sid=call_sid,
                date=date,
                duration_seconds=duration_seconds,
                action_items=_dedupe(data.get("action_items", [])),
                decisions=_dedupe(data.get("decisions", [])),
            )

        except Exception:
            logger.exception("Final summary failed for call_sid=%s", call_sid)
            return FinalSummary(
                call_sid=call_sid,
                date=date,
                duration_seconds=duration_seconds,
                action_items=[],
                decisions=[],
            )


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    result = []

    for item in items:
        if not isinstance(item, str):
            continue

        clean = item.strip()
        if not clean or clean in seen:
            continue

        seen.add(clean)
        result.append(clean)

    return result