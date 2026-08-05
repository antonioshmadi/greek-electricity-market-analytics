from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

KEY_COLUMNS = ["delivery_date", "mtu"]
REQUIRED_COLUMNS = [
    "delivery_date",
    "mtu",
    "delivery_timestamp_local",
    "duration_minutes",
    "mcp_eur_mwh",
]
ALLOWED_DAILY_MTU_COUNTS = (92, 96, 100)
SECTION_TOTALS = {
    "production": "premarket__production__production",
    "demand": "premarket__demand__demand",
    "imports": "premarket__imports__total_imports",
    "exports": "premarket__exports__total_exports",
}
RAW_FILENAME_PATTERN = re.compile(
    r"^(?P<yyyymmdd>\d{8})_EL-DAM_"
    r"(?P<dataset>Results|PreMarketSummary)_EN_v(?P<version>\d{2})\.xlsx$"
)


@dataclass(frozen=True)
class HenexQualityAudit:
    checks: pd.DataFrame
    overview: dict[str, object]
    daily_counts: pd.DataFrame
    daily_count_distribution: pd.DataFrame
    price_summary: pd.DataFrame
    missingness: pd.DataFrame
    reconciliation: pd.DataFrame
    raw_files: pd.DataFrame
    raw_inventory: pd.DataFrame
    column_inventory: pd.DataFrame

    @property
    def passed(self) -> bool:
        return bool((self.checks["status"] == "PASS").all())


def _date_range(start: date, end: date) -> list[date]:
    if end < start:
        raise ValueError("end must not precede start")
    return pd.date_range(start, end, freq="D").date.tolist()


def _require_columns(frame: pd.DataFrame, columns: Iterable[str]) -> None:
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise ValueError(f"HEnEx panel is missing required columns: {missing}")


def _check_row(name: str, result: str, passed: bool) -> dict[str, str]:
    return {
        "check": name,
        "result": result,
        "status": "PASS" if passed else "FAIL",
    }


def scan_henex_raw_files(raw_root: str | Path) -> tuple[pd.DataFrame, list[str]]:
    """Parse the delivery date, dataset kind and version from raw HEnEx files."""
    root = Path(raw_root)
    rows: list[dict[str, object]] = []
    unrecognized: list[str] = []
    if not root.exists():
        return pd.DataFrame(
            columns=["kind", "delivery_date", "version", "path"]
        ), [str(root)]

    for path in sorted(root.rglob("*.xlsx")):
        match = RAW_FILENAME_PATTERN.fullmatch(path.name)
        if match is None:
            unrecognized.append(str(path))
            continue
        dataset = match.group("dataset")
        rows.append(
            {
                "kind": "results" if dataset == "Results" else "premarket",
                "delivery_date": pd.to_datetime(
                    match.group("yyyymmdd"), format="%Y%m%d"
                ).date(),
                "version": int(match.group("version")),
                "path": str(path),
            }
        )

    return pd.DataFrame(
        rows, columns=["kind", "delivery_date", "version", "path"]
    ), unrecognized


def _build_raw_inventory(
    raw_files: pd.DataFrame,
    *,
    start: date,
    end: date,
) -> pd.DataFrame:
    expected_dates = set(_date_range(start, end))
    rows: list[dict[str, object]] = []
    for kind in ("results", "premarket"):
        subset = raw_files.loc[raw_files["kind"] == kind].copy()
        observed_dates = set(subset["delivery_date"].tolist())
        duplicate_dates = int(subset.duplicated("delivery_date", keep=False).sum())
        versions = (
            subset["version"].value_counts().sort_index().to_dict()
            if not subset.empty
            else {}
        )
        rows.append(
            {
                "kind": kind,
                "files": int(len(subset)),
                "unique_dates": int(subset["delivery_date"].nunique()),
                "first_date": subset["delivery_date"].min() if not subset.empty else None,
                "last_date": subset["delivery_date"].max() if not subset.empty else None,
                "missing_dates": int(len(expected_dates - observed_dates)),
                "unexpected_dates": int(len(observed_dates - expected_dates)),
                "duplicate_file_rows": duplicate_dates,
                "versions": ", ".join(
                    f"v{int(version):02d}: {int(count)}"
                    for version, count in versions.items()
                ),
            }
        )
    return pd.DataFrame(rows)


def _build_reconciliation(panel: pd.DataFrame, tolerance: float) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for section, total_column in SECTION_TOTALS.items():
        prefix = f"premarket__{section}__"
        component_columns = [
            column
            for column in panel.columns
            if column.startswith(prefix) and column != total_column
        ]
        if total_column not in panel.columns or not component_columns:
            rows.append(
                {
                    "section": section,
                    "total_column": total_column,
                    "component_count": len(component_columns),
                    "rows_checked": 0,
                    "max_abs_difference": np.nan,
                    "rows_above_tolerance": 0,
                    "status": "NOT_APPLICABLE",
                }
            )
            continue

        total = pd.to_numeric(panel[total_column], errors="coerce")
        components = panel[component_columns].apply(pd.to_numeric, errors="coerce")
        valid = total.notna()
        discrepancy = (components.fillna(0.0).sum(axis=1) - total).abs()
        bad = valid & discrepancy.gt(tolerance)
        rows.append(
            {
                "section": section,
                "total_column": total_column,
                "component_count": len(component_columns),
                "rows_checked": int(valid.sum()),
                "max_abs_difference": (
                    float(discrepancy.loc[valid].max()) if valid.any() else np.nan
                ),
                "rows_above_tolerance": int(bad.sum()),
                "status": "PASS" if not bad.any() else "FAIL",
            }
        )
    return pd.DataFrame(rows)


def _build_column_inventory(panel: pd.DataFrame) -> pd.DataFrame:
    groups: dict[str, list[str]] = {
        "identifier/time": [],
        "target price": [],
        "HEnEx pre-market": [],
        "HEnEx cleared trades": [],
    }
    identifier_columns = {
        "delivery_date",
        "mtu",
        "delivery_timestamp_local",
        "duration_minutes",
    }
    for column in panel.columns:
        if column in identifier_columns:
            groups["identifier/time"].append(column)
        elif column == "mcp_eur_mwh":
            groups["target price"].append(column)
        elif column.startswith("premarket__"):
            groups["HEnEx pre-market"].append(column)
        else:
            groups["HEnEx cleared trades"].append(column)

    return pd.DataFrame(
        [
            {
                "group": group,
                "column_count": len(columns),
                "columns": ", ".join(columns),
            }
            for group, columns in groups.items()
        ]
    )


def audit_henex_panel(
    panel: pd.DataFrame,
    *,
    start: date,
    end: date,
    raw_root: str | Path | None = None,
    allowed_daily_mtu_counts: tuple[int, ...] = ALLOWED_DAILY_MTU_COUNTS,
    tolerance: float = 1e-8,
) -> HenexQualityAudit:
    """Audit the Day 1 HEnEx panel without silently repairing any violation."""
    _require_columns(panel, REQUIRED_COLUMNS)
    if panel.empty:
        raise ValueError("HEnEx panel is empty")

    frame = panel.copy()
    frame["delivery_date"] = pd.to_datetime(
        frame["delivery_date"], errors="raise"
    ).dt.date
    frame["mtu"] = pd.to_numeric(frame["mtu"], errors="raise").astype(int)

    expected_dates = set(_date_range(start, end))
    observed_dates = set(frame["delivery_date"].unique().tolist())
    missing_dates = sorted(expected_dates - observed_dates)
    unexpected_dates = sorted(observed_dates - expected_dates)

    duplicate_key_rows = int(frame.duplicated(KEY_COLUMNS, keep=False).sum())

    daily_rows: list[dict[str, object]] = []
    for delivery_date, group in frame.groupby("delivery_date", sort=True):
        mtus = sorted(group["mtu"].tolist())
        count = len(group)
        sequence_ok = mtus == list(range(1, count + 1))
        daily_rows.append(
            {
                "delivery_date": delivery_date,
                "mtu_count": count,
                "mtu_min": min(mtus),
                "mtu_max": max(mtus),
                "unique_mtu_count": int(group["mtu"].nunique()),
                "sequence_ok": sequence_ok,
                "allowed_count": count in allowed_daily_mtu_counts,
            }
        )
    daily_counts = pd.DataFrame(daily_rows)
    daily_count_distribution = (
        daily_counts["mtu_count"]
        .value_counts()
        .sort_index()
        .rename_axis("mtu_count")
        .reset_index(name="delivery_dates")
    )

    price = pd.to_numeric(frame["mcp_eur_mwh"], errors="coerce")
    finite_price = np.isfinite(price.to_numpy(dtype=float, na_value=np.nan))
    price_values = price.dropna()
    quantiles = price_values.quantile([0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99])
    price_summary = pd.DataFrame(
        {
            "metric": [
                "count",
                "mean",
                "standard deviation",
                "minimum",
                "1st percentile",
                "5th percentile",
                "25th percentile",
                "median",
                "75th percentile",
                "95th percentile",
                "99th percentile",
                "maximum",
                "negative-price MTUs",
                "negative-price share",
                "zero-price MTUs",
                "MTUs above EUR 200/MWh",
            ],
            "value": [
                int(price_values.count()),
                float(price_values.mean()),
                float(price_values.std()),
                float(price_values.min()),
                float(quantiles.loc[0.01]),
                float(quantiles.loc[0.05]),
                float(quantiles.loc[0.25]),
                float(quantiles.loc[0.50]),
                float(quantiles.loc[0.75]),
                float(quantiles.loc[0.95]),
                float(quantiles.loc[0.99]),
                float(price_values.max()),
                int((price_values < 0).sum()),
                float((price_values < 0).mean()),
                int((price_values == 0).sum()),
                int((price_values > 200).sum()),
            ],
        }
    )

    missingness = pd.DataFrame(
        {
            "column": frame.columns,
            "missing_count": [int(frame[column].isna().sum()) for column in frame.columns],
        }
    )
    missingness["missing_share"] = missingness["missing_count"] / len(frame)
    missingness = missingness.sort_values(
        ["missing_count", "column"], ascending=[False, True]
    ).reset_index(drop=True)

    numeric = frame.select_dtypes(include=[np.number])
    nonfinite_numeric_cells = 0
    for column in numeric.columns:
        values = pd.to_numeric(numeric[column], errors="coerce").to_numpy(
            dtype=float, na_value=np.nan
        )
        nonfinite_numeric_cells += int((~np.isfinite(values) & ~np.isnan(values)).sum())

    premarket_columns = [
        column for column in frame.columns if column.startswith("premarket__")
    ]
    missing_premarket_cells = int(frame[premarket_columns].isna().sum().sum())
    reconciliation = _build_reconciliation(frame, tolerance)
    applicable_reconciliation = reconciliation.loc[
        reconciliation["status"] != "NOT_APPLICABLE"
    ]
    reconciliation_passed = bool(
        not applicable_reconciliation.empty
        and (applicable_reconciliation["status"] == "PASS").all()
    )

    raw_files = pd.DataFrame(
        columns=["kind", "delivery_date", "version", "path"]
    )
    raw_inventory = pd.DataFrame()
    raw_unrecognized: list[str] = []
    if raw_root is not None:
        raw_files, raw_unrecognized = scan_henex_raw_files(raw_root)
        raw_inventory = _build_raw_inventory(raw_files, start=start, end=end)

    checks: list[dict[str, str]] = []
    checks.append(
        _check_row(
            "Unique (delivery_date, mtu) key",
            f"{duplicate_key_rows} rows belong to duplicated keys",
            duplicate_key_rows == 0,
        )
    )
    checks.append(
        _check_row(
            "Complete calendar coverage",
            f"{len(missing_dates)} missing and {len(unexpected_dates)} unexpected dates",
            not missing_dates and not unexpected_dates,
        )
    )
    invalid_count_dates = int((~daily_counts["allowed_count"]).sum())
    checks.append(
        _check_row(
            "Allowed 92/96/100-MTU day lengths",
            f"{invalid_count_dates} dates have an invalid MTU count",
            invalid_count_dates == 0,
        )
    )
    invalid_sequence_dates = int((~daily_counts["sequence_ok"]).sum())
    checks.append(
        _check_row(
            "Contiguous MTU numbering from 1",
            f"{invalid_sequence_dates} dates have gaps, duplicates or shifted numbering",
            invalid_sequence_dates == 0,
        )
    )
    checks.append(
        _check_row(
            "MCP completeness and finiteness",
            f"{int(price.isna().sum())} missing and {int((~finite_price).sum())} non-finite values",
            int(price.isna().sum()) == 0 and bool(finite_price.all()),
        )
    )
    checks.append(
        _check_row(
            "Numeric infinity check",
            f"{nonfinite_numeric_cells} positive/negative infinity cells",
            nonfinite_numeric_cells == 0,
        )
    )
    checks.append(
        _check_row(
            "Pre-market completeness after structural-zero reconciliation",
            f"{missing_premarket_cells} missing cells across {len(premarket_columns)} columns",
            bool(premarket_columns) and missing_premarket_cells == 0,
        )
    )
    checks.append(
        _check_row(
            "Pre-market section accounting",
            (
                f"{int((applicable_reconciliation['status'] == 'FAIL').sum())} "
                "applicable sections fail the tolerance"
                if not applicable_reconciliation.empty
                else "no applicable total/component sections found"
            ),
            reconciliation_passed,
        )
    )
    duration = pd.to_numeric(frame["duration_minutes"], errors="coerce")
    invalid_duration = int((duration != 15).sum())
    checks.append(
        _check_row(
            "15-minute delivery duration",
            f"{invalid_duration} rows differ from 15 minutes",
            invalid_duration == 0,
        )
    )

    if raw_root is not None:
        raw_passed = (
            not raw_inventory.empty
            and not raw_unrecognized
            and bool(
                (
                    (raw_inventory["files"] == len(expected_dates))
                    & (raw_inventory["unique_dates"] == len(expected_dates))
                    & (raw_inventory["missing_dates"] == 0)
                    & (raw_inventory["unexpected_dates"] == 0)
                    & (raw_inventory["duplicate_file_rows"] == 0)
                ).all()
            )
        )
        checks.append(
            _check_row(
                "Raw Results and Pre-Market file coverage",
                (
                    f"{len(raw_files)} recognized files; "
                    f"{len(raw_unrecognized)} unrecognized XLSX files"
                ),
                raw_passed,
            )
        )

    overview = {
        "rows": int(len(frame)),
        "columns": int(len(frame.columns)),
        "delivery_dates": int(frame["delivery_date"].nunique()),
        "first_date": min(observed_dates),
        "last_date": max(observed_dates),
        "duplicate_key_rows": duplicate_key_rows,
        "missing_dates": missing_dates,
        "unexpected_dates": unexpected_dates,
        "premarket_columns": len(premarket_columns),
        "cleared_trade_columns": int(
            sum(
                1
                for column in frame.columns
                if column not in REQUIRED_COLUMNS and not column.startswith("premarket__")
            )
        ),
        "total_missing_cells": int(frame.isna().sum().sum()),
        "nonfinite_numeric_cells": nonfinite_numeric_cells,
    }

    return HenexQualityAudit(
        checks=pd.DataFrame(checks),
        overview=overview,
        daily_counts=daily_counts,
        daily_count_distribution=daily_count_distribution,
        price_summary=price_summary,
        missingness=missingness,
        reconciliation=reconciliation,
        raw_files=raw_files,
        raw_inventory=raw_inventory,
        column_inventory=_build_column_inventory(frame),
    )


def _format_cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (float, np.floating)):
        if math.isnan(float(value)):
            return ""
        if abs(float(value)) < 1 and float(value) != 0:
            return f"{float(value):.6f}"
        return f"{float(value):,.4f}".rstrip("0").rstrip(".")
    if isinstance(value, (np.integer, int)):
        return f"{int(value):,}"
    text = str(value).replace("|", "\\|").replace("\n", " ")
    return text


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    headers = [str(column) for column in frame.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in frame.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(_format_cell(value) for value in row) + " |")
    return "\n".join(lines)


def render_henex_quality_report(
    audit: HenexQualityAudit,
    *,
    start: date,
    end: date,
    panel_path: str | Path,
    raw_root: str | Path,
    time_grid_audit: pd.DataFrame | None = None,
) -> str:
    """Render a deterministic Markdown report from a completed HEnEx audit."""
    status = "PASS" if audit.passed else "FAIL"
    overview = audit.overview
    nonstandard = audit.daily_counts.loc[
        audit.daily_counts["mtu_count"] != 96,
        ["delivery_date", "mtu_count", "sequence_ok", "allowed_count"],
    ]
    missing_columns = audit.missingness.loc[
        audit.missingness["missing_count"] > 0
    ].copy()

    price_table = audit.price_summary.copy()
    price_table["value"] = price_table["value"].astype(object)
    share_metrics = price_table["metric"].str.contains("share")
    price_table.loc[share_metrics, "value"] = price_table.loc[
        share_metrics, "value"
    ].map(lambda value: f"{float(value):.4%}")

    sections: list[str] = [
        "# HEnEx Day 1 Data-Quality Report",
        "",
        "## Scope",
        "",
        (
            f"This report audits the HEnEx Day-Ahead Market Results and "
            f"Pre-Market Summary panel for **{start.isoformat()} to "
            f"{end.isoformat()}**. It is generated from "
            f"`{panel_path}` and the raw workbook inventory under `{raw_root}`."
        ),
        "",
        "No value is repaired by the reporting step. Contract violations are "
        "reported as failures; structural pre-market blanks were converted to zero "
        "only during ingestion after section totals reconciled with their components.",
        "",
        "## Executive status",
        "",
        f"**Overall status: {status}.**",
        "",
        _markdown_table(audit.checks),
        "",
        "## Panel overview",
        "",
        _markdown_table(
            pd.DataFrame(
                {
                    "metric": [
                        "rows",
                        "columns",
                        "delivery dates",
                        "first delivery date",
                        "last delivery date",
                        "pre-market columns",
                        "cleared-trade columns",
                        "total missing cells",
                    ],
                    "value": [
                        overview["rows"],
                        overview["columns"],
                        overview["delivery_dates"],
                        overview["first_date"],
                        overview["last_date"],
                        overview["premarket_columns"],
                        overview["cleared_trade_columns"],
                        overview["total_missing_cells"],
                    ],
                }
            )
        ),
        "",
        "## Delivery-grid audit",
        "",
        "Daily MTU-count distribution:",
        "",
        _markdown_table(audit.daily_count_distribution),
        "",
        "Dates with a non-96-MTU grid:",
        "",
        _markdown_table(nonstandard),
        "",
        "HEnEx therefore preserves the market-day grid directly rather than "
        "constructing MTUs from a naive local-time sequence.",
        "",
        "## MCP distribution",
        "",
        _markdown_table(price_table),
        "",
        "The distribution is descriptive. It is not evidence of a trading edge "
        "and does not use a train/test split.",
        "",
        "## Missingness",
        "",
    ]

    if missing_columns.empty:
        sections.extend(["No missing cells were found in the normalized HEnEx panel.", ""])
    else:
        sections.extend(
            [
                "Columns containing missing values:",
                "",
                _markdown_table(missing_columns),
                "",
            ]
        )

    sections.extend(
        [
            "## Pre-market accounting reconciliation",
            "",
            _markdown_table(audit.reconciliation),
            "",
            (
                "For each applicable section, blank component cells are treated as "
                "zero only when the component sum equals the published section total "
                "within the stated numerical tolerance."
            ),
            "",
            "## Raw workbook inventory",
            "",
            _markdown_table(audit.raw_inventory),
            "",
            "Version counts are derived from the official HEnEx filenames. The "
            "ingestion contract requires exactly one recognized Results file and one "
            "recognized Pre-Market Summary file per delivery date.",
            "",
            "## Column inventory",
            "",
            _markdown_table(audit.column_inventory),
            "",
        ]
    )

    if time_grid_audit is not None and not time_grid_audit.empty:
        grid = time_grid_audit.copy()
        if "excluded" in grid.columns:
            excluded = grid.loc[grid["excluded"].astype(bool)].copy()
        else:
            excluded = pd.DataFrame()
        status_counts = (
            grid["status"].value_counts().rename_axis("status").reset_index(name="dates")
            if "status" in grid.columns
            else pd.DataFrame()
        )
        sections.extend(
            [
                "## Cross-source time-grid note",
                "",
                "The following table is not part of the HEnEx validation itself. It "
                "records the later HEnEx/IPTO alignment decision so that the DST "
                "exception is not lost during downstream analysis.",
                "",
                _markdown_table(status_counts),
                "",
                "Explicit exclusions:",
                "",
                _markdown_table(excluded),
                "",
            ]
        )

    sections.extend(
        [
            "## Reproduction",
            "",
            "```bash",
            "python scripts/build_henex_panel.py",
            "python scripts/generate_day1_report.py",
            "python -m pytest -q",
            "```",
            "",
            "## Day 1 exit condition",
            "",
            (
                "Day 1 is complete when this report has overall status **PASS**, the "
                "test suite passes, and both the report generator and this generated "
                "report are committed."
            ),
            "",
        ]
    )
    return "\n".join(sections)
