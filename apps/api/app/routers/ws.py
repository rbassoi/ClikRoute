from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.events import manager
from app.core.security import decode_ws_token

router = APIRouter(tags=["realtime"])


@router.websocket("/ws/margin-updates")
async def margin_updates(websocket: WebSocket, token: str = Query(...)):
    try:
        decode_ws_token(token)
    except Exception:
        await websocket.close(code=4401)
        return

    await manager.connect(websocket)
    try:
        while True:
            # Mantemos a conexao viva; o servidor so envia (broadcast via NOTIFY),
            # nao esperamos mensagens do cliente alem de pings/keepalive.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
