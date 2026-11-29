from fastapi import APIRouter, Depends, Query, HTTPException, status
from typing import Optional
from .deps import get_app_state, get_data_manager
from ..core.state import ApplicationState
from ..services.data_manager import DataManager
from ..models.schemas import (
    SystemStatus,
    SystemControlResponse,
    SimulationMode,
    SimulationScenarioResponse
)
from ..simulation.source import CsiSimulatorSource

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/status", response_model=SystemStatus)
async def get_system_status(state: ApplicationState = Depends(get_app_state)):
    """Return backend status, device connection, data source, and uptime."""
    return state.get_system_status()


@router.post("/start", response_model=SystemControlResponse)
async def start_system(manager: DataManager = Depends(get_data_manager)):
    """Start the CSI data acquisition and detection processing loop."""
    await manager.start()
    return SystemControlResponse(
        status="success",
        message="WaveGuard data processing service started.",
        data_source=manager.state.data_source_type,
        engine_running=manager.state.is_running
    )


@router.post("/stop", response_model=SystemControlResponse)
async def stop_system(manager: DataManager = Depends(get_data_manager)):
    """Safely stop the CSI data acquisition and detection processing loop."""
    await manager.stop()
    return SystemControlResponse(
        status="success",
        message="WaveGuard data processing service stopped.",
        data_source=manager.state.data_source_type,
        engine_running=manager.state.is_running
    )


@router.post("/simulation/scenario", response_model=SimulationScenarioResponse)
async def set_simulation_scenario(
    mode: SimulationMode = Query(..., description="Simulation scenario: 'empty', 'stationary', 'movement', or 'cycle'"),
    manager: DataManager = Depends(get_data_manager)
):
    """Switch the simulated environment mode for testing."""
    if isinstance(manager.source, CsiSimulatorSource):
        manager.source.set_mode(mode.value)
        return SimulationScenarioResponse(
            status="success",
            message=f"Simulation scenario switched to '{mode.value}'.",
            mode=mode
        )
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Active source is not a simulator. Cannot switch simulation scenario."
    )
