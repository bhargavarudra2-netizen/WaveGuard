
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from csi_parser import parse_csi_line


def test_valid_esp32s3_record():
    # Standard ESP32-S3 format: 24 metadata fields + CSI data
    values = [3, 4, 0, 0, 5, 12, 0, 0]

    line = (
        'CSI_DATA,1,AA:BB:CC:DD:EE:FF,-45,11,0,0,0,1,0,0,0,0,0,'
        '-96,0,6,0,123456,0,100,0,8,0,"['
        + ",".join(map(str, values))
        + ']"'
    )

    result = parse_csi_line(line)

    assert result is not None
    assert result["packet_id"] == 1
    assert result["mac"] == "AA:BB:CC:DD:EE:FF"
    assert result["rssi"] == -45
    assert result["csi_length"] == 8
    assert result["subcarrier_count"] == 4
    assert abs(result["amplitude"][0] - 5.0) < 0.001


def test_non_csi_record():
    assert parse_csi_line("SYSTEM_READY") is None


if __name__ == "__main__":
    test_valid_esp32s3_record()
    test_non_csi_record()
    print("All parser tests passed.")
