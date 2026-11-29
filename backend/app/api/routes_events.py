from fastapi import APIRouter, Depends, Query
from .deps import get_storage
from ..services.storage import StorageService
from ..models.schemas import EventsResponse

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("", response_model=EventsResponse)
async def get_recent_events(
    limit: int = Query(50, ge=1, le=200, description="Max events to return"),
    storage: StorageService = Depends(get_storage)
):
    """Return recent events such as motion started/stopped, occupancy changed, or device connection transitions."""
    events = storage.get_events(limit=limit)
    return EventsResponse(
        events=events,
        total=len(events)
    )
