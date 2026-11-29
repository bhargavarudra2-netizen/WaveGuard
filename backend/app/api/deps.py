from fastapi import Request
from ..core.state import ApplicationState
from ..services.data_manager import DataManager
from ..services.storage import StorageService
from ..services.event_service import EventService


def get_app_state(request: Request) -> ApplicationState:
    return request.app.state.app_state


def get_data_manager(request: Request) -> DataManager:
    return request.app.state.data_manager


def get_storage(request: Request) -> StorageService:
    return request.app.state.storage


def get_event_service(request: Request) -> EventService:
    return request.app.state.event_service
