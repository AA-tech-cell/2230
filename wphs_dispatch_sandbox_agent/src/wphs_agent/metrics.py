from __future__ import annotations

import math
from typing import Dict

import pandas as pd


def compute_metrics(df: pd.DataFrame) -> Dict[str, float]:
    """Compute dispatch metrics for the sandbox simulation."""
    rmse = math.sqrt(float(((df["net_balance_before_grid_mw"]) ** 2).mean()))
    total_load = float(df["load_mw"].sum())
    renewable_available = float((df["wind_mw"] + df["solar_mw"]).sum())
    curtailment = float(df["curtailment_mw"].sum())
    curtailment_rate = curtailment / renewable_available if renewable_available > 0 else 0.0
    total_grid_buy = float(df["grid_buy_mw"].sum())
    total_grid_sell = float(df["grid_sell_mw"].sum())

    local_supply_to_load = (df["load_mw"] - df["grid_buy_mw"]).clip(lower=0.0)
    local_energy_value = float((local_supply_to_load * df["price"]).sum())
    export_revenue = float((df["grid_sell_mw"] * df["price"]).sum())
    import_cost = float((df["grid_buy_mw"] * df["price"]).sum())
    net_revenue = local_energy_value + export_revenue - import_cost

    psh_charge = float(df["psh_charge_mw"].sum())
    psh_discharge = float(df["psh_discharge_mw"].sum())

    return {
        "hours": float(len(df)),
        "total_load_mwh": total_load,
        "renewable_available_mwh": renewable_available,
        "hydro_generation_mwh": float(df["hydro_mw"].sum()),
        "psh_pumping_consumption_mwh": psh_charge,
        "psh_generation_mwh": psh_discharge,
        "grid_purchase_mwh": total_grid_buy,
        "grid_sale_mwh": total_grid_sell,
        "curtailment_mwh": curtailment,
        "curtailment_rate": curtailment_rate,
        "load_tracking_rmse_mw": rmse,
        "net_revenue_index": net_revenue,
        "final_psh_energy_mwh": float(df["psh_energy_mwh"].iloc[-1]),
    }
