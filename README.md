# 芯片封装热-力耦合与可靠性分析

这个项目主要做了三块：自建的 2D 封装热-力耦合模型、芯片散热与 Arrhenius/Weibull 风险分析、BGA 焊点热循环疲劳。

## 1. 自建 2D 封装热-力模型

用 COMSOL API 建了硅芯片 / 焊料层 / FR4 基板三层几何，做固体传热和热膨胀耦合。芯片发热作为体热源，底部固定温度，顶部对流散热，侧面用对称/滚轮约束。

| 工况 | 功率 (W) | 环境温度 (°C) | 最高温度 (°C) | 最大 von Mises (MPa) |
|---|---:|---:|---:|---:|
| 0.5 W | 0.5 | 25 | 32.4 | 20.0 |
| 1.0 W | 1.0 | 25 | 39.9 | 32.1 |
| 2.0 W | 2.0 | 25 | 54.8 | 56.3 |
| 25°C | 0 | 25 | 25.0 | 8.0 |
| 85°C | 0 | 85 | 85.0 | 104.1 |
| 125°C | 0 | 125 | 125.0 | 168.2 |

在 0.5–2 W 范围内，最高温度从 32.4°C 升到 54.8°C，最大 von Mises 应力从 20.0 MPa 升到 56.3 MPa；125°C 均匀温度下，热膨胀系数失配带来的最大应力为 168.2 MPa（线弹性模型）。

## 2. 芯片散热与寿命分析

散热部分用 COMSOL Heat Transfer Module 的 `chip_cooling` 模型，取“研究 1：无辐射”，改芯片功率和冷却流速，跑了 6 组。电压按 `P = P_nominal × (V/V_nominal)²` 映射到功率。

| 工况 | 电压系数 | 功率 (W) | 流速 (m/s) | 最高温度 (°C) | 热阻 (K/W) | Arrhenius 因子 | B10 (h) | 8,760 h 失效概率 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V0.90 | 0.90 | 8.1 | 0.10 | 73.9 | 6.65 | 0.483 | 6,724 | 0.164 |
| V1.00 | 1.00 | 10.0 | 0.10 | 86.6 | 6.66 | 1.106 | 2,936 | 0.609 |
| V1.10 | 1.10 | 12.1 | 0.10 | 100.7 | 6.67 | 2.592 | 1,252 | 0.994 |
| V1.20 | 1.20 | 14.4 | 0.10 | 116.2 | 6.68 | 6.148 | 528 | 1.000 |
| cooling_low | 1.00 | 10.0 | 0.05 | 120.0 | 10.00 | 7.528 | 431 | 1.000 |
| cooling_high | 1.00 | 10.0 | 0.20 | 63.5 | 4.35 | 0.235 | 13,819 | 0.041 |

可靠性参数用示例值：参考温度 85°C，激活能 Ea = 0.7 eV，Weibull 形状参数 β = 2.0，85°C 下参考特征寿命 10,000 h，任务时间 8,760 h。结果主要看不同工况的相对趋势。

冷却流速从 0.10 m/s 降到 0.05 m/s 时，最高温度从 86.6°C 升到 120.0°C，Arrhenius 因子从 1.11 升到 7.53，B10 寿命从约 2,936 h 降到约 431 h。

## 3. BGA 焊点热循环疲劳

用 COMSOL Fatigue Module 的 `viscoplastic_solder_joints_fatigue` 模型，跑“完整模型：载荷历程”和“完整模型：疲劳评估”，采用 Darveaux 能量法评估焊点热循环寿命：

- 完整模型最小疲劳寿命：58,181 cycles；
- 子模型两列结果：80,937 cycles、9,195 cycles；
- 参数：`T0 = 20[degC]`，`lcrack = 2.6457e-4[in]`。

这一步用 COMSOL 的 BGA 参考模型跑通载荷历程和 Darveaux 疲劳评估，结果作为后续自建焊点模型的一个基线。

## 文件

- `src/chip_reliability/reliability.py`：Arrhenius、Weibull 和敏感性分析；
- `scripts/run_package_thermal_stress.py`：自建 2D 封装热-力模型及 6 组工况；
- `scripts/run_comsol_cases.py`：芯片散热 6 组工况；
- `scripts/run_solder_fatigue.py`：BGA 焊点热循环疲劳；
- `scripts/analyze.py`：输出可靠性指标和图表；
- `results/`：原始结果、汇总和图片；
- `tests/test_reliability.py`：公式单元测试。

## 运行

需要本机安装 COMSOL Multiphysics 6.3；芯片散热部分需要 Heat Transfer Module，焊点疲劳部分需要 Fatigue Module。COMSOL 自带的模型文件不在仓库里。

```bash
python -m pip install -r requirements.txt
python scripts/run_package_thermal_stress.py
python scripts/run_comsol_cases.py --model "C:\path\to\chip_cooling.mph"
python scripts/run_solder_fatigue.py --model "C:\path\to\viscoplastic_solder_joints_fatigue.mph"
python scripts/analyze.py
python -m pytest -q
```

## 范围

- 二维封装模型目前是线弹性，没有加焊料黏塑性、蠕变和损伤演化；
- 散热和焊点疲劳部分用的是 COMSOL 的模型，二维封装热-力模型是脚本自己建的；
- 可靠性参数是示例值，真正产品寿命还需要实测数据校准；
- 目前没有实测芯片可靠性试验、失效分析或 RMA 数据。
