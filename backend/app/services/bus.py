import asyncio
from collections import defaultdict

from app.models.schemas import ClientEvent


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[ClientEvent]]] = defaultdict(set)

    async def subscribe(self, call_sid: str) -> asyncio.Queue[ClientEvent]:
        queue: asyncio.Queue[ClientEvent] = asyncio.Queue(maxsize=200)
        self._subscribers[call_sid].add(queue)
        return queue

    def unsubscribe(self, call_sid: str, queue: asyncio.Queue[ClientEvent]) -> None:
        subs = self._subscribers.get(call_sid)
        if not subs:
            return
        subs.discard(queue)
        if not subs:
            self._subscribers.pop(call_sid, None)

    async def publish(self, call_sid: str, event: ClientEvent) -> None:
        stale: list[asyncio.Queue[ClientEvent]] = []
        for queue in self._subscribers[call_sid]:
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                stale.append(queue)
        for queue in stale:
            self.unsubscribe(call_sid, queue)


event_bus = EventBus()
