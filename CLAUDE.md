# OpenROAD PPA Dashboard - 项目指南

## 项目概述

这是一个将 OpenROAD/ORFS 报告文件解析并渲染成交互式 HTML dashboard 的工具。

## 重要规则

### OpenROAD 知识查询

**每次遇到与 OpenROAD 相关的问题，不要猜测，必须通过检索 `/home/young/eda/eda-knowledge/openroad/` 目录获取准确信息。**

相关知识库文件：
- `00-INDEX.md` - 模块索引和命令映射
- `01-core-io.md` - 文件读写和度量命令
- `06-timing-sta.md` - Timing/STA 报告命令
- `orfs-flow-deep-dive.md` - ORFS 流程详解
- `openroad-tcl-commands.md` - Tcl 命令速查

### 开发原则

1. **基于真实数据**: 所有 parser 必须基于真实的 OpenROAD 报告文件开发
2. **优先支持 ORFS**: 优先支持 OpenROAD-flow-scripts 的标准输出格式
3. **解析失败不阻塞**: 部分解析失败时继续，缺失数据显示为 "N/A"
4. **测试驱动**: 每个 parser 必须有对应的 pytest 测试和 golden file

## 技术栈

- **Backend**: Python 3.11+, Typer, Pydantic
- **Frontend**: React 18+, TypeScript, Vite, Tailwind CSS
- **Charts**: Recharts
- **Tables**: TanStack Table
- **Package**: uv (Python), pnpm (Node)
- **Test**: pytest

## 文档

- `SPEC_v2.md` - 完整的输入输出规范
- `README.md` - 用户使用文档

## 开发流程

1. 先读 `SPEC_v2.md` 了解输入输出格式
2. 遇到 OpenROAD 问题时检索 `/home/young/eda/eda-knowledge/openroad/`
3. 基于真实报告文件开发 parser
4. 为每个 parser 编写 pytest 测试
5. 前端开发时确保响应式布局和交互功能

## 示例数据

真实的 OpenROAD 报告文件位于：
- `/home/young/eda/OpenROAD-flow-scripts/flow/reports/nangate45/gcd/base/`
- `/home/young/eda/sta_idea/runs/calib_jpeg_default/jpeg_nangate45_postroute_seed0/jpeg_nangate45_baseline/`
