"""Parse OpenROAD/ORFS 6_finish.rpt - the human-readable text report.

Focus: extracts data not available in metrics.json:
- Power breakdown by cell group (Sequential/Combinational/Clock/...)
- Critical timing paths (with elements, cell/net delay, logic levels)
- Detailed clock skew per clock
"""
from __future__ import annotations

import re
from pathlib import Path

from orpt.schema.report import (
    ClockSkew,
    CriticalPath,
    MetricProvenance,
    PathElement,
    PowerBreakdown,
    PowerSummary,
    TimingSummary,
)

SECTION_RE = re.compile(r"^={70,}\s*$", re.MULTILINE)


def parse_finish_rpt(path: Path) -> dict:
    """Parse 6_finish.rpt by splitting into sections."""
    text = path.read_text()
    sections = _split_sections(text)
    fname = path.name

    timing = _extract_timing(sections, fname)
    power = _extract_power(sections, fname)

    return {"timing": timing, "power": power}


def _split_sections(text: str) -> list[tuple[str, str]]:
    """Split report into (title, body) tuples."""
    parts = SECTION_RE.split(text)
    sections: list[tuple[str, str]] = []

    i = 0
    while i < len(parts):
        block = parts[i].strip()
        if not block:
            i += 1
            continue

        lines = block.splitlines()
        title = ""
        body_start = 0
        for j, line in enumerate(lines):
            if line.strip().startswith("finish "):
                title = line.strip()
                body_start = j + 1
                break

        if title:
            body = "\n".join(lines[body_start:]).strip()
            body = re.sub(r"^-{20,}\s*$", "", body, flags=re.MULTILINE).strip()
            sections.append((title, body))
        i += 1

    return sections


def _extract_timing(sections: list[tuple[str, str]], fname: str) -> TimingSummary:
    summary = TimingSummary()
    prov = {}

    for title, body in sections:
        if "report_wns" in title:
            if m := re.search(r"wns\s+\S+\s+([-\d.eE+]+)", body):
                summary.wns = float(m.group(1))
                prov["wns"] = MetricProvenance(source_file=fname, source_key="report_wns")
        elif "report_tns" in title:
            if m := re.search(r"tns\s+\S+\s+([-\d.eE+]+)", body):
                summary.tns = float(m.group(1))
                prov["tns"] = MetricProvenance(source_file=fname, source_key="report_tns")
        elif "report_worst_slack" in title:
            if m := re.search(r"worst slack\s+\S+\s+([-\d.eE+]+)", body):
                summary.worst_slack = float(m.group(1))
        elif title.endswith("setup_violation_count"):
            if m := re.search(r"setup violation count\s+(\d+)", body):
                summary.setup_violations = int(m.group(1))
        elif title.endswith("hold_violation_count"):
            if m := re.search(r"hold violation count\s+(\d+)", body):
                summary.hold_violations = int(m.group(1))
        elif "report_clock_min_period" in title:
            if m := re.search(r"period_min\s*=\s*([\d.eE+-]+).*fmax\s*=\s*([\d.eE+-]+)", body):
                summary.clock_period_min = float(m.group(1))
                summary.fmax = float(m.group(2))
                prov["fmax"] = MetricProvenance(source_file=fname, source_key="report_clock_min_period", estimated=True)
        elif "report_clock_skew" in title:
            summary.clock_skews.extend(_parse_clock_skew(body))
        elif "report_checks -path_delay max" in title or "report_checks -path_delay min" in title:
            paths = _parse_critical_paths(body, start_id=len(summary.critical_paths) + 1)
            summary.critical_paths.extend(paths)

    summary.provenance = prov
    return summary


def _parse_clock_skew(body: str) -> list[ClockSkew]:
    skews: list[ClockSkew] = []
    current_clock: str | None = None
    src_lat: float | None = None
    tgt_lat: float | None = None

    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("Clock "):
            if current_clock:
                skews.append(ClockSkew(
                    clock_name=current_clock,
                    source_latency=src_lat,
                    target_latency=tgt_lat,
                ))
            current_clock = stripped[len("Clock "):].strip()
            src_lat = tgt_lat = None
        elif "source latency" in stripped:
            if m := re.match(r"\s*([-\d.eE+]+)\s+source latency", line):
                src_lat = float(m.group(1))
        elif "target latency" in stripped:
            if m := re.match(r"\s*([-\d.eE+]+)\s+target latency", line):
                tgt_lat = float(m.group(1))
        elif "setup skew" in stripped:
            if m := re.match(r"\s*([-\d.eE+]+)\s+setup skew", line):
                if current_clock:
                    skews.append(ClockSkew(
                        clock_name=current_clock,
                        setup_skew=float(m.group(1)),
                        source_latency=src_lat,
                        target_latency=tgt_lat,
                    ))
                    current_clock = None

    if current_clock and not any(s.clock_name == current_clock for s in skews):
        skews.append(ClockSkew(
            clock_name=current_clock,
            source_latency=src_lat,
            target_latency=tgt_lat,
        ))
    return skews


PATH_BLOCK_RE = re.compile(
    r"Startpoint:\s*(?P<sp>.+?)\n"
    r"(?P<sp_clk_line>\s+\(.+?\)\n)?"
    r"\s*Endpoint:\s*(?P<ep>.+?)\n"
    r"(?P<ep_clk_line>\s+\(.+?\)\n)?"
    r"\s*Path Group:\s*(?P<pg>\S+).*?\n"
    r"\s*Path Type:\s*(?P<pt>\S+).*?\n"
    r"(?P<rest>.*?)(?=\n\s*Startpoint:|\Z)",
    re.DOTALL,
)

# Match clock annotation: "(rising edge-triggered flip-flop clocked by core_clock)"
# or "(output port clocked by core_clock)"
CLOCK_ANNOT_RE = re.compile(r"clocked by\s+(\S+?)[\s)]")

# Path element row formats - both formats produce groups for delay, time, transition, name, cell_type
# Format A (detailed):  "  Fanout    Cap  Slew  Delay  Time  ^/v name (CELL_TYPE)"
ROW_DETAILED_RE = re.compile(
    r"^\s*(?P<fanout>\d+)?\s+(?P<cap>[\d.eE+-]+)?\s+(?P<slew>[\d.eE+-]+)\s+"
    r"(?P<delay>[\d.eE+-]+)\s+(?P<time>[\d.eE+-]+)\s+"
    r"(?P<trans>[\^v])\s+(?P<name>\S+)\s+\((?P<cell>[A-Za-z][\w]*)\)\s*$"
)

# Format B (simple):  "  Delay  Time  ^/v name (CELL_TYPE)"
ROW_SIMPLE_RE = re.compile(
    r"^\s*(?P<delay>[\d.eE+-]+)\s+(?P<time>[\d.eE+-]+)\s+"
    r"(?P<trans>[\^v])\s+(?P<name>\S+)\s+\((?P<cell>[A-Za-z][\w]*)\)\s*$"
)

# Net row: "                                    netname (net)"
NET_ROW_RE = re.compile(r"^\s+(?P<name>\S+)\s+\(net\)\s*$")


def _parse_path_elements(rest: str) -> list[PathElement]:
    """Parse the path body into a list of PathElement objects.

    The body has two halves: data arrival path and clock-required path.
    We only care about the arrival half (before "data arrival time").

    For the simple gcd-style format (no fanout/cap/slew columns), we attribute
    incremental delays to either the cell pin transition (cell delay) or to the
    net preceding it (net delay). We approximate by treating delays on output
    pins (/Z, /Q, /ZN, /Y, /S, /CO, /S, etc.) as cell delays, and delays on
    input pins (/A, /B, /D, /CK, /CI, /B1, /B2, etc.) as net delays.
    """
    arrival_idx = rest.find("data arrival time")
    body = rest[:arrival_idx] if arrival_idx > 0 else rest

    elements: list[PathElement] = []

    # Common output pin suffixes
    OUTPUT_PINS = ("/Z", "/Q", "/ZN", "/Y", "/S", "/CO", "/QN", "/SN", "/CON")
    # Pin endings that indicate this is an input (so delay is from preceding net)
    INPUT_PINS = ("/A", "/B", "/D", "/CK", "/CI", "/I", "/E", "/EN", "/SE", "/SI")

    for line in body.splitlines():
        if not line.strip():
            continue
        if "clock " in line and ("rise edge" in line or "fall edge" in line):
            continue
        if "clock source latency" in line or "clock network delay" in line:
            continue
        if "clock reconvergence" in line or "library setup time" in line:
            continue
        if "library hold time" in line or "input external delay" in line:
            continue

        m = ROW_DETAILED_RE.match(line)
        if m:
            elements.append(PathElement(
                kind="cell",
                name=m.group("name"),
                cell_type=m.group("cell"),
                delay=float(m.group("delay")),
                time=float(m.group("time")),
                slew=float(m.group("slew")) if m.group("slew") else None,
                cap=float(m.group("cap")) if m.group("cap") else None,
                fanout=int(m.group("fanout")) if m.group("fanout") else None,
                transition=m.group("trans"),
            ))
            continue

        m = ROW_SIMPLE_RE.match(line)
        if m:
            name = m.group("name")
            cell_type = m.group("cell")
            # Skip primary input ports masquerading as cells: "clk (in)" etc.
            if cell_type.lower() in ("in", "out", "inout"):
                continue
            delay = float(m.group("delay"))
            time = float(m.group("time"))

            # Classify cell-pin delay vs net delay (simple format heuristic)
            kind = "cell"
            if any(name.endswith(p) for p in INPUT_PINS):
                # Delay attributed to the net feeding this input pin
                kind = "net"

            elements.append(PathElement(
                kind=kind,
                name=name,
                cell_type=cell_type if kind == "cell" else None,
                delay=delay,
                time=time,
                transition=m.group("trans"),
            ))
            continue

        m = NET_ROW_RE.match(line)
        if m and elements:
            elements.append(PathElement(
                kind="net",
                name=m.group("name"),
                delay=0.0,
                time=elements[-1].time,
            ))
            continue

    return elements


def _compute_delay_breakdown(elements: list[PathElement]) -> tuple[float, float, int, int]:
    """Return (cell_delay, net_delay, logic_levels, max_fanout).

    Logic levels = number of unique non-clock combinational cells in the path.
    Counted by output-pin transitions on combinational cells (excludes clock buffers
    and the launching/capturing FFs).
    max_fanout = maximum fanout value found in any path element.
    """
    cell_delay = 0.0
    net_delay = 0.0
    seen_cells: set[str] = set()
    max_fanout = 0

    clock_prefixes = ("CLKBUF", "CLKINV", "CLKGATE", "CLKAND", "CLKMUX")
    seq_prefixes = ("DFFR", "DFFE", "DFF", "LATCH", "DLAT", "SDFF")

    for el in elements:
        if el.kind == "cell":
            cell_delay += el.delay
            ct = (el.cell_type or "").upper()
            is_clock_cell = any(ct.startswith(p) for p in clock_prefixes)
            is_seq_cell = any(ct.startswith(p) for p in seq_prefixes)
            # Only count cell instances (not pins). Instance = name without trailing /pin.
            inst = el.name.rsplit("/", 1)[0] if "/" in el.name else el.name
            if not is_clock_cell and not is_seq_cell and inst not in seen_cells:
                seen_cells.add(inst)
            # Track max fanout
            if el.fanout is not None:
                max_fanout = max(max_fanout, el.fanout)
        elif el.kind == "net":
            net_delay += el.delay

    return cell_delay, net_delay, len(seen_cells), max_fanout


def _classify_bottleneck(
    cell_delay: float, net_delay: float, logic_levels: int
) -> str:
    """Deterministic rule-based bottleneck classification."""
    total = cell_delay + net_delay
    if total <= 0:
        return "unknown"

    cell_ratio = cell_delay / total
    net_ratio = net_delay / total

    if logic_levels > 10:
        return "deep-logic"
    if net_ratio > 0.5:
        return "net-dominated"
    if cell_ratio > 0.6:
        return "cell-dominated"
    return "balanced"


def _classify_dominant_delay(cell_delay: float, net_delay: float) -> str:
    """Classify whether routing or logic dominates the delay."""
    total = cell_delay + net_delay
    if total <= 0:
        return "unknown"

    net_ratio = net_delay / total

    if net_ratio > 0.55:
        return "routing-dominated"
    elif net_ratio < 0.35:
        return "logic-dominated"
    else:
        return "balanced"


def _generate_diagnosis(
    slack: float,
    cell_delay: float,
    net_delay: float,
    logic_levels: int,
    max_fanout: int,
    dominant_delay: str,
) -> str:
    """Generate human-readable diagnostic message with optimization suggestions."""
    total = cell_delay + net_delay
    if total <= 0:
        return "Insufficient delay information for diagnosis."

    suggestions = []

    # Analyze dominant delay type
    if dominant_delay == "routing-dominated":
        suggestions.append("Routing dominated.")
        if max_fanout > 15:
            suggestions.append(f"High fanout detected (max: {max_fanout}).")
            suggestions.append("Consider: buffer insertion, fanout optimization, or placement improvement.")
        else:
            suggestions.append("Consider: improving placement, reducing congestion, or optimizing clock tree.")

    elif dominant_delay == "logic-dominated":
        suggestions.append("Logic dominated.")
        if logic_levels > 10:
            suggestions.append(f"Deep logic path ({logic_levels} levels).")
            suggestions.append("Consider: logic restructuring, retiming, or pipelining.")
        else:
            suggestions.append("Consider: cell resizing, Vt swapping, or logic optimization.")

    else:  # balanced
        suggestions.append("Balanced cell and net delays.")
        if logic_levels > 8:
            suggestions.append(f"Moderate logic depth ({logic_levels} levels).")
            suggestions.append("Consider: incremental logic optimization and placement refinement.")
        else:
            suggestions.append("Consider: fine-tuning cell sizing and placement.")

    # Add slack-specific advice
    if slack < -0.1:
        suggestions.append("Critical violation: prioritize this path for optimization.")
    elif slack < 0:
        suggestions.append("Minor violation: may be fixable with local optimization.")

    return " ".join(suggestions)


def _parse_critical_paths(body: str, start_id: int = 1) -> list[CriticalPath]:
    paths: list[CriticalPath] = []
    next_id = start_id
    for m in PATH_BLOCK_RE.finditer(body):
        rest = m.group("rest")
        slack = None
        if sm := re.search(r"([-\d.eE+]+)\s+slack\s*\((MET|VIOLATED)\)", rest):
            slack = float(sm.group(1))
        if slack is None:
            continue

        arrival = required = None
        if am := re.search(r"([\d.eE+-]+)\s+data arrival time", rest):
            arrival = float(am.group(1))
        if rm := re.search(r"([\d.eE+-]+)\s+data required time", rest):
            required = float(rm.group(1))

        start_clock = end_clock = None
        if sp_clk := m.group("sp_clk_line"):
            if cm := CLOCK_ANNOT_RE.search(sp_clk):
                start_clock = cm.group(1)
        if ep_clk := m.group("ep_clk_line"):
            if cm := CLOCK_ANNOT_RE.search(ep_clk):
                end_clock = cm.group(1)

        elements = _parse_path_elements(rest)
        cell_delay, net_delay, logic_levels, max_fanout = _compute_delay_breakdown(elements)
        total_delay = cell_delay + net_delay if (cell_delay or net_delay) else arrival

        bottleneck = _classify_bottleneck(cell_delay, net_delay, logic_levels)
        dominant_delay = _classify_dominant_delay(cell_delay, net_delay)
        diagnosis = _generate_diagnosis(
            slack, cell_delay, net_delay, logic_levels, max_fanout, dominant_delay
        )

        paths.append(CriticalPath(
            id=next_id,
            startpoint=m.group("sp").strip(),
            endpoint=m.group("ep").strip(),
            slack=slack,
            path_group=m.group("pg").strip(),
            path_type=m.group("pt").strip(),
            arrival_time=arrival,
            required_time=required,
            total_delay=total_delay,
            cell_delay=cell_delay if cell_delay > 0 else None,
            net_delay=net_delay if net_delay > 0 else None,
            logic_levels=logic_levels if logic_levels > 0 else None,
            max_fanout=max_fanout if max_fanout > 0 else None,
            start_clock=start_clock,
            end_clock=end_clock,
            elements=elements,
            bottleneck=bottleneck if (cell_delay or net_delay) else None,
            dominant_delay=dominant_delay if (cell_delay or net_delay) else None,
            diagnosis=diagnosis if (cell_delay or net_delay) else None,
        ))
        next_id += 1
    return paths


POWER_ROW_RE = re.compile(
    r"^(Sequential|Combinational|Clock|Macro|Pad|Total)\s+"
    r"([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)"
    r"(?:\s+([\d.]+)%)?",
    re.MULTILINE,
)


def _extract_power(sections: list[tuple[str, str]], fname: str) -> PowerSummary:
    for title, body in sections:
        if "report_power" not in title:
            continue

        breakdown: list[PowerBreakdown] = []
        total_internal = total_switching = total_leakage = total = None

        for m in POWER_ROW_RE.finditer(body):
            group = m.group(1)
            internal = float(m.group(2))
            switching = float(m.group(3))
            leakage = float(m.group(4))
            grp_total = float(m.group(5))
            pct = float(m.group(6)) if m.group(6) else 0.0

            if group == "Total":
                total_internal = internal
                total_switching = switching
                total_leakage = leakage
                total = grp_total
            else:
                breakdown.append(PowerBreakdown(
                    group=group,
                    internal=internal,
                    switching=switching,
                    leakage=leakage,
                    total=grp_total,
                    percentage=pct,
                ))

        prov = {}
        if total is not None:
            prov["total"] = MetricProvenance(source_file=fname, source_key="report_power")

        return PowerSummary(
            total=total,
            internal=total_internal,
            switching=total_switching,
            leakage=total_leakage,
            unit="W",
            breakdown=breakdown,
            provenance=prov,
        )

    return PowerSummary()
