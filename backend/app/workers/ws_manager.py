from collections import defaultdict
from typing import Any, Dict, Set
from fastapi import WebSocket


class ExperimentWebSocketManager:
    """Tracks live WebSocket subscribers per experiment_id."""

    def __init__(self) -> None:
        self._connections: Dict[str, Set[WebSocket]] = defaultdict(set)

    async def connect(self, experiment_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[experiment_id].add(websocket)

    def disconnect(self, experiment_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(experiment_id)
        if conns and websocket in conns:
            conns.remove(websocket)

    async def broadcast(self, experiment_id: str, payload: Dict[str, Any]) -> None:
        conns = list(self._connections.get(experiment_id, set()))
        for ws in conns:
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(experiment_id, ws)


ws_manager = ExperimentWebSocketManager()
