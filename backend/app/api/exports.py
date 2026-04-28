from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.services.export import export_json, export_pdf
from app.services.persistence import repository

router = APIRouter(prefix="/api/calls", tags=["exports"])


@router.get("/{call_sid}/export.{format}")
async def export_call(call_sid: str, format: str) -> Response:
    segments = repository.get_segments(call_sid)
    summary = repository.memory_summaries.get(call_sid)
    if format == "json":
        return Response(
            export_json(segments, summary),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{call_sid}.json"'},
        )
    if format == "pdf":
        return Response(
            export_pdf(segments, summary),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{call_sid}.pdf"'},
        )
    raise HTTPException(status_code=404, detail="Unsupported export format")
