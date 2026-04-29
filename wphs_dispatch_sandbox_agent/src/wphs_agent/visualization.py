from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def save_dispatch_plots(df: pd.DataFrame, output_dir: str | Path) -> None:
    """Save simple diagnostic charts."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(12, 6))
    plt.plot(df["hour"], df["load_mw"], label="Load")
    plt.plot(df["hour"], df["wind_mw"], label="Wind")
    plt.plot(df["hour"], df["solar_mw"], label="Solar")
    plt.plot(df["hour"], df["hydro_mw"], label="Hydro")
    plt.plot(df["hour"], df["psh_discharge_mw"], label="PSH Discharge")
    plt.plot(df["hour"], df["psh_charge_mw"], label="PSH Charge")
    plt.xlabel("Hour")
    plt.ylabel("Power (MW)")
    plt.title("Dispatch Overview")
    plt.legend(ncol=3)
    plt.tight_layout()
    plt.savefig(output_dir / "dispatch_overview.png", dpi=180)
    plt.close()

    plt.figure(figsize=(12, 4))
    plt.plot(df["hour"], df["psh_energy_mwh"], label="PSH Energy")
    plt.xlabel("Hour")
    plt.ylabel("Energy (MWh)")
    plt.title("Pumped-storage Energy State")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "psh_energy.png", dpi=180)
    plt.close()

    plt.figure(figsize=(12, 4))
    plt.bar(df["hour"], df["curtailment_mw"], label="Curtailment")
    plt.xlabel("Hour")
    plt.ylabel("Power (MW)")
    plt.title("Renewable Curtailment / Surplus Beyond Export Limit")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "curtailment.png", dpi=180)
    plt.close()
