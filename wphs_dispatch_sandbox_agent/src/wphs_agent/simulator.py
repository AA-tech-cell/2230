from __future__ import annotations

import pandas as pd

from .models import SystemConstraints


class DispatchSimulator:
    """Combine wind, solar, hydro, PSH, grid import/export, and curtailment."""

    def run(
        self,
        df: pd.DataFrame,
        hydro_mw: pd.Series,
        psh_df: pd.DataFrame,
        constraints: SystemConstraints,
    ) -> pd.DataFrame:
        result = df.copy()
        result["hydro_mw"] = hydro_mw.to_numpy()
        result = pd.concat([result, psh_df], axis=1)

        generation_after_psh = (
            result["wind_mw"]
            + result["solar_mw"]
            + result["hydro_mw"]
            + result["psh_discharge_mw"]
            - result["psh_charge_mw"]
        )
        result["net_balance_before_grid_mw"] = generation_after_psh - result["load_mw"]

        surplus = result["net_balance_before_grid_mw"].clip(lower=0.0)
        deficit = (-result["net_balance_before_grid_mw"]).clip(lower=0.0)

        result["grid_buy_mw"] = deficit.clip(upper=constraints.grid_import_max_mw)
        unserved = deficit - result["grid_buy_mw"]
        result["unserved_load_mw"] = unserved.clip(lower=0.0)

        result["grid_sell_mw"] = surplus.clip(upper=constraints.grid_export_max_mw)
        result["curtailment_mw"] = (surplus - result["grid_sell_mw"]).clip(lower=0.0)

        result["renewable_mw"] = result["wind_mw"] + result["solar_mw"]
        result["local_generation_mw"] = result["wind_mw"] + result["solar_mw"] + result["hydro_mw"] + result["psh_discharge_mw"]
        result["served_by_local_mw"] = (result["load_mw"] - result["grid_buy_mw"]).clip(lower=0.0)
        return result
