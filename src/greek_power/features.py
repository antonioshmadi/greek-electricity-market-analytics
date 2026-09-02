from __future__ import annotations

import numpy as np
import pandas as pd


CORE_MODEL_FEATURES = [
    "hour_sin",
    "hour_cos",
    "week_sin",
    "week_cos",
    "is_weekend",
    "month",
    "mcp_lag_1d",
    "mcp_lag_7d",
    "mcp_how_median",
]

SAFE_NAME_HINTS = ("forecast", "nomination", "premarket", "pre_market")
UNSAFE_NAME_HINTS = (
    "actual",
    "scada",
    "imbalance",
    "balancing",
    "real_time",
    "realtime",
    "realized",
    "realised",
    "error",
    "deviation",
    "settlement",
    "cleared",
    "outcome",
    "version",
)


def select_safe_model_features(
    frame: pd.DataFrame,
    *,
    target: str = "mcp_eur_mwh",
) -> list[str]:
    """Select numeric features using a conservative name-based information contract.

    The function is intentionally stricter than simply selecting every column
    containing ``forecast``. Ex-post fields such as ``load_forecast_error`` or
    settlement/balancing outcomes must never enter a day-ahead model even though
    their names may also contain apparently admissible words.

    A production pipeline should ultimately replace this heuristic with explicit
    schema metadata containing publication/availability timestamps for each field.
    """
    features = [c for c in CORE_MODEL_FEATURES if c in frame.columns]
    numeric = set(frame.select_dtypes(include="number").columns)

    for col in frame.columns:
        if col not in numeric or col == target or col in features:
            continue
        low = col.lower()
        if any(hint in low for hint in UNSAFE_NAME_HINTS):
            continue
        if any(hint in low for hint in SAFE_NAME_HINTS):
            features.append(col)

    return features


def add_calendar_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Add deterministic calendar features from local delivery timestamps."""
    result = frame.copy()
    timestamp = pd.to_datetime(result["delivery_timestamp_local"])

    result["hour"] = timestamp.dt.hour
    result["quarter_hour"] = timestamp.dt.minute // 15
    result["weekday"] = timestamp.dt.weekday
    result["is_weekend"] = result["weekday"].ge(5).astype(int)
    result["month"] = timestamp.dt.month

    slot = result["hour"] * 4 + result["quarter_hour"]
    result["hour_sin"] = np.sin(2 * np.pi * slot / 96)
    result["hour_cos"] = np.cos(2 * np.pi * slot / 96)
    result["week_sin"] = np.sin(2 * np.pi * result["weekday"] / 7)
    result["week_cos"] = np.cos(2 * np.pi * result["weekday"] / 7)
    return result


def _calendar_lag(
    frame: pd.DataFrame,
    *,
    value_col: str,
    days: int,
    timestamp_col: str = "delivery_timestamp_local",
) -> pd.Series:
    """Return a calendar-day lag matched by timestamp, not by row offset.

    This matters around daylight-saving transitions. A row-based ``shift(96)``
    assumes every local day contains 96 quarter-hours; the Greek market has
    92- and 100-MTU DST days. Calendar matching instead asks for the value at
    the same local delivery timestamp ``days`` calendar days earlier. Missing
    wall-clock intervals remain missing rather than being silently misaligned.
    """
    if value_col not in frame or timestamp_col not in frame:
        raise KeyError(f"Expected columns {timestamp_col!r} and {value_col!r}")

    temp = frame[[timestamp_col, value_col]].copy()
    temp["__ts"] = pd.to_datetime(temp[timestamp_col])
    if temp["__ts"].duplicated().any():
        raise ValueError(f"{timestamp_col} must be unique before lag matching")

    lookup = temp.set_index("__ts")[value_col]
    query = temp["__ts"] - pd.DateOffset(days=days)
    return query.map(lookup).set_axis(frame.index)


def add_price_lags(frame: pd.DataFrame) -> pd.DataFrame:
    """Add leakage-safe calendar lags for the DAM clearing price.

    The D-1 and D-7 features are timestamp-based. This replaces the previous
    ``shift(96)`` implementation, which can misalign observations around DST.
    """
    result = frame.sort_values("delivery_timestamp_local").copy()
    result["mcp_lag_1d"] = _calendar_lag(result, value_col="mcp_eur_mwh", days=1)
    result["mcp_lag_7d"] = _calendar_lag(result, value_col="mcp_eur_mwh", days=7)

    # Backward-compatible rolling-median feature, now using elapsed calendar
    # time rather than a fixed number of rows.
    temp = result[["delivery_timestamp_local", "mcp_lag_1d"]].copy()
    temp["__ts"] = pd.to_datetime(temp["delivery_timestamp_local"])
    rolling = (
        temp.set_index("__ts")["mcp_lag_1d"]
        .rolling("7D", min_periods=96 * 3)
        .median()
    )
    result["mcp_roll_7d_median"] = rolling.to_numpy()
    return result


def add_expanding_hour_of_week_median(frame: pd.DataFrame) -> pd.DataFrame:
    """Add a strictly backward-looking hour-of-week median baseline feature."""
    result = add_calendar_features(frame)
    result = result.sort_values("delivery_timestamp_local").copy()
    key_cols = ["weekday", "hour", "quarter_hour"]
    result["mcp_how_median"] = (
        result.groupby(key_cols, sort=False)["mcp_eur_mwh"]
        .transform(lambda s: s.shift(1).expanding(min_periods=3).median())
    )
    return result
