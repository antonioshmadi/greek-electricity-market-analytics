import pandas as pd

from greek_power.features import select_safe_model_features


def test_feature_contract_excludes_ex_post_fields_even_if_name_contains_forecast():
    frame = pd.DataFrame(
        {
            "mcp_eur_mwh": [100.0],
            "load_forecast_mw": [5000.0],
            "res_forecast_mw": [1800.0],
            "premarket_net_imports_mw": [100.0],
            "load_forecast_error_mw": [200.0],
            "actual_load_mw": [5200.0],
            "scada_res_mw": [1700.0],
            "imbalance_price_eur_mwh": [140.0],
            "balancing_energy_mwh": [50.0],
            "settlement_outcome_eur": [1000.0],
        }
    )

    features = select_safe_model_features(frame)

    assert "load_forecast_mw" in features
    assert "res_forecast_mw" in features
    assert "premarket_net_imports_mw" in features
    assert "load_forecast_error_mw" not in features
    assert "actual_load_mw" not in features
    assert "scada_res_mw" not in features
    assert "imbalance_price_eur_mwh" not in features
    assert "balancing_energy_mwh" not in features
    assert "settlement_outcome_eur" not in features
