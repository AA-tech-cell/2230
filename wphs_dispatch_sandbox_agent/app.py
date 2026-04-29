from __future__ import annotations

from pathlib import Path
import sys
import tempfile

import pandas as pd
import streamlit as st
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from wphs_agent.agents.coordinator import DispatchSandboxCoordinator
from wphs_agent.data_loader import load_constraints, load_timeseries_csv
from wphs_agent.models import SystemConstraints


st.set_page_config(page_title="风光水储调度沙盘 Agent", layout="wide")

st.title("面向风光水储的调度沙盘推演 Agent")
st.caption("多 Agent 协作：场景识别 → 水电策略 → 抽蓄运行 → 调度仿真 → 机理解释")

with st.sidebar:
    st.header("输入设置")
    sample_name = st.selectbox(
        "选择样例数据",
        ["sample_high_water.csv", "sample_flat_water.csv", "sample_low_water.csv"],
        index=0,
    )
    uploaded = st.file_uploader("或上传自己的 CSV", type=["csv"])
    st.markdown("---")
    st.subheader("关键参数")
    hydro_min = st.number_input("水电最小出力 MW", value=800.0, min_value=0.0)
    hydro_max = st.number_input("水电最大出力 MW", value=5800.0, min_value=hydro_min + 1.0)
    psh_power = st.number_input("抽蓄最大充放电功率 MW", value=1600.0, min_value=1.0)
    psh_cap = st.number_input("抽蓄能量容量 MWh", value=8500.0, min_value=1.0)
    psh_init = st.number_input("抽蓄初始能量 MWh", value=4200.0, min_value=0.0)
    export_limit = st.number_input("最大外送功率 MW", value=1800.0, min_value=0.0)
    run_button = st.button("运行调度推演", type="primary")


def load_df_from_ui() -> pd.DataFrame:
    if uploaded is not None:
        return pd.read_csv(uploaded)
    return pd.read_csv(PROJECT_ROOT / "data" / sample_name)


constraints = SystemConstraints(
    hydro_min_mw=hydro_min,
    hydro_max_mw=hydro_max,
    psh_power_max_mw=psh_power,
    psh_energy_capacity_mwh=psh_cap,
    psh_energy_initial_mwh=min(psh_init, psh_cap),
    psh_energy_min_mwh=min(600.0, psh_cap * 0.2),
    grid_export_max_mw=export_limit,
)
constraints.validate()

if run_button:
    try:
        df = load_df_from_ui()
        required = ["hour", "wind_mw", "solar_mw", "load_mw", "price", "inflow_index"]
        missing = [c for c in required if c not in df.columns]
        if missing:
            st.error(f"CSV 缺少字段：{missing}")
            st.stop()
        df = df.sort_values("hour").reset_index(drop=True)

        coordinator = DispatchSandboxCoordinator(constraints)
        dispatch_df, metrics, trace, report = coordinator.run(df)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("RMSE / MW", f"{metrics['load_tracking_rmse_mw']:.1f}")
        c2.metric("弃电量 / MWh", f"{metrics['curtailment_mwh']:.1f}")
        c3.metric("弃电率", f"{metrics['curtailment_rate'] * 100:.2f}%")
        c4.metric("收益指数", f"{metrics['net_revenue_index']:.1f}")

        st.subheader("调度曲线")
        chart_cols = ["load_mw", "wind_mw", "solar_mw", "hydro_mw", "psh_charge_mw", "psh_discharge_mw"]
        st.line_chart(dispatch_df.set_index("hour")[chart_cols])

        st.subheader("抽蓄能量状态")
        st.line_chart(dispatch_df.set_index("hour")[["psh_energy_mwh"]])

        st.subheader("弃电与购售电")
        st.line_chart(dispatch_df.set_index("hour")[["curtailment_mw", "grid_buy_mw", "grid_sell_mw"]])

        st.subheader("Agent 推理轨迹")
        for step in trace:
            with st.expander(f"{step.agent}: {step.decision}"):
                st.json(step.evidence)

        st.subheader("机理解释报告")
        st.markdown(report)

        st.download_button(
            "下载调度结果 CSV",
            data=dispatch_df.to_csv(index=False, encoding="utf-8-sig"),
            file_name="dispatch_results.csv",
            mime="text/csv",
        )
        st.download_button(
            "下载报告 Markdown",
            data=report.encode("utf-8"),
            file_name="report.md",
            mime="text/markdown",
        )

    except Exception as exc:
        st.exception(exc)
else:
    st.info("请在左侧选择样例数据或上传 CSV，然后点击“运行调度推演”。")
    preview = pd.read_csv(PROJECT_ROOT / "data" / sample_name).head(10)
    st.subheader("样例数据预览")
    st.dataframe(preview, use_container_width=True)
