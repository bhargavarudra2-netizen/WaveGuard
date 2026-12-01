from fastapi import APIRouter, Depends, Query, HTTPException, status
from .deps import get_app_state, get_data_manager
from ..core.config import settings
from ..core.state import ApplicationState
from ..services.data_manager import DataManager
from ..models.schemas import (
    SystemStatus,
    SystemControlResponse,
    SimulationMode,
    SimulationScenarioResponse,
    SourceMode,
    SourceSwitchRequest,
    SourceSwitchResponse,
    ReplayFilesResponse,
    ReplayFileInfo,
)
from ..simulation.source import CsiSimulatorSource
from ..sources.hms_serial_source import HmsSerialSource
from ..sources.hms_replay_source import HmsReplaySource, discover_hms_replay_files

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/status", response_model=SystemStatus)
async def get_system_status(state: ApplicationState = Depends(get_app_state)):
    """Return backend status, device connection, data source, and uptime."""
    return state.get_system_status()


@router.post("/start", response_model=SystemControlResponse)
async def start_system(manager: DataManager = Depends(get_data_manager)):
    """Start the active data acquisition and detection processing loop."""
    connected = await manager.start()
    sys_status = manager.state.get_system_status()
    msg = "WaveGuard data processing service started."
    if manager.state.data_source_type == "hardware" and not connected:
        msg = manager.state.last_error or "Hardware mode started, waiting for serial device connection."
    return SystemControlResponse(
        status="success" if connected or manager.state.data_source_type != "hardware" else "warning",
        message=msg,
        data_source=manager.state.data_source_type,
        engine_running=manager.state.is_running,
        device_connection_status=sys_status.device_connection_status,
        last_error=manager.state.last_error,
    )


@router.post("/stop", response_model=SystemControlResponse)
async def stop_system(manager: DataManager = Depends(get_data_manager)):
    """Safely stop the CSI/HMS data acquisition and detection processing loop."""
    await manager.stop()
    sys_status = manager.state.get_system_status()
    return SystemControlResponse(
        status="success",
        message="WaveGuard data processing service stopped.",
        data_source=manager.state.data_source_type,
        engine_running=manager.state.is_running,
        device_connection_status=sys_status.device_connection_status,
        last_error=manager.state.last_error,
    )


@router.post("/simulation/scenario", response_model=SimulationScenarioResponse)
async def set_simulation_scenario(
    mode: SimulationMode = Query(..., description="Simulation scenario: 'empty', 'stationary', 'movement', or 'cycle'"),
    manager: DataManager = Depends(get_data_manager),
):
    """Switch the simulated environment mode for testing."""
    if isinstance(manager.source, CsiSimulatorSource):
        manager.source.set_mode(mode.value)
        return SimulationScenarioResponse(
            status="success",
            message=f"Simulation scenario switched to '{mode.value}'.",
            mode=mode,
        )
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Active source is not a simulator. Cannot switch simulation scenario.",
    )


@router.post("/source", response_model=SourceSwitchResponse)
async def switch_data_source(
    request: SourceSwitchRequest,
    manager: DataManager = Depends(get_data_manager),
):
    """
    Switch the backend ingestion source cleanly between:
    - `simulated`: deterministic synthetic CSI simulator
    - `hardware`: physical ESP32-S3 serial stream emitting `HMS:` lines
    - `replay`: saved HMS log file replay
    """
    if request.source == SourceMode.SIMULATED:
        new_source = CsiSimulatorSource()
        await manager.switch_source_async(new_source, auto_start=request.auto_start)
        sys_status = manager.state.get_system_status()
        return SourceSwitchResponse(
            status="success",
            message="Switched to synthetic CSI simulator mode.",
            data_source=sys_status.data_source,
            device_connection_status=sys_status.device_connection_status,
            engine_running=manager.state.is_running,
            last_error=None,
        )

    if request.source == SourceMode.HARDWARE:
        chosen_port = (request.serial_port or "").strip() or settings.SERIAL_PORT
        if not chosen_port:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No serial port specified. Select an available COM port or set WAVEGUARD_SERIAL_PORT.",
            )
        baud = request.baudrate or settings.SERIAL_BAUDRATE
        new_source = HmsSerialSource(
            port=chosen_port,
            baudrate=baud,
            timeout=settings.SERIAL_TIMEOUT,
        )
        connected = await manager.switch_source_async(new_source, auto_start=request.auto_start)
        sys_status = manager.state.get_system_status()
        if request.auto_start and not connected:
            return SourceSwitchResponse(
                status="warning",
                message=sys_status.last_error or f"Serial port {chosen_port} unavailable; waiting for hardware.",
                data_source=sys_status.data_source,
                device_connection_status=sys_status.device_connection_status,
                engine_running=manager.state.is_running,
                last_error=sys_status.last_error,
            )
        return SourceSwitchResponse(
            status="success",
            message=f"Switched to hardware HMS serial mode on {chosen_port} @ {baud} baud.",
            data_source=sys_status.data_source,
            device_connection_status=sys_status.device_connection_status,
            engine_running=manager.state.is_running,
            last_error=sys_status.last_error,
        )

    # SourceMode.REPLAY
    chosen_file = (request.replay_file or "").strip() or settings.REPLAY_FILE
    if not chosen_file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No replay file specified. Provide 'replay_file' or set WAVEGUARD_REPLAY_FILE.",
        )

    try:
        new_source = HmsReplaySource(
            file_path=chosen_file,
            speed=request.replay_speed,
            loop=request.replay_loop,
        )
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to load replay file '{chosen_file}': {exc}",
        )

    await manager.switch_source_async(new_source, auto_start=request.auto_start)
    sys_status = manager.state.get_system_status()
    return SourceSwitchResponse(
        status="success",
        message=f"Loaded {new_source.total_samples} HMS samples from '{sys_status.replay_file}'.",
        data_source=sys_status.data_source,
        device_connection_status=sys_status.device_connection_status,
        engine_running=manager.state.is_running,
        last_error=None,
    )


@router.get("/replay/files", response_model=ReplayFilesResponse)
async def list_replay_files():
    """Discover saved log files in the workspace containing `HMS:` lines."""
    discovered = discover_hms_replay_files()
    files = [ReplayFileInfo(**item) for item in discovered]
    return ReplayFilesResponse(files=files, total=len(files))
