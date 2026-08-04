from __future__ import annotations

import pandas as pd
import pytest

from greek_power.data.henex import build_results_panel, fill_premarket_structural_zeros


def test_results_panel_rejects_no_price_ambiguity() -> None:
    frame = pd.DataFrame(
        {
            "delivery_date": [pd.Timestamp("2026-01-01").date()] * 2,
            "mtu": [1, 1],
            "delivery_timestamp_local": [pd.Timestamp("2026-01-01")] * 2,
            "duration_minutes": [15, 15],
            "mcp_eur_mwh": [100.0, 100.0],
            "side": ["Buy", "Sell"],
            "asset": ["LOAD", "SUPPLY"],
            "classification": ["HV", "RES"],
            "traded_mw": [10.0, 8.0],
        }
    )
    panel = build_results_panel(frame)
    assert len(panel) == 1
    assert panel.loc[0, "mcp_eur_mwh"] == pytest.approx(100.0)


def test_structural_premarket_blanks_are_filled_only_after_reconciliation() -> None:
    frame = pd.DataFrame(
        {
            "delivery_date": [pd.Timestamp("2026-07-29").date()] * 2,
            "mtu": [1, 2],
            "premarket__production__gas": [28.0, 30.0],
            "premarket__production__hydro": [float("nan"), 5.0],
            "premarket__production__renewables": [71.05, 65.0],
            "premarket__production__production": [99.05, 100.0],
        }
    )

    cleaned = fill_premarket_structural_zeros(frame)

    assert cleaned.loc[0, "premarket__production__hydro"] == pytest.approx(0.0)
    assert cleaned.loc[1, "premarket__production__hydro"] == pytest.approx(5.0)


def test_structural_zero_cleaning_rejects_accounting_mismatch() -> None:
    frame = pd.DataFrame(
        {
            "delivery_date": [pd.Timestamp("2026-07-29").date()],
            "mtu": [1],
            "premarket__imports__al_gr": [40.0],
            "premarket__imports__tr_gr": [float("nan")],
            "premarket__imports__total_imports": [55.0],
        }
    )

    with pytest.raises(ValueError, match="do not reconcile"):
        fill_premarket_structural_zeros(frame)
