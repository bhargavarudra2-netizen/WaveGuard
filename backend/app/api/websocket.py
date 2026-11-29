import json
from datetime import datetime
from typing import Set, Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["WebSocket"])


class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)

    async def broadcast_json(self, data: Dict[str, Any]):
        message = json.dumps(data)
        to_remove = set()
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                to_remove.add(connection)

        for conn in to_remove:
            self.active_connections.discard(conn)


manager = ConnectionManager()


@router.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket):
    """
    Live stream WebSocket endpoint for dashboard clients.
    Broadcasts real-time detection states, signal telemetry, and event alerts.
    """
    await manager.connect(websocket)

    # Send initial snapshot upon connection
    app_state = websocket.app.state.app_state
    try:
        initial_payload = {
            "type": "initial_state",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "system": app_state.get_system_status().model_dump(),
                "detection": app_state.current_detection.model_dump(),
                "signal": app_state.latest_signal.model_dump()
            }
        }
        await websocket.send_text(json.dumps(initial_payload))

        while True:
            # Keep connection open; receive client pings/messages if any
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({
                    "type": "pong",
                    "timestamp": datetime.now().isoformat(),
                    "data": {}
                }))
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
