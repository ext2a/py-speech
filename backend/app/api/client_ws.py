from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.bus import event_bus

router = APIRouter(prefix="/ws", tags=["client-websocket"])


@router.websocket("/calls/{call_sid}")
async def call_events(websocket: WebSocket, call_sid: str) -> None:
    await websocket.accept()
    queue = await event_bus.subscribe(call_sid)
    try:
        while True:
            event = await queue.get()
            await websocket.send_json(event.model_dump(mode="json"))
    except WebSocketDisconnect:
        event_bus.unsubscribe(call_sid, queue)
