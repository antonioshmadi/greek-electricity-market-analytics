from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from greek_power.data_quality import audit_henex_panel, render_henex_quality_report


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Expected YYYY-MM-DD date, received {value!r}"
        ) from exc


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the reproducible Day 1 HEnEx data-quality report."
    )
    parser.add_argument(
        "--panel",
        type=Path,
        default=Path("data/interim/henex_panel.parquet"),
    )
    parser.add_argument(
        "--raw-root",
        type=Path,
        default=Path("data/raw/henex"),
    )
    parser.add_argument(
        "--time-grid-audit",
        type=Path,
        default=Path("data/processed/time_grid_audit.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/data_quality_henex.md"),
    )
    parser.add_argument("--start", type=_parse_date, default=date(2026, 1, 1))
    parser.add_argument("--end", type=_parse_date, default=date(2026, 7, 31))
    args = parser.parse_args()

    if not args.panel.exists():
        raise SystemExit(f"HEnEx panel not found: {args.panel}")
    if not args.raw_root.exists():
        raise SystemExit(f"HEnEx raw directory not found: {args.raw_root}")

    panel = pd.read_parquet(args.panel)
    audit = audit_henex_panel(
        panel,
        start=args.start,
        end=args.end,
        raw_root=args.raw_root,
    )
    grid_audit = (
        pd.read_csv(args.time_grid_audit)
        if args.time_grid_audit.exists()
        else None
    )
    report = render_henex_quality_report(
        audit,
        start=args.start,
        end=args.end,
        panel_path=args.panel,
        raw_root=args.raw_root,
        time_grid_audit=grid_audit,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")

    print(f"Wrote Day 1 report to {args.output}")
    print(f"Status: {'PASS' if audit.passed else 'FAIL'}")
    print(f"Rows: {audit.overview['rows']:,}")
    print(f"Delivery dates: {audit.overview['delivery_dates']}")
    print(
        f"Checks passed: {(audit.checks['status'] == 'PASS').sum()} "
        f"of {len(audit.checks)}"
    )
    if not audit.passed:
        failed = audit.checks.loc[audit.checks["status"] == "FAIL"]
        print(failed.to_string(index=False))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
