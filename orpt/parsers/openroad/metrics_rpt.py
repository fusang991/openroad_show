"""Parse legacy key-value metrics.rpt format."""
from __future__ import annotations

from pathlib import Path

from orpt.schema.report import AreaSummary, PowerSummary, TimingSummary


def parse_metrics_rpt(path: Path) -> dict:
    """Parse `key value` line format."""
    raw: dict[str, float] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            try:
                raw[parts[0]] = float(parts[1])
            except ValueError:
                pass

    timing = TimingSummary(
        wns=raw.get("wns"),
        tns=raw.get("tns"),
        worst_slack=raw.get("worst_slack"),
        setup_violations=int(raw.get("setup_violation_count", 0)),
        hold_violations=int(raw.get("hold_violation_count", 0)),
    )
    power = PowerSummary(total=raw.get("power"), unit="W")
    area = AreaSummary(
        total=raw.get("area"),
        instance_count=int(raw["instance_count"]) if "instance_count" in raw else None,
        buffer_count=int(raw["buffer_count"]) if "buffer_count" in raw else None,
        sequential_count=int(raw["sequential_count"]) if "sequential_count" in raw else None,
    )
    return {"timing": timing, "power": power, "area": area}
