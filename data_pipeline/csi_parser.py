
import csv
import ast
import math
from pathlib import Path


HEADER_STANDARD = [
    "type", "id", "mac", "rssi", "rate", "sig_mode", "mcs",
    "bandwidth", "smoothing", "not_sounding", "aggregation",
    "stbc", "fec_coding", "sgi", "noise_floor", "ampdu_cnt",
    "channel", "secondary_channel", "local_timestamp", "ant",
    "sig_len", "rx_format", "len", "first_word", "data"
]


def parse_csi_line(line):
    """Parse one standard ESP32-S3 CSI_DATA CSV record."""

    try:
        row = next(csv.reader([line.strip()]))

        # Ignore logs and non-CSI records.
        if not row or row[0] != "CSI_DATA":
            return None

        if len(row) != len(HEADER_STANDARD):
            raise ValueError(
                f"Expected {len(HEADER_STANDARD)} fields, got {len(row)}"
            )

        record = dict(zip(HEADER_STANDARD, row))

        raw_values = ast.literal_eval(record["data"])

        if not isinstance(raw_values, list):
            raise ValueError("CSI data is not a list")

        raw_values = [int(value) for value in raw_values]

        if len(raw_values) != int(record["len"]):
            raise ValueError("CSI length mismatch")

        # ESP32-S3 standard branch: alternating I/Q values.
        i_values = raw_values[0::2]
        q_values = raw_values[1::2]

        amplitudes = [
            math.hypot(i, q)
            for i, q in zip(i_values, q_values)
        ]

        return {
            "packet_id": int(record["id"]),
            "mac": record["mac"],
            "rssi": int(record["rssi"]),
            "channel": int(record["channel"]),
            "local_timestamp": int(record["local_timestamp"]),
            "csi_length": int(record["len"]),
            "first_word_invalid": int(record["first_word"]),
            "raw_iq": raw_values,
            "amplitude": amplitudes,
            "subcarrier_count": len(amplitudes)
        }

    except (ValueError, SyntaxError, TypeError, StopIteration) as error:
        print(f"Skipping invalid CSI record: {error}")
        return None


def parse_file(input_file, output_file):
    """Parse raw collector CSV into structured CSI records."""

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0

    with open(input_file, newline="", encoding="utf-8-sig") as source:
        with open(output_path, "w", newline="", encoding="utf-8") as target:

            writer = csv.DictWriter(
                target,
                fieldnames=[
                    "packet_id", "mac", "rssi", "channel",
                    "local_timestamp", "csi_length",
                    "first_word_invalid", "subcarrier_count",
                    "raw_iq", "amplitude"
                ]
            )

            writer.writeheader()

            for row in csv.DictReader(source):
                result = parse_csi_line(row["raw_csi_line"])

                if result is None:
                    continue

                result["raw_iq"] = str(result["raw_iq"])
                result["amplitude"] = str(result["amplitude"])

                writer.writerow(result)
                count += 1

    print(f"Parsed {count} CSI records.")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    parse_file(
        "data/raw_csi.csv",
        "data/processed/parsed_csi.csv"
    )
