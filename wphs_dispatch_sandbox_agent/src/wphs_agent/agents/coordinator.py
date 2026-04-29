from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

import pandas as pd

from ..metrics import compute_metrics
from ..models import AgentStep, DispatchRunResult, SystemConstraints
from ..simulator import DispatchSimulator
from .explanation_agent import ExplanationAgent
from .hydro_strategy_agent import HydroStrategyAgent
from .psh_agent import PSHOperationAgent
from .scenario_agent import ScenarioRecognitionAgent


class DispatchSandboxCoordinator:
    """Orchestrates all agents to produce dispatch and explanation."""

    def __init__(self, constraints: SystemConstraints):
        self.constraints = constraints
        self.scenario_agent = ScenarioRecognitionAgent()
        self.hydro_agent = HydroStrategyAgent()
        self.psh_agent = PSHOperationAgent()
        self.simulator = DispatchSimulator()
        self.explanation_agent = ExplanationAgent()

    def run(self, df: pd.DataFrame) -> tuple[pd.DataFrame, Dict[str, float], List[AgentStep], str]:
        trace: List[AgentStep] = []

        scenario, step = self.scenario_agent.run(df)
        trace.append(step)

        hydro_mw, step = self.hydro_agent.run(df, scenario, self.constraints)
        trace.append(step)

        psh_df, step = self.psh_agent.run(df, hydro_mw, self.constraints)
        trace.append(step)

        dispatch_df = self.simulator.run(df, hydro_mw, psh_df, self.constraints)
        metrics = compute_metrics(dispatch_df)

        report, step = self.explanation_agent.run(dispatch_df, scenario, metrics)
        trace.append(step)

        return dispatch_df, metrics, trace, report
