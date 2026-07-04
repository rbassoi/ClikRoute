import asyncio
import json
import logging

import asyncpg
from fastapi import WebSocket

from app.core.config import settings

logger = logging.getLogger(__name__)

NOTIFY_CHANNEL = "call_margin_channel"


def _asyncpg_dsn() -> str:
    # settings.database_url is a SQLAlchemy DSN (postgresql+asyncpg://...);
    # asyncpg.connect() expects a plain postgresql:// DSN.
    return settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, message: dict) -> None:
        payload = json.dumps(message)
        stale: list[WebSocket] = []
        for connection in self._connections:
            try:
                await connection.send_text(payload)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)


manager = ConnectionManager()

_listener_conn: asyncpg.Connection | None = None
_listener_task: asyncio.Task | None = None


def _on_notify(connection, pid, channel, payload) -> None:
    try:
        message = json.loads(payload)
    except (TypeError, ValueError):
        message = {"raw": payload}
    asyncio.create_task(manager.broadcast(message))


async def start_listener() -> None:
    global _listener_conn
    _listener_conn = await asyncpg.connect(_asyncpg_dsn())
    await _listener_conn.add_listener(NOTIFY_CHANNEL, _on_notify)
    logger.info("Listening for Postgres NOTIFY on channel %s", NOTIFY_CHANNEL)


async def stop_listener() -> None:
    global _listener_conn
    if _listener_conn is not None:
        await _listener_conn.remove_listener(NOTIFY_CHANNEL, _on_notify)
        await _listener_conn.close()
        _listener_conn = None
