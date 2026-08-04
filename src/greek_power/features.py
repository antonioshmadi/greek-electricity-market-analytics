from __future__ import annotations

import numpy as np
import pandas as pd


def add_calendar_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    timestamp = pd.to_datetime(result["delivery_timestamp_local"])
    result["hour"] = timestamp.dt.hour
    result["quarter_hour"] = timestamp.dt.minute // 15
    result["weekday"] = timestamp.dt.weekday
    result["is_weekend"] = result["weekday"].ge(5).astype(int)
    result["month"] = timestamp.dt.month
    result["hour_sin"] = np.sin(2 * np.pi * (result["hour"] * 4 + result["quarter_hour"]) / 96)
    result["hour_cos"] = np.cos(2 * np.pi * (result["hour"] * 4 + result["quarter_hour"]) / 96)
    result["week_sin"] = np.sin(2 * np.pi * result["weekday"] / 7)
    result["week_cos"] = np.cos(2 * np.pi * result["weekday"] / 7)
    return result


def add_price_lags(frame: pd.DataFrame) -> pd.DataFrame:
    """Add standard lags after sorting; DST days should be audited separately."""
    result = frame.sort_values("delivery_timestamp_local").copy()
    result["mcp_lag_1d"] = result["mcp_eur_mwh"].shift(96)
    result["mcp_lag_7d"] = result["mcp_eur_mwh"].shift(96 * 7)
    result["mcp_roll_7d_median"] = (
        result["mcp_eur_mwh"].shift(96).rolling(96 * 7, min_periods=96 * 3).median()
    )
    return result
