from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.state import ApplicationState
from .services.storage import StorageService
from .services.event_service import EventService
from .services.data_manager import DataManager
from .simulation.source import CsiSimulatorSource
from .sources.hms_serial_source import HmsSerialSource
from .sources.hms_replay_source import HmsReplaySource
from .api import api_router, ws_router
from .api.websocket import manager as ws_manager


def _build_initial_source():
    mode = settings.DEFAULT_DATA_SOURCE
    if mode == "hardware":
        return HmsSerialSource(
            port=settings.SERIAL_PORT,
            baudrate=settings.SERIAL_BAUDRATE,
            timeout=settings.SERIAL_TIMEOUT,
        )
    if mode == "replay" and settings.REPLAY_FILE:
        try:
            return HmsReplaySource(
                file_path=settings.REPLAY_FILE,
                speed=settings.REPLAY_SPEED,
            )
        except Exception:
            pass
    return CsiSimulatorSource()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize services
    app_state = ApplicationState()
    storage = StorageService(settings.DATABASE_PATH)
    event_service = EventService(storage)
    initial_source = _build_initial_source()
    data_manager = DataManager(
        app_state=app_state,
        storage=storage,
        event_service=event_service,
        source=initial_source,
    )

    # Attach to app state for dependency injection
    app.state.app_state = app_state
    app.state.storage = storage
    app.state.event_service = event_service
    app.state.data_manager = data_manager

    # Wire event listener to WebSocket broadcast
    def on_event_listener(event_record):
        import asyncio
        async def _send():
            await ws_manager.broadcast_json({
                "type": "event",
                "timestamp": event_record.timestamp,
                "data": event_record.model_dump()
            })
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(_send())
        except RuntimeError:
            pass

    event_service.add_listener(on_event_listener)

    # Wire DataManager live update to WebSocket broadcast
    async def on_broadcast(msg_type: str, data: dict):
        await ws_manager.broadcast_json({
            "type": msg_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        })

    data_manager.set_broadcast_callback(on_broadcast)

    # Automatically start data manager with configured source
    await data_manager.start()

    yield

    # Shutdown: Safely stop data acquisition
    await data_manager.stop()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="WaveGuard CSI & ESP32-S3 HMS privacy-preserving motion and presence sensing backend.",
        lifespan=lifespan
    )

    # CORS configuration for React frontend development
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include REST routers and WebSocket endpoint
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ws_router)

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "name": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "status": "online",
            "docs_url": "/docs",
            "api_prefix": settings.API_V1_PREFIX,
            "websocket_url": "/ws/live"
        }

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
