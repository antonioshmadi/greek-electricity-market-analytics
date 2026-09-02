import pandas as pd

from greek_power.evaluation import absolute_imbalance_exposure, imbalance_spread_pnl


def test_imbalance_spread_pnl_signs():
    position = pd.Series([20.0, -20.0])
    imbalance = pd.Series([140.0, 140.0])
    dam = pd.Series([100.0, 100.0])
    pnl = imbalance_spread_pnl(position, imbalance, dam)
    assert pnl.tolist() == [800.0, -800.0]


def test_absolute_exposure():
    position = pd.Series([20.0])
    imbalance = pd.Series([500.0])
    dam = pd.Series([100.0])
    exposure = absolute_imbalance_exposure(position, imbalance, dam)
    assert exposure.iloc[0] == 8000.0
