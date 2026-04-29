from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Make src importable when running from project root.
PROJECT_ROOT = Path(__file__).resolve().parent
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from wphs_agent.agents.coordinator import DispatchSandboxCoordinator
from wphs_agent.data_loader import load_constraints, load_timeseries_csv
from wphs_agent.report import save_outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wind-solar-hydro-storage dispatch sandbox Agent")
    parser.add_argument("--data", required=True, help="Path to input CSV time-series data.")
    parser.add_argument("--config", default="config/constraints.yaml", help="Path to YAML constraint file.")
    parser.add_argument("--output", default="outputs/demo_run", help="Output directory.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    df = load_timeseries_csv(args.data)
    constraints = load_constraints(args.config)

    coordinator = DispatchSandboxCoordinator(constraints)
    dispatch_df, metrics, trace, report = coordinator.run(df)
    save_outputs(dispatch_df, metrics, trace, report, args.output)

    print("\n=== WPHS Dispatch Sandbox Agent finished ===")
    print(f"Output directory: {Path(args.output).resolve()}")
    print(f"Load tracking RMSE: {metrics['load_tracking_rmse_mw']:.2f} MW")
    print(f"Curtailment: {metrics['curtailment_mwh']:.2f} MWh")
    print(f"Curtailment rate: {metrics['curtailment_rate'] * 100:.2f}%")
    print(f"Net revenue index: {metrics['net_revenue_index']:.2f}")


if __name__ == "__main__":
    main()
