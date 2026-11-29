
import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

import serial


def collect(port, baud, output):
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Connecting to {port} at {baud} baud...")

    try:
        with serial.Serial(port, baud, timeout=1) as ser:
            print("Connected. Waiting for CSI_DATA records...")
            print("Press Ctrl+C to stop.")

            with output_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["received_at", "raw_csi_line"])

                count = 0

                while True:
                    raw = ser.readline()

                    if not raw:
                        continue

                    line = raw.decode("utf-8", errors="replace").strip()

                    if not line:
                        continue

                    if "CSI_DATA" in line:
                        received_at = datetime.now().isoformat(
                            timespec="milliseconds"
                        )
                        writer.writerow([received_at, line])
                        file.flush()

                        count += 1
                        print(f"[{count}] CSI record received")

    except serial.SerialException as error:
        print(f"Serial error: {error}")

    except KeyboardInterrupt:
        print(f"\nCollection stopped. Records saved: {count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Collect raw ESP32 CSI serial records."
    )
    parser.add_argument("--port", required=True, help="Serial port, e.g. COM5")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument(
        "--output",
        default="data/raw_csi.csv",
        help="Output CSV path"
    )

    args = parser.parse_args()
    collect(args.port, args.baud, args.output)
