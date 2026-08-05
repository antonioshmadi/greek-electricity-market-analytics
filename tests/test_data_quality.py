from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from greek_power.data_quality import (
    audit_henex_panel,
    render_henex_quality_report,
    scan_henex_raw_files,
)


def _valid_panel(day: date, n_mtu: int = 92) -> pd.DataFrame:
    mtus = list(range(1, n_mtu + 1))
    gas = [40.0 + 0.1 * mtu for mtu in mtus]
    res = [20.0 + 0.05 * mtu for mtu in mtus]
    return pd.DataFrame(
        {
            "delivery_date": [day] * n_mtu,
            "mtu": mtus,
            "delivery_timestamp_local": pd.date_range(
                pd.Timestamp(day), periods=n_mtu, freq="15min"
            ),
            "duration_minutes": [15] * n_mtu,
            "mcp_eur_mwh": [80.0 + mtu for mtu in mtus],
            "buy__load__hv": [100.0] * n_mtu,
            "premarket__production__gas": gas,
            "premarket__production__renewables": res,
            "premarket__production__production": [
                gas_value + res_value for gas_value, res_value in zip(gas, res)
            ],
        }
    )


def _write_raw_pair(root: Path, day: date, version: int = 1) -> None:
    yyyymmdd = day.strftime("%Y%m%d")
    for kind, label in (
        ("results", "Results"),
        ("premarket", "PreMarketSummary"),
    ):
        folder = root / kind
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{yyyymmdd}_EL-DAM_{label}_EN_v{version:02d}.xlsx").write_bytes(
            b"PK"
        )


def test_henex_quality_audit_passes_complete_panel_and_raw_inventory(
    tmp_path: Path,
) -> None:
    day = date(2026, 3, 29)
    panel = _valid_panel(day)
    raw_root = tmp_path / "henex"
    _write_raw_pair(raw_root, day)

    audit = audit_henex_panel(
        panel,
        start=day,
        end=day,
        raw_root=raw_root,
    )

    assert audit.passed
    assert audit.overview["rows"] == 92
    assert audit.daily_count_distribution.to_dict("records") == [
        {"mtu_count": 92, "delivery_dates": 1}
    ]
    assert audit.raw_inventory["files"].tolist() == [1, 1]


def test_henex_quality_audit_fails_duplicate_key() -> None:
    day = date(2026, 3, 29)
    panel = pd.concat([_valid_panel(day), _valid_panel(day).iloc[[0]]], ignore_index=True)

    audit = audit_henex_panel(panel, start=day, end=day)

    row = audit.checks.loc[
        audit.checks["check"] == "Unique (delivery_date, mtu) key"
    ].iloc[0]
    assert row["status"] == "FAIL"


def test_henex_quality_audit_fails_noncontiguous_mtu_sequence() -> None:
    day = date(2026, 3, 29)
    panel = _valid_panel(day).loc[lambda frame: frame["mtu"] != 17].copy()

    audit = audit_henex_panel(panel, start=day, end=day)

    statuses = audit.checks.set_index("check")["status"]
    assert statuses["Allowed 92/96/100-MTU day lengths"] == "FAIL"
    assert statuses["Contiguous MTU numbering from 1"] == "FAIL"


def test_scan_henex_raw_files_reports_versions(tmp_path: Path) -> None:
    day = date(2026, 7, 31)
    _write_raw_pair(tmp_path, day, version=3)

    files, unrecognized = scan_henex_raw_files(tmp_path)

    assert unrecognized == []
    assert files.shape == (2, 4)
    assert sorted(files["kind"].tolist()) == ["premarket", "results"]
    assert files["version"].unique().tolist() == [3]


def test_rendered_report_records_pass_and_dst_day(tmp_path: Path) -> None:
    day = date(2026, 3, 29)
    panel = _valid_panel(day)
    raw_root = tmp_path / "henex"
    _write_raw_pair(raw_root, day)
    audit = audit_henex_panel(
        panel,
        start=day,
        end=day,
        raw_root=raw_root,
    )

    report = render_henex_quality_report(
        audit,
        start=day,
        end=day,
        panel_path="data/interim/henex_panel.parquet",
        raw_root=raw_root,
    )

    assert "# HEnEx Day 1 Data-Quality Report" in report
    assert "**Overall status: PASS.**" in report
    assert "2026-03-29" in report
    assert "Day 1 exit condition" in report
