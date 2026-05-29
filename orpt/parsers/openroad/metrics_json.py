"""Parse ORFS metrics.json - the structured key-value report."""
from __future__ import annotations

import json
from pathlib import Path

from orpt.schema.report import AreaSummary, MetricProvenance, PowerSummary, TimingSummary


def parse_metrics_json(path: Path) -> dict:
    """Read metrics.json and return parsed timing/power/area dicts with provenance."""
    raw = json.loads(path.read_text())
    prefix = _detect_prefix(raw)
    fname = path.name

    timing = _extract_timing(raw, prefix, fname)
    power = _extract_power(raw, prefix, fname)
    area = _extract_area(raw, prefix, fname)

    return {
        "timing": timing,
        "power": power,
        "area": area,
    }


def _detect_prefix(raw: dict) -> str:
    """Detect the prefix used in keys (e.g. 'finish__', 'route__')."""
    for stage in ("finish", "route", "cts", "place", "floorplan"):
        if any(k.startswith(f"{stage}__") for k in raw):
            return f"{stage}__"
    return ""


def _get(raw: dict, prefix: str, key: str, default=None):
    """Get value with prefix, fall back to no prefix."""
    if (full := f"{prefix}{key}") in raw:
        return raw[full]
    return raw.get(key, default)


def _extract_timing(raw: dict, prefix: str, fname: str) -> TimingSummary:
    fmax_hz = _get(raw, prefix, "timing__fmax")
    fmax_mhz = fmax_hz / 1e6 if fmax_hz else None

    prov = {}
    if _get(raw, prefix, "timing__setup__ws") is not None:
        prov["wns"] = MetricProvenance(source_file=fname, source_key=f"{prefix}timing__setup__ws")
    if _get(raw, prefix, "timing__setup__tns") is not None:
        prov["tns"] = MetricProvenance(source_file=fname, source_key=f"{prefix}timing__setup__tns")
    if fmax_hz is not None:
        prov["fmax"] = MetricProvenance(source_file=fname, source_key=f"{prefix}timing__fmax")

    return TimingSummary(
        wns=_get(raw, prefix, "timing__setup__ws"),
        tns=_get(raw, prefix, "timing__setup__tns"),
        worst_slack=_get(raw, prefix, "timing__setup__ws"),
        setup_violations=_get(raw, prefix, "timing__drv__setup_violation_count", 0) or 0,
        hold_violations=_get(raw, prefix, "timing__drv__hold_violation_count", 0) or 0,
        fmax=fmax_mhz,
        provenance=prov,
    )


def _extract_power(raw: dict, prefix: str, fname: str) -> PowerSummary:
    prov = {}
    if _get(raw, prefix, "power__total") is not None:
        prov["total"] = MetricProvenance(source_file=fname, source_key=f"{prefix}power__total")

    return PowerSummary(
        total=_get(raw, prefix, "power__total"),
        internal=_get(raw, prefix, "power__internal__total"),
        switching=_get(raw, prefix, "power__switching__total"),
        leakage=_get(raw, prefix, "power__leakage__total"),
        unit="W",
        provenance=prov,
    )


def _extract_area(raw: dict, prefix: str, fname: str) -> AreaSummary:
    seq = _get(raw, prefix, "design__instance__count__class:sequential_cell")
    bufs_repair = _get(raw, prefix, "design__instance__count__class:timing_repair_buffer", 0) or 0
    bufs_clk = _get(raw, prefix, "design__instance__count__class:clock_buffer", 0) or 0
    buf_count = bufs_repair + bufs_clk if (bufs_repair or bufs_clk) else None

    prov = {}
    if _get(raw, prefix, "design__instance__area") is not None:
        prov["total"] = MetricProvenance(source_file=fname, source_key=f"{prefix}design__instance__area")

    return AreaSummary(
        total=_get(raw, prefix, "design__instance__area"),
        unit="um^2",
        instance_count=_get(raw, prefix, "design__instance__count"),
        buffer_count=buf_count,
        sequential_count=seq,
        utilization=_get(raw, prefix, "design__instance__utilization"),
        provenance=prov,
    )
