from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from greek_power.evaluation import absolute_imbalance_exposure, imbalance_spread_pnl


def main() -> None:
    parser = argparse.ArgumentParser(description="Rank ex-post imbalance exposure")
    parser.add_argument("--input", required=True)
    parser.add_argument("--position-error-col", required=True, help="Actual minus final market position, MWh")
    parser.add_argument("--imbalance-price-col", required=True)
    parser.add_argument("--dam-price-col", default="mcp_eur_mwh")
    parser.add_argument("--timestamp-col", default="delivery_timestamp_local")
    parser.add_argument("--output", default="reports/interview_results/top_imbalance_exposures.csv")
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    frame["imbalance_spread_pnl_eur"] = imbalance_spread_pnl(
        frame[args.position_error_col],
        frame[args.imbalance_price_col],
        frame[args.dam_price_col],
    )
    frame["absolute_imbalance_exposure_eur"] = absolute_imbalance_exposure(
        frame[args.position_error_col],
        frame[args.imbalance_price_col],
        frame[args.dam_price_col],
    )
    columns = [
        args.timestamp_col,
        args.position_error_col,
        args.dam_price_col,
        args.imbalance_price_col,
        "imbalance_spread_pnl_eur",
        "absolute_imbalance_exposure_eur",
    ]
    ranked = frame[columns].sort_values("absolute_imbalance_exposure_eur", ascending=False).head(20)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    ranked.to_csv(output, index=False)
    print(ranked.to_string(index=False))


if __name__ == "__main__":
    main()
