from __future__ import annotations

import pandas as pd

from ..models import AgentStep, SystemConstraints


class PSHOperationAgent:
    """Rule-based pumped-storage operation agent.

    Dispatch principle:
      - If there is surplus renewable/hydro output, pump water first.
      - If system has deficit and price is high, generate electricity.
      - Maintain PSH energy within bounds.
    """

    def run(
        self,
        df: pd.DataFrame,
        hydro_mw: pd.Series,
        constraints: SystemConstraints,
    ) -> tuple[pd.DataFrame, AgentStep]:
        price_low = float(df["price"].quantile(constraints.low_price_quantile))
        price_high = float(df["price"].quantile(constraints.high_price_quantile))
        residual_series = df["load_mw"] - (df["wind_mw"] + df["solar_mw"] + hydro_mw)

        soc = float(constraints.psh_energy_initial_mwh)
        rows = []
        charge_hours = 0
        discharge_hours = 0
        standby_hours = 0
        surplus_charge_mwh = 0.0
        price_discharge_mwh = 0.0

        for i, row in df.iterrows():
            residual = float(residual_series.loc[i])
            price = float(row["price"])
            charge_mw = 0.0
            discharge_mw = 0.0
            mode = "standby"

            # residual < 0 means generation exceeds load before PSH.
            renewable_surplus = max(0.0, -residual)
            available_charge_room_mwh = max(0.0, constraints.psh_energy_max_mwh - soc)
            max_charge_by_energy = available_charge_room_mwh / constraints.psh_charge_efficiency

            available_discharge_energy_mwh = max(0.0, soc - constraints.psh_energy_min_mwh)
            max_discharge_by_energy = available_discharge_energy_mwh * constraints.psh_discharge_efficiency

            if renewable_surplus > 1e-9:
                charge_mw = min(
                    constraints.psh_power_max_mw,
                    renewable_surplus,
                    max_charge_by_energy,
                )
                if charge_mw > 1e-9:
                    soc += charge_mw * constraints.psh_charge_efficiency
                    mode = "pump_by_surplus"
                    charge_hours += 1
                    surplus_charge_mwh += charge_mw

            elif residual > 1e-9 and (price >= price_high or residual >= constraints.psh_power_max_mw * 0.65):
                discharge_mw = min(
                    constraints.psh_power_max_mw,
                    residual,
                    max_discharge_by_energy,
                )
                if discharge_mw > 1e-9:
                    soc -= discharge_mw / constraints.psh_discharge_efficiency
                    mode = "generate_for_peak"
                    discharge_hours += 1
                    price_discharge_mwh += discharge_mw

            elif constraints.allow_grid_charging and price <= price_low:
                charge_mw = min(
                    constraints.max_grid_charging_mw,
                    constraints.psh_power_max_mw,
                    max_charge_by_energy,
                )
                if charge_mw > 1e-9:
                    soc += charge_mw * constraints.psh_charge_efficiency
                    mode = "pump_by_low_price_grid"
                    charge_hours += 1

            if mode == "standby":
                standby_hours += 1

            rows.append({
                "psh_charge_mw": charge_mw,
                "psh_discharge_mw": discharge_mw,
                "psh_energy_mwh": soc,
                "psh_mode": mode,
                "pre_psh_residual_mw": residual,
            })

        result = pd.DataFrame(rows, index=df.index)
        step = AgentStep(
            agent="PSHOperationAgent",
            decision="根据供需缺口、电价分位数和库能状态生成抽蓄充放电计划。",
            evidence={
                "low_price_threshold": round(price_low, 4),
                "high_price_threshold": round(price_high, 4),
                "charge_hours": charge_hours,
                "discharge_hours": discharge_hours,
                "standby_hours": standby_hours,
                "total_charge_mwh": round(float(result["psh_charge_mw"].sum()), 3),
                "total_discharge_mwh": round(float(result["psh_discharge_mw"].sum()), 3),
                "surplus_charge_mwh": round(float(surplus_charge_mwh), 3),
                "peak_discharge_mwh": round(float(price_discharge_mwh), 3),
                "final_psh_energy_mwh": round(float(result["psh_energy_mwh"].iloc[-1]), 3),
            },
        )
        return result, step
