from __future__ import annotations

from pathlib import Path

import pandas as pd

from greek_power.data.henex import (
    build_results_panel,
    fill_premarket_structural_zeros,
    parse_premarket_summary,
    parse_results,
)


def main() -> None:
    root = Path("data/raw/henex")
    results_files = sorted((root / "results").glob("*.xlsx"))
    premarket_files = sorted((root / "premarket").glob("*.xlsx"))
    if not results_files or not premarket_files:
        raise SystemExit("Download both Results and Pre-Market files first")

    results_long = pd.concat([parse_results(path) for path in results_files], ignore_index=True)
    results_panel = build_results_panel(results_long)
    premarket_panel = pd.concat(
        [parse_premarket_summary(path) for path in premarket_files], ignore_index=True
    )
    premarket_panel = fill_premarket_structural_zeros(premarket_panel)
    panel = results_panel.merge(
        premarket_panel,
        on=["delivery_date", "mtu"],
        how="left",
        validate="one_to_one",
    ).sort_values(["delivery_date", "mtu"])

    output = Path("data/interim/henex_panel.parquet")
    output.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(output, index=False)
    print(f"Wrote {len(panel):,} MTUs to {output}")


if __name__ == "__main__":
    main()
