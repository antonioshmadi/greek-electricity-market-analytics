from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from greek_power.data.market_panel import merge_henex_ipto_panels


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Expected YYYY-MM-DD date, received {value!r}"
        ) from exc


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Merge validated HEnEx and IPTO panels on compatible MTU grids."
    )
    parser.add_argument(
        "--henex",
        type=Path,
        default=Path("data/interim/henex_panel.parquet"),
    )
    parser.add_argument(
        "--ipto",
        type=Path,
        default=Path("data/interim/ipto_isp1_v1_panel.parquet"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/market_panel.parquet"),
    )
    parser.add_argument(
        "--audit-output",
        type=Path,
        default=Path("data/processed/time_grid_audit.csv"),
    )
    parser.add_argument(
        "--exclude-date",
        action="append",
        type=_parse_date,
        default=[],
        help=(
            "Explicitly exclude one HEnEx/IPTO time-grid mismatch date. "
            "Repeat for multiple dates."
        ),
    )
    args = parser.parse_args()

    if not args.henex.exists():
        raise SystemExit(f"HEnEx panel not found: {args.henex}")
    if not args.ipto.exists():
        raise SystemExit(f"IPTO panel not found: {args.ipto}")

    henex = pd.read_parquet(args.henex)
    ipto = pd.read_parquet(args.ipto)
    merged, audit = merge_henex_ipto_panels(
        henex,
        ipto,
        excluded_dates=args.exclude_date,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(args.output, index=False)
    args.audit_output.parent.mkdir(parents=True, exist_ok=True)
    audit.to_csv(args.audit_output, index=False)

    excluded = audit[audit["excluded"]]
    print(f"Wrote {len(merged):,} rows to {args.output}")
    print(f"Wrote time-grid audit to {args.audit_output}")
    print(f"Delivery dates retained: {merged['delivery_date'].nunique()}")
    print(f"Columns: {len(merged.columns)}")
    if excluded.empty:
        print("No dates excluded")
    else:
        print("Explicitly excluded time-grid mismatches:")
        print(
            excluded[
                ["delivery_date", "henex_mtu_count", "ipto_mtu_count"]
            ].to_string(index=False)
        )


if __name__ == "__main__":
    main()
