from fastapi import APIRouter
from .routes_system import router as system_router
from .routes_detection import router as detection_router
from .routes_signal import router as signal_router
from .routes_events import router as events_router
from .routes_model import router as model_router
from .routes_device import router as device_router
from .websocket import router as ws_router

api_router = APIRouter()
api_router.include_router(system_router)
api_router.include_router(detection_router)
api_router.include_router(signal_router)
api_router.include_router(events_router)
api_router.include_router(model_router)
api_router.include_router(device_router)

__all__ = ["api_router", "ws_router"]
