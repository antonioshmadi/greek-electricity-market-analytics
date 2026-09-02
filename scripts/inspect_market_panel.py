from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from greek_power.features import (
    add_calendar_features,
    add_expanding_hour_of_week_median,
    add_price_lags,
    select_safe_model_features,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit a processed Greek power-market panel before modelling")
    parser.add_argument("--input", required=True)
    args = parser.parse_args()

    path = Path(args.input)
    if path.suffix.lower() in {".parquet", ".pq"}:
        frame = pd.read_parquet(path)
    else:
        frame = pd.read_csv(path)

    required = {"delivery_timestamp_local", "mcp_eur_mwh"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise SystemExit(f"Missing required columns: {missing}")

    ts = pd.to_datetime(frame["delivery_timestamp_local"])
    print(f"File: {path}")
    print(f"Rows: {len(frame):,}")
    print(f"Columns: {len(frame.columns)}")
    print(f"Date range: {ts.min()} -> {ts.max()}")
    print(f"Duplicate delivery timestamps: {int(ts.duplicated().sum())}")
    print(f"Missing MCP: {int(frame['mcp_eur_mwh'].isna().sum())}")

    by_day = pd.Series(1, index=ts).groupby(ts.dt.date.to_numpy()).sum()
    print("MTUs/day counts:")
    print(by_day.value_counts().sort_index().to_string())

    prepared = add_calendar_features(frame)
    prepared = add_price_lags(prepared)
    prepared = add_expanding_hour_of_week_median(prepared)
    features = select_safe_model_features(prepared)

    print("\nSelected day-ahead-safe numeric features:")
    for feature in features:
        print(f"  - {feature}")

    suspicious = [
        c
        for c in frame.columns
        if any(k in c.lower() for k in ("actual", "error", "scada", "imbalance", "balancing", "settlement"))
    ]
    if suspicious:
        print("\nEx-post / suspicious columns present but excluded from the day-ahead feature contract:")
        for col in suspicious:
            print(f"  - {col}")


if __name__ == "__main__":
    main()
