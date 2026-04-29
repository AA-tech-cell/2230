from __future__ import annotations

import numpy as np
import pandas as pd

from ..models import AgentStep, ScenarioInfo, SystemConstraints


def _zscore(s: pd.Series) -> pd.Series:
    std = float(s.std(ddof=0))
    if std == 0:
        return s * 0.0
    return (s - float(s.mean())) / std


def _clip_and_match_average(values: np.ndarray, low: float, high: float, target_avg: float, max_iter: int = 50) -> np.ndarray:
    """Clip values and approximately match a target average by additive correction.

    This creates a simple weekly-average coupling effect: hydro can move hourly,
    but its average output remains anchored to the hydrological allocation.
    """
    x = np.clip(values.astype(float), low, high)
    for _ in range(max_iter):
        diff = target_avg - float(x.mean())
        if abs(diff) < 1e-6:
            break
        free = (x > low + 1e-9) & (x < high - 1e-9)
        if not np.any(free):
            break
        x[free] = np.clip(x[free] + diff / max(float(free.mean()), 1e-9), low, high)
    return np.clip(x, low, high)


class HydroStrategyAgent:
    """Generate hourly hydro output with weekly allocation awareness.

    The agent increases hydro output during high-load/high-price periods and
    suppresses hydro output during high-renewable periods to create room for
    wind/solar accommodation.
    """

    def run(
        self,
        df: pd.DataFrame,
        scenario: ScenarioInfo,
        constraints: SystemConstraints,
    ) -> tuple[pd.Series, AgentStep]:
        scenario_key = scenario.name
        ratio = constraints.hydro_target_ratio.get(scenario_key, 0.55)
        target_avg = ratio * constraints.hydro_max_mw
        target_avg = float(np.clip(target_avg, constraints.hydro_min_mw, constraints.hydro_max_mw))

        renewable = df["wind_mw"] + df["solar_mw"]
        load_signal = _zscore(df["load_mw"])
        price_signal = _zscore(df["price"])
        renewable_signal = _zscore(renewable)

        peak_component = constraints.hydro_peak_tracking_weight * (0.65 * load_signal + 0.35 * price_signal)
        renewable_relief_component = constraints.hydro_renewable_relief_weight * renewable_signal

        # The scale controls hourly flexibility around the weekly target.
        modulation_scale = 0.22 * (constraints.hydro_max_mw - constraints.hydro_min_mw)
        raw = target_avg + modulation_scale * (peak_component - renewable_relief_component)
        hydro = _clip_and_match_average(
            raw.to_numpy(),
            constraints.hydro_min_mw,
            constraints.hydro_max_mw,
            target_avg,
        )

        hydro_series = pd.Series(hydro, index=df.index, name="hydro_mw")
        step = AgentStep(
            agent="HydroStrategyAgent",
            decision="生成周尺度约束下的小时级水电出力曲线：高负荷/高电价时抬升水电，高风光时压低水电。",
            evidence={
                "scenario": scenario_key,
                "target_avg_hydro_mw": round(float(target_avg), 3),
                "actual_avg_hydro_mw": round(float(hydro_series.mean()), 3),
                "hydro_min_mw": round(float(hydro_series.min()), 3),
                "hydro_max_mw": round(float(hydro_series.max()), 3),
                "logic": "weekly allocation + hourly peak tracking + renewable accommodation relief",
            },
        )
        return hydro_series, step
