import base64
import json

from fastapi import APIRouter, Form, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from twilio.twiml.voice_response import Connect, Stream, VoiceResponse

from app.core.config import get_settings
from app.models.schemas import CallStatus
from app.services.audio import mulaw_8khz_to_pcm16_16khz
from app.services.persistence import repository
from app.workers.call_pipeline import pipeline_registry

router = APIRouter(prefix="/api/twilio", tags=["twilio"])


@router.post("/voice")
async def voice_webhook(CallSid: str = Form(...), From: str | None = Form(None), To: str | None = Form(None)) -> Response:
    settings = get_settings()
    repository.upsert_call(CallSid, CallStatus.ACTIVE, From, To)
    response = VoiceResponse()
    connect = Connect()
    connect.append(Stream(url=f"{settings.public_ws_base_url}/api/twilio/media/{CallSid}"))
    response.append(connect)
    return Response(str(response), media_type="application/xml")


@router.post("/status")
async def call_status(
    CallSid: str = Form(...),
    CallStatus: str = Form(...),
    CallDuration: int | None = Form(None),
) -> dict[str, str]:
    repository.upsert_call(CallSid, CallStatus)
    if CallStatus == "completed":
        await pipeline_registry.complete(CallSid, CallDuration)
    return {"status": "ok"}


@router.websocket("/media/{call_sid}")
async def media_stream(websocket: WebSocket, call_sid: str) -> None:
    await websocket.accept()
    pipeline = pipeline_registry.get_or_create(call_sid)
    try:
        while True:
            message = await websocket.receive_text()
            event = json.loads(message)
            if event.get("event") == "media":
                media = event["media"]
                timestamp_ms = int(media.get("timestamp", 0))
                mulaw = base64.b64decode(media["payload"])
                pcm = mulaw_8khz_to_pcm16_16khz(mulaw)
                await pipeline.add_audio(timestamp_ms, pcm)
            elif event.get("event") == "stop":
                await pipeline_registry.complete(call_sid)
                break
    except WebSocketDisconnect:
        await pipeline_registry.complete(call_sid)
