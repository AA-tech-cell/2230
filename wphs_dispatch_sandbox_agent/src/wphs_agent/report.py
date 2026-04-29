from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List

import pandas as pd

from .models import AgentStep
from .visualization import save_dispatch_plots


def save_outputs(
    dispatch_df: pd.DataFrame,
    metrics: Dict[str, float],
    trace: List[AgentStep],
    report_markdown: str,
    output_dir: str | Path,
) -> None:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    dispatch_df.to_csv(output_dir / "dispatch_results.csv", index=False, encoding="utf-8-sig")
    with (output_dir / "summary_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    with (output_dir / "reasoning_trace.json").open("w", encoding="utf-8") as f:
        json.dump([asdict(s) for s in trace], f, ensure_ascii=False, indent=2)
    (output_dir / "report.md").write_text(report_markdown, encoding="utf-8")
    save_dispatch_plots(dispatch_df, output_dir)
