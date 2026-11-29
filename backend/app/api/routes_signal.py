from fastapi import APIRouter, Depends
from .deps import get_app_state
from ..core.state import ApplicationState
from ..models.schemas import SignalInfo

router = APIRouter(prefix="/signal", tags=["Signal"])


@router.get("/latest", response_model=SignalInfo)
async def get_latest_signal(state: ApplicationState = Depends(get_app_state)):
    """Return latest signal metrics including RSSI, packet rate, and CSI features."""
    return state.latest_signal
