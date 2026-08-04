from datetime import date

import pandas as pd
import pytest

from greek_power.data.market_panel import merge_henex_ipto_panels


def _panel(day: date, mtus: list[int], prefix: str) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "delivery_date": [day] * len(mtus),
            "mtu": mtus,
            f"{prefix}_value": [float(mtu) for mtu in mtus],
        }
    )


def test_merge_rejects_unresolved_time_grid_mismatch() -> None:
    day = date(2026, 3, 29)
    henex = _panel(day, list(range(1, 93)), "henex")
    ipto = _panel(day, list(range(1, 97)), "ipto")

    with pytest.raises(ValueError, match="Unresolved HEnEx/IPTO time-grid"):
        merge_henex_ipto_panels(henex, ipto)


def test_merge_records_explicit_mismatch_exclusion() -> None:
    normal = date(2026, 3, 28)
    mismatch = date(2026, 3, 29)
    henex = pd.concat(
        [
            _panel(normal, [1, 2], "henex"),
            _panel(mismatch, [1], "henex"),
        ],
        ignore_index=True,
    )
    ipto = pd.concat(
        [
            _panel(normal, [1, 2], "ipto"),
            _panel(mismatch, [1, 2], "ipto"),
        ],
        ignore_index=True,
    )

    merged, audit = merge_henex_ipto_panels(
        henex,
        ipto,
        excluded_dates=[mismatch],
    )

    assert merged.shape == (2, 4)
    assert merged["delivery_date"].unique().tolist() == [normal]
    row = audit.loc[audit["delivery_date"] == mismatch].iloc[0]
    assert row["henex_mtu_count"] == 1
    assert row["ipto_mtu_count"] == 2
    assert bool(row["excluded"])
    assert row["status"] == "excluded_mismatch"


def test_merge_rejects_exclusion_of_matching_date() -> None:
    day = date(2026, 7, 31)
    henex = _panel(day, [1, 2], "henex")
    ipto = _panel(day, [1, 2], "ipto")

    with pytest.raises(ValueError, match="not time-grid mismatches"):
        merge_henex_ipto_panels(henex, ipto, excluded_dates=[day])
