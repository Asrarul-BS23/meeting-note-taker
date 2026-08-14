from __future__ import annotations

import json
import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = {}

    async def connect(self, instance_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(instance_id, set()).add(websocket)
        logger.info("WS connected: instance=%d total=%d", instance_id, self.count(instance_id))

    def disconnect(self, instance_id: int, websocket: WebSocket) -> None:
        if instance_id in self._connections:
            self._connections[instance_id].discard(websocket)
        logger.info("WS disconnected: instance=%d total=%d", instance_id, self.count(instance_id))

    async def broadcast(self, instance_id: int, message: dict) -> None:
        connections = self._connections.get(instance_id, set())
        if not connections:
            return
        payload = json.dumps(message)
        dead: set[WebSocket] = set()
        for ws in connections:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)
        for ws in dead:
            connections.discard(ws)

    def count(self, instance_id: int) -> int:
        return len(self._connections.get(instance_id, set()))


ws_manager = WebSocketManager()
