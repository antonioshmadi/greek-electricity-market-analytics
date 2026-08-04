from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error


def regression_metrics(y_true: pd.Series, y_pred: pd.Series) -> dict[str, float]:
    mask = y_true.notna() & y_pred.notna()
    truth = y_true[mask].to_numpy(dtype=float)
    pred = y_pred[mask].to_numpy(dtype=float)
    if len(truth) == 0:
        raise ValueError("No valid observations for evaluation")
    abs_error = np.abs(truth - pred)
    high_threshold = np.quantile(truth, 0.90)
    high_mask = truth >= high_threshold
    return {
        "n": float(len(truth)),
        "mae": float(mean_absolute_error(truth, pred)),
        "rmse": float(mean_squared_error(truth, pred) ** 0.5),
        "median_ae": float(np.median(abs_error)),
        "top_decile_mae": float(np.mean(abs_error[high_mask])),
    }
