import io
import json
from html import escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

from app.models.schemas import FinalSummary, TranscriptSegment


FONT_NAME = "HeiseiKakuGo-W5"


def register_pdf_font() -> str:
    if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(UnicodeCIDFont(FONT_NAME))
    return FONT_NAME


def export_json(segments: list[TranscriptSegment], summary: FinalSummary | None) -> bytes:
    return json.dumps(
        {
            "transcript": [segment.model_dump() for segment in segments],
            "summary": summary.model_dump() if summary else None,
        },
        ensure_ascii=False,
        indent=2,
        default=str,
    ).encode("utf-8")


def export_pdf(segments: list[TranscriptSegment], summary: FinalSummary | None) -> bytes:
    buffer = io.BytesIO()
    font_name = register_pdf_font()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=50,
        rightMargin=50,
        topMargin=50,
        bottomMargin=50,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom",
        parent=styles["Title"],
        fontName=font_name,
        fontSize=14,
        leading=18,
    )
    heading_style = ParagraphStyle(
        "HeadingCustom",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=11,
        leading=14,
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyCustom",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=9,
        leading=12,
    )

    story = []

    story.append(Paragraph("Call Transcript and Summary", title_style))
    story.append(Spacer(1, 12))

    if summary:
        story.append(Paragraph(f"Call SID: {escape(summary.call_sid)}", body_style))
        story.append(Spacer(1, 8))

        story.append(Paragraph("Action Items", heading_style))
        if summary.action_items:
            for item in summary.action_items:
                story.append(Paragraph(f"- {escape(item)}", body_style))
        else:
            story.append(Paragraph("- None", body_style))

        story.append(Paragraph("Decisions Made", heading_style))
        if summary.decisions:
            for decision in summary.decisions:
                story.append(Paragraph(f"- {escape(decision)}", body_style))
        else:
            story.append(Paragraph("- None", body_style))

    story.append(Spacer(1, 12))
    story.append(Paragraph("Transcript", heading_style))

    for segment in segments:
        start_seconds = segment.start_ms // 1000
        line = (
            f"{escape(segment.speaker)} [{start_seconds}s]<br/>"
            f"JP: {escape(segment.japanese_text)}<br/>"
            f"EN: {escape(segment.english_text)}"
        )
        story.append(Paragraph(line, body_style))
        story.append(Spacer(1, 6))

    doc.build(story)
    return buffer.getvalue()
