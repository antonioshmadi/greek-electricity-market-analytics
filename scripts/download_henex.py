from __future__ import annotations

import argparse
import logging
from datetime import date
from pathlib import Path

from greek_power.data.henex import download_henex_range


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--end", required=True, type=date.fromisoformat)
    parser.add_argument("--output", type=Path, default=Path("data/raw/henex"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    records, failures = download_henex_range(args.start, args.end, args.output)
    print(f"Downloaded/reused {len(records)} files")
    if failures:
        print(f"Failures: {len(failures)}")
        for failure in failures:
            print(*failure, sep=" | ")


if __name__ == "__main__":
    main()
