from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from greek_power.data.ip_to import (
    build_isp1_forecast_panel,
    parse_isp1_day_ahead_forecast,
)


REQUIRED_MANIFEST_COLUMNS = {
    "delivery_date",
    "forecast_type",
    "forecast_version",
    "published_at",
    "source_url",
    "description",
    "local_path",
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parse downloaded IPTO ISP1 Load/RES forecasts into one panel."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("data/raw/ip_to/isp1_v1"),
        help="Directory containing manifest.csv and downloaded forecast files.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/interim/ipto_isp1_v1_panel.parquet"),
    )
    parser.add_argument(
        "--daily-counts-output",
        type=Path,
        default=Path("data/interim/ipto_isp1_v1_daily_counts.csv"),
    )
    args = parser.parse_args()

    manifest_path = args.root / "manifest.csv"
    if not manifest_path.exists():
        raise SystemExit(f"Manifest not found: {manifest_path}")

    manifest = pd.read_csv(manifest_path)
    missing = sorted(REQUIRED_MANIFEST_COLUMNS.difference(manifest.columns))
    if missing:
        raise SystemExit(f"Manifest is missing columns: {missing}")
    if manifest.duplicated(["delivery_date", "forecast_type"]).any():
        raise SystemExit("Manifest has duplicate delivery_date/forecast_type rows")

    paths = [Path(path) for path in manifest["local_path"]]
    absent = [str(path) for path in paths if not path.exists()]
    if absent:
        raise SystemExit(f"Manifest references missing files: {absent[:5]}")

    parsed = [parse_isp1_day_ahead_forecast(path) for path in paths]
    panel = build_isp1_forecast_panel(parsed)

    expected_dates = pd.to_datetime(manifest["delivery_date"]).dt.date.nunique()
    actual_dates = panel["delivery_date"].nunique()
    if actual_dates != expected_dates:
        raise SystemExit(
            f"Parsed {actual_dates} dates but manifest contains {expected_dates}"
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(args.output, index=False)

    daily_counts = (
        panel.groupby("delivery_date")
        .size()
        .rename("ipto_mtu_count")
        .reset_index()
    )
    args.daily_counts_output.parent.mkdir(parents=True, exist_ok=True)
    daily_counts.to_csv(args.daily_counts_output, index=False)

    unusual = daily_counts[daily_counts["ipto_mtu_count"] != 96]
    print(f"Wrote {len(panel):,} MTUs to {args.output}")
    print(f"Wrote daily counts to {args.daily_counts_output}")
    print(f"Delivery dates: {actual_dates}")
    if unusual.empty:
        print("All IPTO delivery dates contain 96 MTUs")
    else:
        print("IPTO dates not containing 96 MTUs:")
        print(unusual.to_string(index=False))


if __name__ == "__main__":
    main()
