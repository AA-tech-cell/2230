from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class SystemConstraints:
    hydro_min_mw: float = 800.0
    hydro_max_mw: float = 5800.0
    hydro_target_ratio: Dict[str, float] = field(default_factory=lambda: {
        "low": 0.38,
        "flat": 0.55,
        "high": 0.72,
    })
    hydro_peak_tracking_weight: float = 0.45
    hydro_renewable_relief_weight: float = 0.35

    psh_power_max_mw: float = 1600.0
    psh_energy_capacity_mwh: float = 8500.0
    psh_energy_initial_mwh: float = 4200.0
    psh_energy_min_mwh: float = 600.0
    psh_charge_efficiency: float = 0.88
    psh_discharge_efficiency: float = 0.90

    grid_export_max_mw: float = 1800.0
    grid_import_max_mw: float = 5000.0

    low_price_quantile: float = 0.30
    high_price_quantile: float = 0.70
    allow_grid_charging: bool = False
    max_grid_charging_mw: float = 300.0

    @property
    def psh_energy_max_mwh(self) -> float:
        return self.psh_energy_capacity_mwh

    def validate(self) -> None:
        if self.hydro_min_mw < 0 or self.hydro_max_mw <= self.hydro_min_mw:
            raise ValueError("Invalid hydro bounds.")
        if self.psh_power_max_mw <= 0:
            raise ValueError("psh_power_max_mw must be positive.")
        if not (0 < self.psh_charge_efficiency <= 1):
            raise ValueError("psh_charge_efficiency must be in (0, 1].")
        if not (0 < self.psh_discharge_efficiency <= 1):
            raise ValueError("psh_discharge_efficiency must be in (0, 1].")
        if self.psh_energy_initial_mwh < self.psh_energy_min_mwh:
            raise ValueError("Initial PSH energy is below minimum bound.")
        if self.psh_energy_initial_mwh > self.psh_energy_capacity_mwh:
            raise ValueError("Initial PSH energy exceeds capacity.")


@dataclass
class ScenarioInfo:
    name: str
    mean_inflow_index: float
    confidence: float
    reason: str


@dataclass
class AgentStep:
    agent: str
    decision: str
    evidence: Dict[str, float | str]


@dataclass
class DispatchRunResult:
    scenario: ScenarioInfo
    dispatch_df_json: str
    metrics: Dict[str, float]
    reasoning_trace: List[AgentStep]
    report_markdown: str
