from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from greek_power.evaluation import regression_metrics
from greek_power.features import (
    add_calendar_features,
    add_expanding_hour_of_week_median,
    add_price_lags,
    select_safe_model_features,
)
from greek_power.models import make_hist_gradient_boosting, make_ridge
from greek_power.splits import fixed_2026_split

TARGET = "mcp_eur_mwh"
def safe_feature_columns(frame: pd.DataFrame) -> list[str]:
    """Backward-compatible wrapper around the explicit feature contract."""
    return select_safe_model_features(frame, target=TARGET)


def prepare(frame: pd.DataFrame) -> pd.DataFrame:
    result = add_calendar_features(frame)
    result = add_price_lags(result)
    result = add_expanding_hour_of_week_median(result)
    return result


def evaluate_prediction(name: str, frame: pd.DataFrame, pred: pd.Series) -> dict[str, float | str]:
    row: dict[str, float | str] = {"model": name}
    row.update(regression_metrics(frame[TARGET], pred))
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description="Leakage-aware interview backtest")
    parser.add_argument("--input", required=True, help="Processed 15-minute market panel (.csv or .parquet)")
    parser.add_argument("--output-dir", default="reports/interview_results")
    args = parser.parse_args()

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)

    input_path = Path(args.input)
    if input_path.suffix.lower() in {".parquet", ".pq"}:
        frame = pd.read_parquet(input_path)
    else:
        frame = pd.read_csv(input_path)
    frame = prepare(frame)
    splits = fixed_2026_split(frame)

    feature_cols = safe_feature_columns(frame)
    if not feature_cols:
        raise RuntimeError("No safe features found; inspect the processed panel schema")

    rows: list[dict[str, float | str]] = []
    val = splits["validation"]

    for baseline_col, label in [
        ("mcp_lag_1d", "D-1 same timestamp"),
        ("mcp_lag_7d", "D-7 same timestamp"),
        ("mcp_how_median", "Expanding hour-of-week median"),
    ]:
        if baseline_col in val:
            rows.append(evaluate_prediction(label, val, val[baseline_col]))

    train = splits["train"].dropna(subset=[TARGET])
    validation = splits["validation"].dropna(subset=[TARGET])

    models = {
        "Ridge": make_ridge(),
        "HistGradientBoosting": make_hist_gradient_boosting(),
    }
    validation_predictions: dict[str, pd.Series] = {}
    for name, model in models.items():
        model.fit(train[feature_cols], train[TARGET])
        pred = pd.Series(model.predict(validation[feature_cols]), index=validation.index)
        validation_predictions[name] = pred
        rows.append(evaluate_prediction(name, validation, pred))

    metrics = pd.DataFrame(rows).sort_values("mae")
    metrics.to_csv(output / "validation_metrics.csv", index=False)
    (output / "feature_columns.txt").write_text("\n".join(feature_cols) + "\n")

    # Refit the two statistical models on train + validation and evaluate July once.
    train_val = pd.concat([splits["train"], splits["validation"]]).dropna(subset=[TARGET])
    test = splits["test"].dropna(subset=[TARGET])
    test_rows: list[dict[str, float | str]] = []
    predictions = test[["delivery_timestamp_local", TARGET]].copy()

    for name, model in models.items():
        model.fit(train_val[feature_cols], train_val[TARGET])
        pred = pd.Series(model.predict(test[feature_cols]), index=test.index)
        predictions[name] = pred
        test_rows.append(evaluate_prediction(name, test, pred))

    for baseline_col, label in [
        ("mcp_lag_1d", "D-1 same timestamp"),
        ("mcp_lag_7d", "D-7 same timestamp"),
        ("mcp_how_median", "Expanding hour-of-week median"),
    ]:
        if baseline_col in test:
            test_rows.append(evaluate_prediction(label, test, test[baseline_col]))
            predictions[label] = test[baseline_col]

    test_metrics = pd.DataFrame(test_rows).sort_values("mae")
    test_metrics.to_csv(output / "july_test_metrics.csv", index=False)
    predictions.to_csv(output / "july_predictions.csv", index=False)

    baseline_names = {
        "D-1 same timestamp",
        "D-7 same timestamp",
        "Expanding hour-of-week median",
    }
    model_names = {"Ridge", "HistGradientBoosting"}
    best_baseline = test_metrics[test_metrics["model"].isin(baseline_names)].sort_values("mae").iloc[0]
    best_model_row = test_metrics[test_metrics["model"].isin(model_names)].sort_values("mae").iloc[0]
    relative_mae_change = (
        100.0 * (best_model_row["mae"] / best_baseline["mae"] - 1.0)
    )

    if relative_mae_change <= 0:
        comparison_sentence = (
            f"The fitted model improves average July MAE over the best persistence "
            f"baseline by **{-relative_mae_change:.1f}%**."
        )
    else:
        comparison_sentence = (
            f"The fitted model is **{relative_mae_change:.1f}% worse than the best "
            f"persistence baseline on average July MAE**, so the project does not "
            f"claim an overall forecasting improvement over persistence."
        )

    summary = f"""# July held-out test summary

Best persistence baseline: **{best_baseline['model']}**, MAE **{best_baseline['mae']:.3f} EUR/MWh**.

Among the fitted candidate models, **{best_model_row['model']}** has the lowest July MAE, at **{best_model_row['mae']:.3f} EUR/MWh**.

{comparison_sentence}

The fitted model has July RMSE **{best_model_row['rmse']:.3f} EUR/MWh**, versus **{best_baseline['rmse']:.3f} EUR/MWh** for the best persistence baseline.

Its MAE in the highest realised price decile is **{best_model_row['top_decile_mae']:.3f} EUR/MWh**, versus **{best_baseline['top_decile_mae']:.3f} EUR/MWh** for the best persistence baseline.

These are forecast-error diagnostics, not trading P&L.

"""

    (output / "summary.md").write_text(summary)

    best_name = str(best_model_row["model"])
    if best_name in predictions:
        err = (predictions[TARGET] - predictions[best_name]).abs()
        top = predictions.loc[err.nlargest(10).index].copy()
        top["absolute_error_eur_mwh"] = err.loc[top.index]
        top.sort_values("absolute_error_eur_mwh", ascending=False).to_csv(
            output / "top_10_test_errors.csv", index=False
        )

    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = test_metrics.sort_values("mae")
    ax.barh(bars["model"], bars["mae"])
    ax.set_xlabel("MAE (EUR/MWh)")
    ax.set_title("July held-out test: model comparison")
    fig.tight_layout()
    fig.savefig(output / "july_model_comparison.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5))
    plot_frame = predictions.head(96 * 3)
    ax.plot(pd.to_datetime(plot_frame["delivery_timestamp_local"]), plot_frame[TARGET], label="Actual DAM")
    best_model = test_metrics.iloc[0]["model"]
    if best_model in plot_frame.columns:
        ax.plot(pd.to_datetime(plot_frame["delivery_timestamp_local"]), plot_frame[best_model], label=str(best_model))
    ax.set_title("First three July days: actual vs best test forecast")
    ax.set_ylabel("EUR/MWh")
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(output / "july_actual_vs_forecast.png", dpi=180)
    plt.close(fig)

    print("Safe features:", feature_cols)
    print("\nValidation metrics\n", metrics.to_string(index=False))
    print("\nJuly held-out test metrics\n", test_metrics.to_string(index=False))


if __name__ == "__main__":
    main()
