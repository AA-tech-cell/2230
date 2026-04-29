# 面向风光水储的“调度沙盘推演 Agent”

这是一个可本地运行的风光水储（wind-solar-hydro-storage, WPHS）智能调度沙盘 Agent 原型。它用于模拟不同水文条件、风光出力波动和负荷变化下的系统运行策略，并自动生成可读的机理解释。

> 说明：本项目是科研展示/原型级代码，采用“规则驱动 + 多 Agent 协作 + 可解释推演”的方式实现，不依赖在线大模型 API，也不是严格的工业级 MILP 调度器。它适合用于项目申报、课程展示、论文结果解释辅助、Agent 应用案例展示。后续可将 `HydroStrategyAgent` 和 `PSHOperationAgent` 替换为 Pyomo/Gurobi 等优化求解器。

## 核心功能

1. **场景识别 Agent**  
   根据水文指标 `inflow_index` 自动判断低水期、高水期或平水期。

2. **水电策略 Agent**  
   基于周尺度水文场景、负荷峰谷、风光出力和分时电价，生成小时级水电出力建议。

3. **抽水蓄能运行 Agent**  
   根据小时级供需缺口、电价水平和储能状态，自动决定抽水、发电或待机。

4. **调度仿真器**  
   计算弃电、购电、售电、负荷跟踪误差、系统收益、PSH 充放电量等指标。

5. **结果解释 Agent**  
   自动输出“风光波动—水电调节—抽蓄响应—系统收益—弃电变化”的因果链解释。

6. **Streamlit 可视化界面 + 命令行运行**  
   支持网页交互运行，也支持命令行批处理。

## 项目结构

```text
wphs_dispatch_sandbox_agent/
├─ app.py                         # Streamlit 可视化入口
├─ main.py                        # 命令行入口
├─ requirements.txt               # 依赖包
├─ pyproject.toml                 # 项目元信息
├─ run_streamlit.bat              # Windows 一键启动网页界面
├─ run_cli.bat                    # Windows 一键运行命令行示例
├─ config/
│  └─ constraints.yaml            # 系统约束参数
├─ data/
│  ├─ sample_low_water.csv        # 低水期样例数据
│  ├─ sample_flat_water.csv       # 平水期样例数据
│  └─ sample_high_water.csv       # 高水期样例数据
├─ outputs/                       # 默认输出目录
├─ src/wphs_agent/
│  ├─ models.py
│  ├─ data_loader.py
│  ├─ metrics.py
│  ├─ simulator.py
│  ├─ visualization.py
│  ├─ report.py
│  └─ agents/
│     ├─ scenario_agent.py
│     ├─ hydro_strategy_agent.py
│     ├─ psh_agent.py
│     ├─ explanation_agent.py
│     └─ coordinator.py
└─ tests/
   └─ test_simulation.py
```

## 安装与运行

### 1. 创建环境并安装依赖

```bash
pip install -r requirements.txt
```

### 2. 命令行运行

```bash
python main.py --data data/sample_high_water.csv --config config/constraints.yaml --output outputs/high_water_demo
```

运行后将生成：

```text
outputs/high_water_demo/
├─ dispatch_results.csv
├─ summary_metrics.json
├─ reasoning_trace.json
├─ report.md
├─ dispatch_overview.png
├─ psh_energy.png
└─ curtailment.png
```

### 3. 启动网页界面

```bash
streamlit run app.py
```

Windows 用户也可以双击：

```text
run_streamlit.bat
```

## 输入数据格式

CSV 至少需要包含以下字段：

| 字段 | 含义 |
|---|---|
| hour | 小时序号，0–167 |
| wind_mw | 风电出力，MW |
| solar_mw | 光伏出力，MW |
| load_mw | 负荷，MW |
| price | 分时电价或归一化价格 |
| inflow_index | 水文丰枯指标，0–1；越大表示来水越丰富 |

示例：

```csv
hour,wind_mw,solar_mw,load_mw,price,inflow_index
0,1450,0,4800,0.38,0.82
1,1520,0,4600,0.35,0.82
...
```

## 参数说明

`config/constraints.yaml` 中可调整系统边界：

```yaml
hydro_min_mw: 800
hydro_max_mw: 5800
psh_power_max_mw: 1600
psh_energy_capacity_mwh: 8500
psh_energy_initial_mwh: 4200
psh_charge_efficiency: 0.88
psh_discharge_efficiency: 0.90
grid_export_max_mw: 1800
grid_import_max_mw: 5000
```

## 可扩展方向

- 将水电策略替换为中长期优化模型；
- 将 PSH 运行策略替换为 MILP；
- 接入 LLM API，让解释 Agent 生成更自然的审稿式分析；
- 添加 CG1、CG2 等对照策略；
- 添加 TOPSIS 多目标决策模块；
- 添加典型周拼接边界状态惩罚项。
