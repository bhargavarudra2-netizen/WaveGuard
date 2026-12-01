from fastapi import APIRouter, Depends
from .deps import get_app_state, get_data_manager
from ..core.state import ApplicationState
from ..services.data_manager import DataManager
from ..models.schemas import DeviceInfo, SerialPortsResponse, SerialPortInfo
from ..sources.hms_serial_source import list_available_serial_ports

router = APIRouter(prefix="/device", tags=["Device"])


@router.get("/info", response_model=DeviceInfo)
async def get_device_info(
    state: ApplicationState = Depends(get_app_state),
    manager: DataManager = Depends(get_data_manager),
):
    """Return device identity, connection status, firmware info, and data source."""
    src_info = manager.source.get_source_info()
    sys_status = state.get_system_status()

    mac = src_info.get("mac_address")
    if state.data_source_type == "simulated" and mac is None:
        mac = "1A:2B:3C:4D:5E:6F"

    return DeviceInfo(
        device_id=src_info.get("device_id", state.device_name),
        name="ESP32-S3 Wi-Fi CSI Sensing Node",
        connection_status=sys_status.device_connection_status,
        firmware_version=src_info.get("firmware_version", "esp-csi-v1.x"),
        data_source=state.data_source_type,
        mac_address=mac,
        channel=6 if state.data_source_type == "simulated" else None,
        peer=src_info.get("peer"),
        port=src_info.get("port"),
        baudrate=src_info.get("baudrate"),
        target=src_info.get("target"),
    )


@router.get("/ports", response_model=SerialPortsResponse)
async def get_serial_ports():
    """Enumerate available serial COM ports on the host."""
    raw_ports = list_available_serial_ports()
    ports = [SerialPortInfo(**p) for p in raw_ports]
    return SerialPortsResponse(ports=ports, total=len(ports))
