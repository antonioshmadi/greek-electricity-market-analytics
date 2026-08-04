from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

from greek_power.data.ip_to import parse_isp1_day_ahead_forecast


def _write_forecast(
    path: Path,
    *,
    n_mtu: int = 96,
    missing_mtu: int | None = None,
    spacer_after_mtu: int | None = None,
) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Sheet1"
    start_column = 6  # deliberately do not rely on a fixed HEnEx-style layout
    for mtu in range(1, n_mtu + 1):
        spacer = 1 if spacer_after_mtu is not None and mtu > spacer_after_mtu else 0
        column = start_column + mtu - 1 + spacer
        worksheet.cell(1, column, str(mtu))
        value = None if mtu == missing_mtu else 5000.0 + mtu
        worksheet.cell(2, column, value)
    worksheet.cell(2, 1, "Load Forecast")
    worksheet.cell(2, 4, datetime(2026, 7, 31))
    workbook.save(path)


def test_parse_isp1_forecast_accepts_horizontal_96_mtu_workbook(tmp_path: Path) -> None:
    path = tmp_path / "20260731_ISP1DayAheadLoadForecast_01.xlsx"
    _write_forecast(path)

    frame = parse_isp1_day_ahead_forecast(path)

    assert frame.shape == (96, 6)
    assert frame["delivery_date"].nunique() == 1
    assert str(frame.loc[0, "delivery_date"]) == "2026-07-31"
    assert frame["mtu"].tolist() == list(range(1, 97))
    assert frame["forecast_type"].unique().tolist() == ["load"]
    assert frame["forecast_version"].unique().tolist() == [1]
    assert frame.loc[0, "forecast_value"] == pytest.approx(5001.0)
    assert frame.loc[95, "forecast_value"] == pytest.approx(5096.0)


def test_parse_isp1_forecast_accepts_blank_spacer_inside_mtu_block(
    tmp_path: Path,
) -> None:
    path = tmp_path / "20260731_ISP1DayAheadLoadForecast_01.xlsx"
    _write_forecast(path, spacer_after_mtu=28)

    frame = parse_isp1_day_ahead_forecast(path)

    assert frame.shape == (96, 6)
    assert frame["mtu"].tolist() == list(range(1, 97))
    assert frame.loc[27, "forecast_value"] == pytest.approx(5028.0)
    assert frame.loc[28, "forecast_value"] == pytest.approx(5029.0)


@pytest.mark.parametrize("n_mtu", [92, 100])
def test_parse_isp1_forecast_accepts_dst_lengths(tmp_path: Path, n_mtu: int) -> None:
    path = tmp_path / "20260731_ISP1DayAheadRESForecast_01.xlsx"
    _write_forecast(path, n_mtu=n_mtu)

    frame = parse_isp1_day_ahead_forecast(path)

    assert len(frame) == n_mtu
    assert frame["mtu"].iloc[-1] == n_mtu
    assert frame["forecast_type"].unique().tolist() == ["res"]


def test_parse_isp1_forecast_rejects_missing_value(tmp_path: Path) -> None:
    path = tmp_path / "20260731_ISP1DayAheadLoadForecast_01.xlsx"
    _write_forecast(path, missing_mtu=17)

    with pytest.raises(ValueError, match="forecast data row"):
        parse_isp1_day_ahead_forecast(path)


def test_parse_isp1_forecast_rejects_filename_date_mismatch(tmp_path: Path) -> None:
    path = tmp_path / "20260730_ISP1DayAheadLoadForecast_01.xlsx"
    _write_forecast(path)

    with pytest.raises(ValueError, match="does not match filename date"):
        parse_isp1_day_ahead_forecast(path)


def test_select_isp1_metadata_keeps_requested_version(monkeypatch) -> None:
    from datetime import date

    from greek_power.data import ip_to

    items = {
        "ISP1DayAheadLoadForecast": [
            {
                "file_path": "https://example/20260731_ISP1DayAheadLoadForecast_02.xlsx",
                "file_description": "load v2",
                "file_published": "30.07.2026 13:25",
            },
            {
                "file_path": "https://example/20260731_ISP1DayAheadLoadForecast_01.xlsx",
                "file_description": "load v1",
                "file_published": "30.07.2026 09:25",
            },
        ],
        "ISP1DayAheadRESForecast": [
            {
                "file_path": "https://example/20260731_ISP1DayAheadRESForecast_01.xlsx",
                "file_description": "res v1",
                "file_published": "30.07.2026 09:20",
            }
        ],
    }

    monkeypatch.setattr(
        ip_to,
        "list_operation_market_files",
        lambda start, end, file_type, session=None: items[file_type],
    )

    records, failures = ip_to.select_isp1_forecast_metadata(
        date(2026, 7, 31), date(2026, 7, 31), version=1
    )

    assert failures == []
    assert [(r["forecast_type"], r["forecast_version"]) for r in records] == [
        ("load", 1),
        ("res", 1),
    ]
    assert records[0]["published_at"].isoformat(timespec="minutes") == "2026-07-30T09:25"


def test_select_isp1_metadata_reports_missing_type(monkeypatch) -> None:
    from datetime import date

    from greek_power.data import ip_to

    monkeypatch.setattr(
        ip_to,
        "list_operation_market_files",
        lambda start, end, file_type, session=None: [],
    )

    records, failures = ip_to.select_isp1_forecast_metadata(
        date(2026, 7, 31), date(2026, 7, 31), version=1
    )

    assert records == []
    assert failures == [
        (date(2026, 7, 31), "load", "missing v1 metadata"),
        (date(2026, 7, 31), "res", "missing v1 metadata"),
    ]


def test_build_isp1_forecast_panel_pivots_load_and_res() -> None:
    import pandas as pd

    from greek_power.data.ip_to import build_isp1_forecast_panel

    day = datetime(2026, 7, 31).date()
    load = pd.DataFrame(
        {
            "delivery_date": [day, day],
            "mtu": [1, 2],
            "forecast_type": ["load", "load"],
            "forecast_version": [1, 1],
            "forecast_value": [6000.0, 5900.0],
            "source_file": ["load.xlsx", "load.xlsx"],
        }
    )
    res = pd.DataFrame(
        {
            "delivery_date": [day, day],
            "mtu": [1, 2],
            "forecast_type": ["res", "res"],
            "forecast_version": [1, 1],
            "forecast_value": [3000.0, 3100.0],
            "source_file": ["res.xlsx", "res.xlsx"],
        }
    )

    panel = build_isp1_forecast_panel([load, res])

    assert panel.shape == (2, 8)
    assert panel["ipto_load_forecast_value"].tolist() == [6000.0, 5900.0]
    assert panel["ipto_res_forecast_value"].tolist() == [3000.0, 3100.0]
    assert panel["ipto_load_forecast_version"].tolist() == [1, 1]
    assert panel["ipto_res_source_file"].tolist() == ["res.xlsx", "res.xlsx"]


def test_build_isp1_forecast_panel_rejects_mismatched_mtu_grids() -> None:
    import pandas as pd

    from greek_power.data.ip_to import build_isp1_forecast_panel

    day = datetime(2026, 7, 31).date()
    common = {
        "delivery_date": [day],
        "forecast_version": [1],
    }
    load = pd.DataFrame(
        {
            **common,
            "mtu": [1],
            "forecast_type": ["load"],
            "forecast_value": [6000.0],
            "source_file": ["load.xlsx"],
        }
    )
    res = pd.DataFrame(
        {
            **common,
            "mtu": [2],
            "forecast_type": ["res"],
            "forecast_value": [3000.0],
            "source_file": ["res.xlsx"],
        }
    )

    with pytest.raises(ValueError, match="grids do not match"):
        build_isp1_forecast_panel([load, res])
