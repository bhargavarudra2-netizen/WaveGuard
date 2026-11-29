from fastapi import APIRouter, Depends
from .deps import get_app_state, get_data_manager
from ..core.state import ApplicationState
from ..services.data_manager import DataManager
from ..models.schemas import DeviceInfo

router = APIRouter(prefix="/device", tags=["Device"])


@router.get("/info", response_model=DeviceInfo)
async def get_device_info(
    state: ApplicationState = Depends(get_app_state),
    manager: DataManager = Depends(get_data_manager)
):
    """Return device identity, connection status, firmware info, and data source."""
    src_info = manager.source.get_source_info()

    return DeviceInfo(
        device_id=src_info.get("device_id", state.device_name),
        name="ESP32-S3 Wi-Fi CSI Sensing Node",
        connection_status=state.get_system_status().device_connection_status,
        firmware_version=src_info.get("firmware_version", "esp-csi-v1.x"),
        data_source=state.data_source_type,
        mac_address="1A:2B:3C:4D:5E:6F" if state.data_source_type == "simulated" else None,
        channel=6
    )
