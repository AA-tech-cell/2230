from __future__ import annotations

import pandas as pd

from ..models import AgentStep, ScenarioInfo


class ScenarioRecognitionAgent:
    """Identify hydrological regime from inflow_index.

    Rule:
      mean inflow < 0.40  -> low-water period
      0.40 to 0.67        -> flat/normal-water period
      > 0.67              -> high-water period
    """

    def run(self, df: pd.DataFrame) -> tuple[ScenarioInfo, AgentStep]:
        mean_inflow = float(df["inflow_index"].mean())
        if mean_inflow < 0.40:
            name = "low"
            reason = "平均来水指标低于 0.40，系统处于低水期，水电资源应以保守利用为主。"
            confidence = min(1.0, (0.40 - mean_inflow) / 0.40 + 0.55)
        elif mean_inflow <= 0.67:
            name = "flat"
            reason = "平均来水指标位于 0.40–0.67 之间，系统处于平水期，水电可承担适度调节。"
            confidence = 0.72
        else:
            name = "high"
            reason = "平均来水指标高于 0.67，系统处于高水期，水电具备更强的出力与调节空间。"
            confidence = min(1.0, (mean_inflow - 0.67) / 0.33 + 0.55)

        scenario = ScenarioInfo(
            name=name,
            mean_inflow_index=mean_inflow,
            confidence=float(max(0.0, min(1.0, confidence))),
            reason=reason,
        )
        step = AgentStep(
            agent="ScenarioRecognitionAgent",
            decision=f"识别为 {self._cn_name(name)}。",
            evidence={
                "mean_inflow_index": round(mean_inflow, 4),
                "confidence": round(scenario.confidence, 4),
                "reason": reason,
            },
        )
        return scenario, step

    @staticmethod
    def _cn_name(name: str) -> str:
        return {"low": "低水期", "flat": "平水期", "high": "高水期"}.get(name, name)
