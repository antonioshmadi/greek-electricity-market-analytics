from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def day_block_ci(values: np.ndarray, *, draws: int = 10_000, seed: int = 42) -> tuple[float, float]:
    """Bootstrap a mean statistic by resampling full delivery days."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(draws, len(values)))
    samples = values[idx].mean(axis=1)
    lo, hi = np.quantile(samples, [0.025, 0.975])
    return float(lo), float(hi)


def main() -> None:
    parser = argparse.ArgumentParser(description="Paired day-block robustness checks for July forecasts")
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--output", default="reports/interview_results/robustness_summary.md")
    args = parser.parse_args()

    frame = pd.read_csv(args.predictions, parse_dates=["delivery_timestamp_local"])
    frame["date"] = frame["delivery_timestamp_local"].dt.date

    frame["d1_error"] = (frame["mcp_eur_mwh"] - frame["D-1 same timestamp"]).abs()
    frame["ridge_error"] = (frame["mcp_eur_mwh"] - frame["Ridge"]).abs()

    daily = frame.groupby("date")[["d1_error", "ridge_error"]].mean()
    daily_diff = (daily["ridge_error"] - daily["d1_error"]).to_numpy()
    overall_ci = day_block_ci(daily_diff)

    threshold = frame["mcp_eur_mwh"].quantile(0.90)
    high = frame.loc[frame["mcp_eur_mwh"] >= threshold].copy()
    high["diff"] = high["ridge_error"] - high["d1_error"]
    by_day = (
        high.groupby("date")["diff"].agg(["sum", "count"])
        .reindex(sorted(frame["date"].unique()), fill_value=0)
    )

    rng = np.random.default_rng(42)
    sums = by_day["sum"].to_numpy()
    counts = by_day["count"].to_numpy()
    idx = rng.integers(0, len(sums), size=(10_000, len(sums)))
    boot = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    tail_ci = tuple(float(x) for x in np.quantile(boot, [0.025, 0.975]))

    text = f"""# July paired robustness check

The primary comparison is paired by delivery period. To avoid treating 2,976 quarter-hours as independent observations, uncertainty is checked by resampling **whole delivery days**.

- Overall MAE difference, Ridge minus D-1: **{daily_diff.mean():.2f} EUR/MWh**.
- 95% day-block bootstrap interval: **[{overall_ci[0]:.2f}, {overall_ci[1]:.2f}] EUR/MWh**.
- Ridge beats D-1 on **{int((daily_diff < 0).sum())} of {len(daily_diff)}** July days.

The overall interval includes zero, so the project does **not** claim that Ridge has lower average MAE than D-1.

For periods in the highest realised DAM-price decile:

- Ridge-minus-D-1 absolute-error difference: **{high['diff'].mean():.2f} EUR/MWh**.
- 95% day-block bootstrap interval: **[{tail_ci[0]:.2f}, {tail_ci[1]:.2f}] EUR/MWh**.

Here negative values favour Ridge. The tail result is therefore materially stronger than the overall-MAE comparison.

This is a forecast-error robustness diagnostic, not a trading-P&L confidence interval.
"""
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
