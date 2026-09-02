from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error


def regression_metrics(y_true: pd.Series, y_pred: pd.Series) -> dict[str, float]:
    """Standard DAM price-forecast metrics, including stress-period error."""
    mask = y_true.notna() & y_pred.notna()
    truth = y_true[mask].to_numpy(dtype=float)
    pred = y_pred[mask].to_numpy(dtype=float)
    if len(truth) == 0:
        raise ValueError("No valid observations for evaluation")

    abs_error = np.abs(truth - pred)
    high_threshold = np.quantile(truth, 0.90)
    high_mask = truth >= high_threshold
    negative_mask = truth < 0

    metrics = {
        "n": float(len(truth)),
        "mae": float(mean_absolute_error(truth, pred)),
        "rmse": float(mean_squared_error(truth, pred) ** 0.5),
        "median_ae": float(np.median(abs_error)),
        "top_decile_mae": float(np.mean(abs_error[high_mask])),
    }
    metrics["negative_price_mae"] = (
        float(np.mean(abs_error[negative_mask])) if negative_mask.any() else float("nan")
    )
    return metrics


def volume_weighted_absolute_price_error(
    y_true: pd.Series,
    y_pred: pd.Series,
    volume_mwh: pd.Series,
) -> float:
    """Diagnostic error weighted by traded energy.

    Units are EUR. This is *not* trading P&L: it answers how much absolute price
    error occurred where more energy cleared.
    """
    mask = y_true.notna() & y_pred.notna() & volume_mwh.notna()
    if not mask.any():
        raise ValueError("No valid observations for volume-weighted evaluation")
    return float(
        np.sum(
            np.abs(y_true[mask].to_numpy(float) - y_pred[mask].to_numpy(float))
            * volume_mwh[mask].to_numpy(float)
        )
    )


def imbalance_spread_pnl(
    position_error_mwh: pd.Series,
    imbalance_price_eur_mwh: pd.Series,
    dam_price_eur_mwh: pd.Series,
) -> pd.Series:
    """Simplified ex-post imbalance-spread contribution.

    ``position_error_mwh`` uses the producer convention actual minus final
    market position. Positive values are long. The result is

        position_error_mwh * (imbalance_price - DAM_price)

    This isolates the incremental spread contribution relative to valuing the
    same energy at DAM. It is an educational diagnostic, not a complete cash-
    flow ledger; fees, intraday trades, penalties and exact settlement rules
    can add further terms.
    """
    return position_error_mwh * (imbalance_price_eur_mwh - dam_price_eur_mwh)


def absolute_imbalance_exposure(
    position_error_mwh: pd.Series,
    imbalance_price_eur_mwh: pd.Series,
    dam_price_eur_mwh: pd.Series,
) -> pd.Series:
    """Absolute economic severity of an imbalance position, in EUR."""
    return position_error_mwh.abs() * (imbalance_price_eur_mwh - dam_price_eur_mwh).abs()
