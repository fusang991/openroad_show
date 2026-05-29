# OpenROAD PPA Dashboard - 输入输出规范 v0.2

## 1. 系统概述

**功能**: 将 OpenROAD/ORFS 的报告文件解析并渲染成可交互的 HTML dashboard

**核心命令**:
```bash
orpt html <reports_dir> --out <output.html>
```

**设计原则**:
- 优先支持 OpenROAD-flow-scripts (ORFS) 的标准输出格式
- 兼容手动生成的 OpenROAD 报告
- 解析失败不阻塞，缺失数据显示为 "N/A"

---

## 2. 输入规范

### 2.1 支持的输入场景

#### 场景 A: ORFS 标准输出 (推荐)

**目录结构**:
```
results/nangate45/gcd/base/
├── 6_finish.rpt        # 必需 - ORFS finish 阶段的完整报告
└── metrics.json        # 可选 - 结构化指标 (如果存在)
```

或者:
```
reports/
├── 6_finish.rpt
└── metrics.json
```

**来源**: 
```bash
cd OpenROAD-flow-scripts/flow
make DESIGN_CONFIG=designs/nangate45/gcd/config.mk finish
# 输出在 results/nangate45/gcd/base/6_finish.rpt
```

#### 场景 B: 分离的报告文件

**目录结构**:
```
reports/
├── timing.rpt          # Timing 报告
├── power.rpt           # Power 报告
├── area.rpt            # Area 报告
└── metrics.rpt         # 可选 - key-value 格式汇总
```

**来源**: 用户手动运行 OpenROAD 命令生成

---

### 2.2 文件格式详解

#### 2.2.1 `6_finish.rpt` - ORFS 完整报告 (场景 A)

这是 ORFS 在 finish 阶段生成的完整报告，包含所有 PPA 指标。

**格式示例**:
```
==========================================================================
finish report_tns
--------------------------------------------------------------------------
tns max -0.30

==========================================================================
finish report_wns
--------------------------------------------------------------------------
wns max -0.03

==========================================================================
finish report_worst_slack
--------------------------------------------------------------------------
worst slack max -0.03

==========================================================================
finish report_clock_min_period
--------------------------------------------------------------------------
core_clock period_min = 0.49 fmax = 2021.64

==========================================================================
finish report_clock_skew
--------------------------------------------------------------------------
Clock core_clock
   0.07 source latency dpath.a_reg.out[14]$_DFFE_PP_/CK ^
  -0.07 target latency dpath.a_reg.out[1]$_DFFE_PP_/CK ^
   0.00 CRPR
--------------
   0.00 setup skew

==========================================================================
finish report_checks -path_delay min
--------------------------------------------------------------------------
Startpoint: reset (input port clocked by core_clock)
Endpoint: ctrl.state.out[0]$_DFF_P_
          (rising edge-triggered flip-flop clocked by core_clock)
Path Group: core_clock
Path Type: min

Fanout     Cap    Slew   Delay    Time   Description
-----------------------------------------------------------------------------
                          0.00    0.00   clock core_clock (rise edge)
...
-----------------------------------------------------------------------------
                                  0.06   slack (MET)

==========================================================================
finish report_checks -path_delay max
--------------------------------------------------------------------------
Startpoint: dpath.a_reg.out[9]$_DFFE_PP_
            (rising edge-triggered flip-flop clocked by core_clock)
Endpoint: resp_msg[10] (output port clocked by core_clock)
Path Group: core_clock
Path Type: max
...
-----------------------------------------------------------------------------
                                 -0.03   slack (VIOLATED)

==========================================================================
finish setup_violation_count
--------------------------------------------------------------------------
setup violation count 11

==========================================================================
finish hold_violation_count
--------------------------------------------------------------------------
hold violation count 0

==========================================================================
finish report_power
--------------------------------------------------------------------------
Group                  Internal  Switching    Leakage      Total
                          Power      Power      Power      Power (Watts)
----------------------------------------------------------------
Sequential             4.93e-04   1.57e-04   2.76e-06   6.53e-04  18.6%
Combinational          1.22e-03   1.32e-03   2.07e-05   2.56e-03  73.2%
Clock                  1.28e-04   1.57e-04   1.93e-07   2.85e-04   8.1%
Macro                  0.00e+00   0.00e+00   0.00e+00   0.00e+00   0.0%
Pad                    0.00e+00   0.00e+00   0.00e+00   0.00e+00   0.0%
----------------------------------------------------------------
Total                  1.84e-03   1.63e-03   2.37e-05   3.50e-03 100.0%
                          52.6%      46.7%       0.7%
```

**解析策略**:
1. 按 `==========` 分隔各个 section
2. 提取 section 标题 (如 `finish report_wns`)
3. 解析 section 内容:
   - `wns max -0.03` → wns = -0.03
   - `tns max -0.30` → tns = -0.30
   - `setup violation count 11` → setup_violations = 11
   - Power 表格 → 解析为结构化数据

---

#### 2.2.2 `metrics.json` - 结构化指标 (可选)

**来源**: OpenLane2 或 OpenROAD `--metrics` 输出

**格式示例**:
```json
{
  "timing__setup__ws": -0.03,
  "timing__setup__tns": -0.30,
  "timing__setup__wns": -0.03,
  "timing__setup__vios": 11,
  "timing__hold__ws": 0.06,
  "timing__hold__tns": 0.0,
  "timing__hold__wns": 0.06,
  "timing__hold__vios": 0,
  "power__total": 3.5e-3,
  "power__internal": 1.84e-3,
  "power__switching": 1.63e-3,
  "power__leakage": 2.37e-5,
  "design__instance__area": 91250.5,
  "design__instance__count": 60574,
  "design__instance__count__sequential": 4384,
  "design__instance__count__buffer": 6312
}
```

**优先级**: 如果 `metrics.json` 存在，优先从此文件提取数据

---

#### 2.2.3 `metrics.rpt` - key-value 格式汇总

**格式示例**:
```
wns -0.0499
tns -6.6896
worst_slack -0.0499
setup_violation_count 1
hold_violation_count 0
area 91250.50199998081
power 0.0
wirelength 0.0
instance_count 60574
buffer_count 6312
sequential_count 4384
```

**解析策略**: 按行分割，每行格式为 `key value`

---

### 2.3 解析优先级

系统按以下优先级查找和解析文件:

```
1. metrics.json          (最高优先级，结构化数据)
   ↓ 如果不存在
2. 6_finish.rpt          (ORFS 标准输出)
   ↓ 如果不存在
3. metrics.rpt           (key-value 格式)
   ↓ 如果不存在
4. timing.rpt + power.rpt + area.rpt  (分离文件)
```

---

## 3. 中间数据格式 (JSON Schema)

解析后的数据统一转换为以下 JSON 格式:

```json
{
  "design": "gcd",
  "flow": "openroad",
  "timestamp": "2026-05-28T22:00:00Z",
  "source_files": ["6_finish.rpt"],
  
  "timing": {
    "wns": -0.03,
    "tns": -0.30,
    "worst_slack": -0.03,
    "setup_violations": 11,
    "hold_violations": 0,
    "fmax": 2021.64,
    "clock_period_min": 0.49,
    "clock_skew": {
      "setup": 0.00,
      "hold": null
    },
    "critical_paths": [
      {
        "startpoint": "dpath.a_reg.out[9]$_DFFE_PP_",
        "endpoint": "resp_msg[10]",
        "slack": -0.03,
        "path_group": "core_clock",
        "path_type": "max",
        "arrival_time": 0.40,
        "required_time": 0.37
      }
    ]
  },
  
  "power": {
    "total": 3.50e-03,
    "internal": 1.84e-03,
    "switching": 1.63e-03,
    "leakage": 2.37e-05,
    "unit": "W",
    "breakdown": {
      "Sequential": {
        "internal": 4.93e-04,
        "switching": 1.57e-04,
        "leakage": 2.76e-06,
        "total": 6.53e-04,
        "percentage": 18.6
      },
      "Combinational": {
        "internal": 1.22e-03,
        "switching": 1.32e-03,
        "leakage": 2.07e-05,
        "total": 2.56e-03,
        "percentage": 73.2
      },
      "Clock": {
        "internal": 1.28e-04,
        "switching": 1.57e-04,
        "leakage": 1.93e-07,
        "total": 2.85e-04,
        "percentage": 8.1
      }
    }
  },
  
  "area": {
    "total": 91250.50,
    "unit": "um^2",
    "instance_count": 60574,
    "buffer_count": 6312,
    "sequential_count": 4384,
    "utilization": null
  }
}
```

---

## 4. 输出规范

### 4.1 输出格式

**单文件 HTML**: `dashboard.html`

**技术实现**:
- 使用 `vite-plugin-singlefile` 打包
- 所有资源 (CSS/JS/JSON) 内联
- 文件大小目标: < 2MB

### 4.2 Dashboard 页面结构

```
┌─────────────────────────────────────────┐
│  OpenROAD PPA Dashboard                 │
│  Design: gcd  |  Flow: openroad         │
├─────────────────────────────────────────┤
│  [Overview] [Timing] [Power] [Area]     │
├─────────────────────────────────────────┤
│                                         │
│  页面内容                                │
│                                         │
└─────────────────────────────────────────┘
```

### 4.3 各页面内容

#### Overview 页面
- 4 个 Metric Cards: WNS, TNS, Power, Area
- PPA Summary Chart (Bar chart)
- 颜色规则:
  - WNS/TNS: slack ≥ 0 → 绿色, slack < 0 → 红色
  - Power: 蓝色
  - Area: 紫色

#### Timing 页面
- Timing Summary Cards (WNS, TNS, Setup Vios, Hold Vios, Fmax)
- Critical Paths Table (可排序/搜索/分页)
- Clock Skew 信息

#### Power 页面
- Power Summary Cards (Total, Internal, Switching, Leakage)
- Power Breakdown Chart (Stacked Bar / Pie Chart)

#### Area 页面
- Area Summary Cards (Total Area, Instance Count, Buffer Count, Sequential Count)

---

## 5. 使用示例

### 5.1 ORFS 用户 (推荐)

```bash
# 1. 运行 ORFS flow
cd OpenROAD-flow-scripts/flow
make DESIGN_CONFIG=designs/nangate45/gcd/config.mk finish

# 2. 生成 dashboard
orpt html results/nangate45/gcd/base/ --out dashboard.html

# 3. 打开查看
open dashboard.html
```

### 5.2 手动报告用户

```bash
# 1. 准备报告文件
mkdir -p reports
openroad -exit <<EOF
read_lef platforms/nangate45/lef/NangateOpenCellLibrary.tech.lef
read_liberty platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib
read_db results/6_final.odb
read_sdc results/6_final.sdc
read_spef results/6_final.spef
report_tns > reports/timing.rpt
report_wns >> reports/timing.rpt
report_checks -path_delay max -slack_max 0 >> reports/timing.rpt
report_power > reports/power.rpt
report_design_area > reports/area.rpt
EOF

# 2. 生成 dashboard
orpt html reports/ --out dashboard.html
```

### 5.3 可选: 输出中间 JSON

```bash
# 解析成 JSON (用于调试或对接其他工具)
orpt parse reports/ --out ppa.json

# 从 JSON 生成 HTML
orpt html --input ppa.json --out dashboard.html
```

---

## 6. Parser 实现策略

### 6.1 `6_finish.rpt` 解析器

```python
def parse_finish_rpt(path: Path) -> PPAReport:
    """解析 ORFS 6_finish.rpt"""
    sections = split_by_separator(path, "=" * 74)
    
    data = {}
    for section in sections:
        title, content = parse_section(section)
        
        if "report_wns" in title:
            data["wns"] = extract_float(content, r"wns max ([-\d.]+)")
        elif "report_tns" in title:
            data["tns"] = extract_float(content, r"tns max ([-\d.]+)")
        elif "setup_violation_count" in title:
            data["setup_vios"] = extract_int(content, r"setup violation count (\d+)")
        elif "hold_violation_count" in title:
            data["hold_vios"] = extract_int(content, r"hold violation count (\d+)")
        elif "report_power" in title:
            data["power"] = parse_power_table(content)
        elif "report_checks" in title:
            data["paths"] = parse_timing_paths(content)
    
    return PPAReport(**data)
```

### 6.2 正则表达式模式

```python
PATTERNS = {
    "wns": r"wns\s+(?:max|min)\s+([-\d.]+)",
    "tns": r"tns\s+(?:max|min)\s+([-\d.]+)",
    "slack": r"([-\d.]+)\s+slack\s+\((MET|VIOLATED)\)",
    "setup_vios": r"setup violation count\s+(\d+)",
    "hold_vios": r"hold violation count\s+(\d+)",
    "fmax": r"fmax\s*=\s*([\d.]+)",
    "power_total": r"Total\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)",
}
```

---

## 7. 错误处理

| 错误类型 | 行为 | 输出 |
|---------|------|------|
| 目录不存在 | 报错退出 | `Error: Directory not found` |
| 所有文件缺失 | 报错退出 | `Error: No valid report files found` |
| 部分解析失败 | 警告继续 | `Warning: Failed to parse WNS` |
| 格式不匹配 | 警告继续 | `Warning: Unknown report format` |

Dashboard 中缺失数据显示为 `N/A`。

---

## 8. 技术栈

| 层级 | 技术 | 版本 |
|-----|------|------|
| CLI | Python + Typer | 3.11+ |
| Schema | Pydantic | 2.x |
| Parser | Python regex + pathlib | - |
| Frontend | React + TypeScript | 18+ |
| Build | Vite | 5.x |
| Styling | Tailwind CSS | 3.x |
| Charts | Recharts | 2.x |
| Tables | TanStack Table | 8.x |
| Single-file | vite-plugin-singlefile | latest |
| Package | uv + pnpm | - |
| Test | pytest | 8.x |

---

## 9. v0.1 验收标准

- [ ] 能解析 ORFS `6_finish.rpt`
- [ ] 能解析 `metrics.json` (如果存在)
- [ ] 能解析 `metrics.rpt` (key-value 格式)
- [ ] 生成单文件 HTML dashboard
- [ ] Dashboard 包含 4 个页面
- [ ] 所有 metric cards 正确显示
- [ ] Critical paths 表格可排序/搜索
- [ ] Power breakdown 图表正确渲染
- [ ] 在 Chrome/Firefox/Safari 正常显示
- [ ] 有真实 example (gcd from ORFS)
- [ ] README 包含使用说明
- [ ] pytest 覆盖率 > 80%

---

**文档版本**: v0.2  
**最后更新**: 2026-05-28  
**作者**: fusang
