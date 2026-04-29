from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import pandas as pd
import yaml

from .models import SystemConstraints

REQUIRED_COLUMNS = ["hour", "wind_mw", "solar_mw", "load_mw", "price", "inflow_index"]


def load_constraints(path: str | Path) -> SystemConstraints:
    """Load YAML constraints into a dataclass."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        data: Dict[str, Any] = yaml.safe_load(f) or {}
    constraints = SystemConstraints(**data)
    constraints.validate()
    return constraints


def load_timeseries_csv(path: str | Path) -> pd.DataFrame:
    """Load and validate hourly WPHS time-series data."""
    path = Path(path)
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    df = df.copy()
    df = df.sort_values("hour").reset_index(drop=True)
    for col in REQUIRED_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="raise")

    if len(df) < 24:
        raise ValueError("At least 24 hourly records are recommended for scenario simulation.")
    if (df[["wind_mw", "solar_mw", "load_mw"]] < 0).any().any():
        raise ValueError("wind_mw, solar_mw, and load_mw must be non-negative.")
    if not df["inflow_index"].between(0, 1).all():
        raise ValueError("inflow_index should be normalized to [0, 1].")
    return df
