from fastapi import APIRouter, Depends, Query
from .deps import get_app_state, get_storage
from ..core.state import ApplicationState
from ..services.storage import StorageService
from ..models.schemas import DetectionCurrent, DetectionHistoryResponse

router = APIRouter(prefix="/detection", tags=["Detection"])


@router.get("/current", response_model=DetectionCurrent)
async def get_current_detection(state: ApplicationState = Depends(get_app_state)):
    """Return the latest occupancy and motion assessment."""
    return state.current_detection


@router.get("/history", response_model=DetectionHistoryResponse)
async def get_detection_history(
    limit: int = Query(50, ge=1, le=500, description="Max number of historical detection records"),
    storage: StorageService = Depends(get_storage)
):
    """Return recent historical detection records with timestamps and states."""
    records = storage.get_detection_history(limit=limit)
    return DetectionHistoryResponse(
        records=records,
        total=len(records)
    )
