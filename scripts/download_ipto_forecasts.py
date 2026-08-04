from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from greek_power.data.ip_to import (
    download_isp1_forecast_range,
    write_isp1_manifest,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download IPTO ISP1 day-ahead Load and RES forecasts."
    )
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--end", required=True, type=date.fromisoformat)
    parser.add_argument("--version", type=int, default=1)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or Path(f"data/raw/ip_to/isp1_v{args.version}")

    records, failures = download_isp1_forecast_range(
        args.start, args.end, output, version=args.version
    )
    manifest = write_isp1_manifest(records, output / "manifest.csv")

    print(f"Downloaded/reused {len(records)} files")
    print(f"Manifest: {manifest}")
    if failures:
        print(f"Failures: {len(failures)}")
        for failure in failures:
            print(*failure, sep=" | ")


if __name__ == "__main__":
    main()
