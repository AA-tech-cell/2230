from __future__ import annotations

from typing import Dict, List

import pandas as pd

from ..models import AgentStep, ScenarioInfo


class ExplanationAgent:
    """Generate mechanism-level explanation for the dispatch result."""

    CN_SCENARIO = {"low": "低水期", "flat": "平水期", "high": "高水期"}

    def run(
        self,
        dispatch_df: pd.DataFrame,
        scenario: ScenarioInfo,
        metrics: Dict[str, float],
    ) -> tuple[str, AgentStep]:
        cn_scenario = self.CN_SCENARIO.get(scenario.name, scenario.name)
        top_curtail = dispatch_df.sort_values("curtailment_mw", ascending=False).head(3)
        top_deficit = dispatch_df.sort_values("grid_buy_mw", ascending=False).head(3)
        psh_modes = dispatch_df["psh_mode"].value_counts().to_dict()

        curtail_hours = int((dispatch_df["curtailment_mw"] > 1e-6).sum())
        buy_hours = int((dispatch_df["grid_buy_mw"] > 1e-6).sum())
        sell_hours = int((dispatch_df["grid_sell_mw"] > 1e-6).sum())

        def hour_list(rows: pd.DataFrame, col: str) -> str:
            if rows.empty or float(rows[col].max()) <= 1e-9:
                return "无显著时段"
            parts: List[str] = []
            for _, r in rows.iterrows():
                parts.append(f"h{int(r['hour'])}({col}={float(r[col]):.1f} MW)")
            return "、".join(parts)

        report = f"""
# 风光水储智能调度沙盘推演报告

## 1. 场景识别

系统被识别为 **{cn_scenario}**。识别依据是平均来水指标为 **{scenario.mean_inflow_index:.3f}**。{scenario.reason}

## 2. 调度机理链条

本次推演遵循以下因果链：

**风光出力与负荷变化 → 水电周尺度资源配置 → 小时级水电修正 → 抽水蓄能充放电响应 → 购售电与弃电结果 → 收益和负荷跟踪表现**。

水电策略的核心是：在高负荷和高电价时段提高水电出力，以增强供电能力；在风光出力较高时段适当降低水电出力，为新能源消纳留出空间。抽水蓄能策略的核心是：当系统存在富余电量时优先抽水，当负荷缺口较大或电价较高时发电补峰。

## 3. 关键结果

- 负荷跟踪 RMSE：**{metrics['load_tracking_rmse_mw']:.2f} MW**
- 弃电量：**{metrics['curtailment_mwh']:.2f} MWh**
- 弃电率：**{metrics['curtailment_rate'] * 100:.2f}%**
- 抽蓄发电量：**{metrics['psh_generation_mwh']:.2f} MWh**
- 抽蓄抽水电量：**{metrics['psh_pumping_consumption_mwh']:.2f} MWh**
- 电网购电量：**{metrics['grid_purchase_mwh']:.2f} MWh**
- 电网售电量：**{metrics['grid_sale_mwh']:.2f} MWh**
- 收益指数：**{metrics['net_revenue_index']:.2f}**

## 4. 抽水蓄能行为解释

抽蓄运行模式统计为：{psh_modes}。

当风光出力高且负荷相对较低时，系统更倾向于让抽蓄进入抽水状态，以吸收富余新能源并降低弃电；当负荷较高或电价处于高分位区间时，抽蓄转为发电状态，以降低购电需求并提升系统收益。

## 5. 弃电与购电风险时段

- 主要弃电时段：{hour_list(top_curtail, 'curtailment_mw')}
- 主要购电时段：{hour_list(top_deficit, 'grid_buy_mw')}

本次推演中，共有 **{curtail_hours}** 个小时出现弃电，**{buy_hours}** 个小时需要电网购电，**{sell_hours}** 个小时存在电网售电。

## 6. 可用于论文中的表达

该调度结果表明，风光水储系统的灵活性并不只来自抽水蓄能本身，而是来自水电周尺度资源配置与抽蓄小时级响应之间的协同。水电通过调整出力为新能源消纳提供空间，抽蓄则进一步吸收短时富余电量并在峰荷时段释放能量，从而形成跨时间尺度的能量转移机制。
""".strip()

        step = AgentStep(
            agent="ExplanationAgent",
            decision="生成调度机理解释与论文式结果描述。",
            evidence={
                "curtailment_hours": curtail_hours,
                "grid_purchase_hours": buy_hours,
                "grid_sale_hours": sell_hours,
                "top_curtailment_hours": hour_list(top_curtail, "curtailment_mw"),
                "top_grid_purchase_hours": hour_list(top_deficit, "grid_buy_mw"),
            },
        )
        return report, step
