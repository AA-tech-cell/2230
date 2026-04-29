from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from wphs_agent.agents.coordinator import DispatchSandboxCoordinator
from wphs_agent.data_loader import load_constraints, load_timeseries_csv


def test_high_water_simulation_runs():
    df = load_timeseries_csv(PROJECT_ROOT / "data" / "sample_high_water.csv")
    constraints = load_constraints(PROJECT_ROOT / "config" / "constraints.yaml")
    coordinator = DispatchSandboxCoordinator(constraints)
    dispatch_df, metrics, trace, report = coordinator.run(df)

    assert len(dispatch_df) == len(df)
    assert metrics["load_tracking_rmse_mw"] >= 0
    assert metrics["curtailment_rate"] >= 0
    assert len(trace) == 4
    assert "风光水储智能调度沙盘推演报告" in report
