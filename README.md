# orpt — OpenROAD PPA Dashboard

[![CI](https://github.com/fusang991/openroad_show/actions/workflows/ci.yml/badge.svg)](https://github.com/fusang991/openroad_show/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/orpt)](https://pypi.org/project/orpt/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Parse OpenROAD/ORFS reports and render a self-contained HTML dashboard.

```bash
orpt html ./reports --out dashboard.html
```

One file. Email it. Done.

## What's New (v0.3)

**ðŸŽ¯ From Summary to Diagnosis** — v0.3 transforms the dashboard from a "glowing Excel" into a real diagnostic tool.

**Enhanced Critical Paths Table**:
- Direct delay values (Cell/Net in ns) instead of percentages
- Max Fanout column with red highlighting for high fanout (>15)
- Dominant Delay badges: Routing / Logic / Balanced
- Logic Levels to identify deep logic paths

**Automatic Diagnosis & Recommendations**:
- Every path gets AI-generated diagnostic insights
- Specific optimization suggestions based on path characteristics:
  - Logic-dominated + deep path â†? "Consider: logic restructuring, retiming, or pipelining"
  - Routing-dominated + high fanout â†? "Consider: buffer insertion, fanout optimization"
  - Balanced â†? "Consider: fine-tuning cell sizing and placement"
- Severity assessment: Critical vs Minor violations

**Path Detail Enhancements**:
- New "Diagnosis & Recommendations" section with actionable advice
- Visual hierarchy: blue box for diagnosis, yellow for analysis
- Max fanout and dominant delay prominently displayed

---

## What's in v0.2

**UI Improvements**:
- WNS/TNS display with fixed 3 decimals + consistent "ns" units
- Fmax labeled as "Estimated Fmax" with clock source attribution
- Clickable violation cards that jump to filtered timing paths
- Timing path filters: All / Violated Only / Setup (MAX) / Hold (MIN)
- Power unified to mW display (no more mixed W/mW/µW)
- Parse Quality panel showing which source files were used

**Provenance Tracking (P1)**:
- Every metric tracks its source file and key
- Hover over metric cards to see where data came from
- "Estimated" flag for derived metrics (e.g., Fmax from clock period)

**Run Comparison (P2)**:
- New `orpt diff` command compares baseline vs current
- Delta table with absolute + percentage changes
- Color-coded: red = regression, green = improvement

## What it does

Takes the report files OpenROAD produces — `6_finish.rpt`, `metrics.json`, or hand-rolled `metrics.rpt` / `timing.rpt` / `power.rpt` / `area.rpt` — and renders a single `dashboard.html` with:

- **Overview tab**: WNS / TNS / power / area cards, setup/hold violation counts, Fmax, instance count, power breakdown by cell group (stacked bar + table)
- **Timing Paths tab**: critical paths table with sort, search, and violation highlighting

The output is a single HTML file with all CSS/JS/data inlined. No web server, no build step at the user's machine. Double-click to open.

## Install

```bash
pip install orpt
```

Or from source:

```bash
git clone https://github.com/fusang991/openroad_show.git
cd openroad_show
pip install -e ".[dev]"
```

Requires Python 3.11+.

## Use

### From an ORFS run

```bash
cd OpenROAD-flow-scripts/flow
make DESIGN_CONFIG=designs/nangate45/gcd/config.mk finish

orpt html logs/nangate45/gcd/base --out dashboard.html
# or
orpt html reports/nangate45/gcd/base --out dashboard.html
```

orpt looks for these files in the directory you point it at:

| File | What it gives | Priority |
|------|---------------|----------|
| `metrics.json` (or `*report*.json` from ORFS) | WNS, TNS, vios, fmax, total power, area, utilization | highest — structured |
| `6_finish.rpt` (or `*finish*.rpt`) | Power breakdown by group, critical paths, clock skew detail | required for breakdown + paths |
| `metrics.rpt` | key=value summary as fallback | fallback |
| `timing.rpt` / `power.rpt` / `area.rpt` | hand-rolled per-tool outputs | fallback |

It merges what it finds. Missing fields stay as `N/A` in the dashboard rather than failing the run.

### Just parse to JSON

```bash
orpt parse ./reports --out ppa.json
orpt html --input ppa.json --out dashboard.html
```

Useful when you want to script around the parsed data, or render the dashboard on a different machine than the one with the reports.

### Compare two runs

```bash
orpt diff baseline_reports/ current_reports/ --out diff.html
```

Generates a comparison dashboard showing:
- WNS/TNS/Power/Area deltas with absolute + percentage changes
- Color-coded: red = worse, green = better
- Violation count changes
- Side-by-side source file info

Example use case: compare before/after ECO, or different synthesis strategies.

## Example

Real `gcd` run from OpenROAD-flow-scripts is checked in at `examples/gcd/`:

```bash
orpt html examples/gcd --out gcd_dashboard.html
```

Produces ~18 KB of HTML. WNS = -0.03 ns, 11 setup violations, 970 instances, full power breakdown across Sequential / Combinational / Clock / Macro / Pad.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, testing, and release notes.

```bash
pip install -e ".[dev]"
pytest -v
```

Project layout:

```
orpt/
â”œâ”€â”€ cli.py                    # Typer CLI: parse, html
â”œâ”€â”€ html_render.py            # inject PPA JSON into template
â”œâ”€â”€ templates/dashboard.html  # self-contained dashboard (Tailwind + Chart.js via CDN)
â”œâ”€â”€ schema/report.py          # Pydantic models
â””â”€â”€ parsers/openroad/
    â”œâ”€â”€ collect.py            # orchestrator, picks files, merges results
    â”œâ”€â”€ metrics_json.py       # parses ORFS metrics JSON
    â”œâ”€â”€ finish_rpt.py         # parses 6_finish.rpt sections
    â””â”€â”€ metrics_rpt.py        # parses key=value metrics.rpt
tests/
â”œâ”€â”€ fixtures/                 # real gcd report + metrics
â””â”€â”€ test_*.py                 # parser golden-file tests
examples/gcd/                 # real gcd run + generated dashboard.html
```

## Design notes

**Why a single HTML file with CDN libraries** — The user-facing requirement is one file you can email. Tailwind via `cdn.tailwindcss.com` and Chart.js via jsDelivr keep the template ~10 KB and the final output ~20 KB while still giving real interactivity (sortable tables, live search, animated charts). A React+Vite build with `vite-plugin-singlefile` would produce a similar artifact at higher build complexity; the CDN path avoids needing Node on the user's box.

**Why merge metrics.json and 6_finish.rpt** — `metrics.json` has precise numbers (e.g. WNS = -0.0346491 instead of the rounded -0.03 in the text report) but lacks power breakdown by cell group and critical paths. The text report has those. Merging gives both precision and detail.

**Why parsing failures don't abort** — Real OpenROAD setups have inconsistent report shapes across versions and platforms. We collect what we can, surface warnings, and render `N/A` for missing fields.

## Status

**v0.3** — Diagnostic intelligence added:
- âœ? Enhanced critical paths table with Cell/Net delays, Logic Levels, Max Fanout, Dominant Delay
- âœ? Automatic diagnosis and optimization recommendations for every path
- âœ? Path detail drawer with actionable insights
- âœ? High fanout warning (>15) with red highlighting

**v0.2** — All requested improvements implemented:
- âœ? Issue #1-6: Units, Fmax labeling, clickable violations, filters, setup/hold split, mW display
- âœ? P0: Parse Quality panel with source file status
- âœ? P1: Provenance tracking with hover tooltips
- âœ? P2: Run diff command with delta dashboard

**Next (v0.4 candidates)**:
- Multi-run trend analysis (WNS/TNS/Fmax over time)
- Path grouping by module/endpoint
- Endpoint hotspot analysis (which endpoints have most violations)
- Multi-corner support (typical/worst/best)
