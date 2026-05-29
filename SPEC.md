# OpenROAD PPA Dashboard - 输入输出规范 v0.1

## 1. 系统概述

**功能**: 将 OpenROAD 的文本报告解析并渲染成可交互的 HTML dashboard

**核心命令**:
```bash
orpt html <reports_dir> --out <output.html>
```

---

## 2. 输入规范

### 2.1 目录结构要求

用户必须按照以下结构准备输入文件:

```
reports/
├── timing.rpt          # 必需 - timing 报告
├── power.rpt           # 必需 - power 报告  
├── area.rpt            # 必需 - area 报告
└── metrics.rpt         # 可选 - 汇总指标
```

### 2.2 文件格式要求

#### 2.2.1 `timing.rpt` - Timing 报告

**来源**: OpenROAD 的 `report_checks -path_delay min_max` 输出

**必需内容**:
- WNS (Worst Negative Slack)
- TNS (Total Negative Slack)  
- Setup violation count
- Hold violation count
- Critical path 详细信息

**格式示例**:
```
==========================================================================
finish report_wns
--------------------------------------------------------------------------
wns max -0.03

==========================================================================
finish report_tns
--------------------------------------------------------------------------
tns max -0.30

==========================================================================
finish setup_violation_count
--------------------------------------------------------------------------
setup violation count 11

==========================================================================
finish hold_violation_count
--------------------------------------------------------------------------
hold violation count 0

==========================================================================
finish report_checks -path_delay max
--------------------------------------------------------------------------
Startpoint: dpath.a_reg.out[9]$_DFFE_PP_
            (rising edge-triggered flip-flop clocked by core_clock)
Endpoint: resp_msg[10] (output port clocked by core_clock)
Path Group: core_clock
Path Type: max

Fanout     Cap    Slew   Delay    Time   Description
-----------------------------------------------------------------------------
                          0.00    0.00   clock core_clock (rise edge)
...
-----------------------------------------------------------------------------
                                 -0.03   slack (VIOLATED)
```

**解析目标**:
- `wns`: float (单位: ns)
- `tns`: float (单位: ns)
- `setup_violation_count`: int
- `hold_violation_count`: int
- `critical_paths`: list of path objects (startpoint, endpoint, slack, path_group)

---

#### 2.2.2 `power.rpt` - Power 报告

**来源**: OpenROAD 的 `report_power` 输出

**必需内容**:
- Total power
- Internal power
- Switching power
- Leakage power
- 各模块分类 (Sequential, Combinational, Clock)

**格式示例**:
```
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

**解析目标**:
- `total_power`: float (单位: W)
- `internal_power`: float
- `switching_power`: float
- `leakage_power`: float
- `breakdown`: dict[str, PowerBreakdown] (Sequential, Combinational, Clock)

---

#### 2.2.3 `area.rpt` - Area 报告

**来源**: OpenROAD 的 `report_design_area` 输出 或从 `metrics.rpt` 提取

**必需内容**:
- Total cell area
- Instance count
- Buffer count (可选)
- Sequential count (可选)

**格式示例** (从 metrics.rpt):
```
area 91250.50199998081
instance_count 60574
buffer_count 6312
sequential_count 4384
```

**解析目标**:
- `total_area`: float (单位: um²)
- `instance_count`: int
- `buffer_count`: int (可选)
- `sequential_count`: int (可选)

---

#### 2.2.4 `metrics.rpt` - 汇总指标 (可选)

**来源**: OpenROAD 的汇总输出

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

**用途**: 
- 如果存在，优先从此文件提取汇总数据
- 作为 timing.rpt / power.rpt / area.rpt 的补充或替代

---

### 2.3 输入验证规则

系统启动时会验证:

1. **目录存在性**: `reports/` 目录必须存在
2. **必需文件**: `timing.rpt`, `power.rpt`, `area.rpt` 至少一个存在
3. **文件可读性**: 所有文件必须可读
4. **格式有效性**: 能够解析出至少一个有效指标

**错误处理**:
- 缺少必需文件 → 报错并列出缺失文件
- 解析失败 → 报警告，该指标显示为 "N/A"
- 部分解析成功 → 继续，显示可用数据

---

## 3. 中间数据格式 (JSON Schema)

解析后的数据会转换为标准 JSON 格式 (可选输出):

```json
{
  "design": "gcd",
  "flow": "openroad",
  "timestamp": "2026-05-28T22:00:00Z",
  "timing": {
    "wns": -0.03,
    "tns": -0.30,
    "setup_violations": 11,
    "hold_violations": 0,
    "critical_paths": [
      {
        "startpoint": "dpath.a_reg.out[9]$_DFFE_PP_",
        "endpoint": "resp_msg[10]",
        "slack": -0.03,
        "path_group": "core_clock",
        "path_type": "max"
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
    "sequential_count": 4384
  }
}
```

---

## 4. 输出规范

### 4.1 输出格式

**单文件 HTML**: `dashboard.html`

**特性**:
- 完全自包含 (所有 CSS/JS/数据内联)
- 无需服务器，双击即可在浏览器打开
- 可通过邮件/IM 分享
- 文件大小 < 2MB

### 4.2 Dashboard 页面结构

```
┌─────────────────────────────────────────┐
│  OpenROAD PPA Dashboard - [design_name] │
├─────────────────────────────────────────┤
│  [Overview] [Timing] [Power] [Area]     │  ← Tab 导航
├─────────────────────────────────────────┤
│                                         │
│  页面内容区域                            │
│                                         │
└─────────────────────────────────────────┘
```

### 4.3 各页面内容

#### 4.3.1 Overview 页面

**布局**: 4 个 Metric Cards + 1 个汇总图表

```
┌──────────┬──────────┬──────────┬──────────┐
│   WNS    │   TNS    │  Power   │   Area   │
│  -0.03ns │  -0.30ns │  3.5mW   │ 91250um² │
│  [icon]  │  [icon]  │  [icon]  │  [icon]  │
└──────────┴──────────┴──────────┴──────────┘

┌─────────────────────────────────────────┐
│  PPA Summary Chart                      │
│  (Bar chart: WNS, Power, Area)         │
└─────────────────────────────────────────┘
```

**Metric Card 颜色规则**:
- WNS/TNS: 
  - 绿色: slack ≥ 0
  - 红色: slack < 0
- Power: 蓝色
- Area: 紫色

---

#### 4.3.2 Timing 页面

**内容**:
1. **Timing Summary Cards**
   - WNS
   - TNS
   - Setup Violations
   - Hold Violations

2. **Critical Paths Table**
   - 列: Startpoint | Endpoint | Slack | Path Group | Path Type
   - 功能: 排序、搜索、分页
   - 高亮: slack < 0 的行标红

**表格示例**:
```
Startpoint                      | Endpoint        | Slack   | Path Group  | Type
--------------------------------|-----------------|---------|-------------|------
dpath.a_reg.out[9]$_DFFE_PP_   | resp_msg[10]    | -0.03ns | core_clock  | max
dpath.a_reg.out[11]$_DFFE_PP_  | dpath.b_reg...  |  0.00ns | core_clock  | max
```

---

#### 4.3.3 Power 页面

**内容**:
1. **Power Summary Cards**
   - Total Power
   - Internal Power
   - Switching Power
   - Leakage Power

2. **Power Breakdown Chart**
   - 类型: Stacked Bar Chart 或 Pie Chart
   - 分类: Sequential / Combinational / Clock
   - 显示: 绝对值 (W) + 百分比

**图表示例**:
```
Power Breakdown
┌─────────────────────────────────────┐
│ Sequential    ████░░░░░░░░  18.6%   │
│ Combinational ████████████  73.2%   │
│ Clock         ██░░░░░░░░░░   8.1%   │
└─────────────────────────────────────┘
```

---

#### 4.3.4 Area 页面

**内容**:
1. **Area Summary Cards**
   - Total Area
   - Instance Count
   - Buffer Count
   - Sequential Count

2. **Area Breakdown** (如果有 per-module 数据)
   - 表格或图表显示各模块面积占比

---

### 4.4 交互功能

**v0.1 支持**:
- Tab 切换
- 表格排序
- 表格搜索/过滤
- 响应式布局 (桌面/平板/手机)

**v0.1 不支持**:
- 多 run 对比
- 历史趋势
- 导出 PDF
- 自定义主题

---

## 5. 使用示例

### 5.1 基本用法

```bash
# 1. 准备输入文件
mkdir -p reports
cp /path/to/openroad/6_finish.rpt reports/timing.rpt
cp /path/to/openroad/power.rpt reports/power.rpt
cp /path/to/openroad/metrics.rpt reports/metrics.rpt

# 2. 生成 dashboard
orpt html reports/ --out dashboard.html

# 3. 打开查看
open dashboard.html  # macOS
xdg-open dashboard.html  # Linux
```

### 5.2 可选: 输出中间 JSON

```bash
# 先解析成 JSON (用于调试或其他工具)
orpt parse reports/ --out ppa.json

# 从 JSON 生成 HTML
orpt html --input ppa.json --out dashboard.html
```

---

## 6. 错误处理

### 6.1 输入错误

| 错误类型 | 行为 | 输出 |
|---------|------|------|
| 目录不存在 | 报错退出 | `Error: Directory 'reports/' not found` |
| 所有必需文件缺失 | 报错退出 | `Error: No valid report files found` |
| 部分文件缺失 | 警告继续 | `Warning: power.rpt not found, power metrics unavailable` |
| 解析失败 | 警告继续 | `Warning: Failed to parse WNS from timing.rpt` |

### 6.2 Dashboard 显示

缺失数据在 dashboard 中显示为:
- Metric Cards: `N/A`
- 图表: 隐藏或显示 "Data not available"
- 表格: 空表格 + 提示信息

---

## 7. 扩展性考虑

### 7.1 v0.2 可能支持

1. **多 corner 支持**
   ```
   reports/
   ├── typical/
   │   ├── timing.rpt
   │   ├── power.rpt
   │   └── area.rpt
   └── worst/
       ├── timing.rpt
       └── power.rpt
   ```

2. **多 run 对比**
   ```bash
   orpt diff run1/reports run2/reports --out diff.html
   ```

3. **更多报告类型**
   - Congestion
   - DRC violations
   - Antenna violations

### 7.2 Schema 扩展点

当前 schema 预留扩展:
- `timing` 可扩展为 `dict[corner, TimingSummary]`
- `power` 可扩展为 `dict[corner, PowerSummary]`
- 可添加 `congestion`, `drc`, `antenna` 等新字段

---

## 8. 技术栈确认

| 层级 | 技术选型 | 版本要求 |
|-----|---------|---------|
| CLI | Python + Typer | Python 3.11+ |
| Schema | Pydantic | 2.x |
| Parser | Python regex + pathlib | - |
| Frontend | React + TypeScript | React 18+ |
| Build | Vite | 5.x |
| Styling | Tailwind CSS | 3.x |
| Charts | Recharts | 2.x |
| Tables | TanStack Table | 8.x |
| Single-file | vite-plugin-singlefile | latest |
| Package | uv (Python) + pnpm (Node) | - |
| Test | pytest | 8.x |

---

## 9. 验收标准

v0.1 完成的定义:

- [ ] 能解析真实的 OpenROAD timing/power/area 报告
- [ ] 生成单文件 HTML dashboard
- [ ] Dashboard 包含 Overview/Timing/Power/Area 四个页面
- [ ] 所有 metric cards 正确显示
- [ ] Critical paths 表格可排序/搜索
- [ ] Power breakdown 图表正确渲染
- [ ] 在 Chrome/Firefox/Safari 中正常显示
- [ ] 有至少 1 个真实 example (gcd)
- [ ] README 包含完整使用说明
- [ ] 通过 pytest 测试 (覆盖率 > 80%)

---

**文档版本**: v0.1  
**最后更新**: 2026-05-28  
**作者**: fusang
