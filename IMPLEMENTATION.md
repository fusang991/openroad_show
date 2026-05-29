# OpenROAD PPA Dashboard - Implementation Summary

## Completed Features

### Core v0.1 (Initial Release)
- ✅ Python parser for OpenROAD reports (6_finish.rpt, metrics.json, metrics.rpt)
- ✅ Pydantic schema for PPA data
- ✅ CLI: `orpt parse` and `orpt html`
- ✅ Self-contained HTML dashboard (Tailwind + Chart.js via CDN)
- ✅ 2 tabs: Overview + Timing Paths
- ✅ Power breakdown chart + table
- ✅ Critical paths table with sort/search
- ✅ 9 pytest tests (100% pass)
- ✅ Real gcd example from ORFS

### v0.2 Improvements (Current)

#### UI Fixes (Issues #1-6)
1. **Units consistency**: WNS/TNS show fixed 3 decimals + "ns" (not "nanoseconds")
2. **Fmax labeling**: "Estimated Fmax" with "Based on [clock_name]" subtitle
3. **Clickable violations**: Setup/Hold violation cards jump to timing tab with filters
4. **Timing filters**: All / Violated Only / Setup (MAX) / Hold (MIN) buttons
5. **Setup/Hold separation**: Filter buttons separate setup from hold paths
6. **Power units**: Unified to mW display, `<0.001 mW` for tiny values

#### P0: Parse Quality Panel
- Shows which source files were parsed (✓ status)
- Displays warnings if any parsing failed
- Located at bottom of Overview tab

#### P1: Report Provenance
- Schema: `MetricProvenance` tracks `source_file`, `source_key`, `estimated` flag
- Parsers: All parsers record provenance for each metric
- Dashboard: Metric cards show "ⓘ source" tooltip on hover
- Example: WNS from `6_finish.rpt/report_wns`, Fmax marked as `estimated=True`

#### P2: Run Diff
- New CLI command: `orpt diff <baseline> <current> --out diff.html`
- Computes deltas: absolute + percentage changes
- Diff dashboard: comparison table with color-coded deltas
  - Red = regression (worse)
  - Green = improvement (better)
- Metrics: WNS, TNS, Setup/Hold violations, Power, Area, Instance count

## File Sizes
- Single-run dashboard: 23.8 KB
- Diff dashboard: 14.0 KB
- Both are self-contained HTML (no external dependencies at runtime)

## Test Coverage
- 9 pytest tests covering:
  - metrics.json parsing
  - 6_finish.rpt parsing (timing, power, critical paths, clock skew)
  - End-to-end orchestrator
  - Error handling
- All tests pass in 0.11s

## Architecture Decisions

### Why CDN libraries instead of React+Vite build?
- Final output is single HTML anyway
- Avoids Node/pnpm dependency on user's machine
- Tailwind + Chart.js via CDN = 10 KB overhead
- User gets same UX (interactive dashboard) without build step

### Why provenance tracking?
- EDA users need to know where numbers come from
- Builds trust in the tool
- Helps debug when metrics look wrong
- Minimal overhead (just dict of metadata)

### Why diff as separate command?
- Different use case than single-run dashboard
- Cleaner UX (dedicated comparison table)
- Easier to extend (future: multi-run trends)

## Usage Examples

### Single run
```bash
orpt html examples/gcd --out dashboard.html
```

### Parse to JSON
```bash
orpt parse examples/gcd --out ppa.json
orpt html --input ppa.json --out dashboard.html
```

### Compare runs
```bash
orpt diff baseline/ current/ --out diff.html
```

## Next Steps (v0.3 candidates)
- Multi-corner support (typical/worst/best in one dashboard)
- Per-module area breakdown (if report_cell_usage available)
- Historical trends (multi-run time series charts)
- DRC/antenna violation integration
- Export to CSV/JSON for scripting

## Lessons Learned

1. **Start with real data**: Used actual ORFS gcd reports from day 1
2. **Pragmatic tech choices**: CDN libraries > full build chain for this use case
3. **Incremental delivery**: v0.1 shipped basic dashboard, v0.2 added polish
4. **Test with golden files**: Parser tests use real fixture data
5. **User feedback drives features**: All v0.2 improvements came from user review

## Metrics
- Lines of Python: ~1200
- Lines of HTML/JS: ~800
- Development time: 1 session
- Test coverage: 9 tests, 100% pass rate
- Real-world validation: gcd design from OpenROAD-flow-scripts
