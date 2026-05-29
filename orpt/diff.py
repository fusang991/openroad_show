"""Diff two PPA reports and generate comparison dashboard."""
from __future__ import annotations

from pathlib import Path

from orpt.schema.report import PPAReport


def compute_diff(baseline: PPAReport, current: PPAReport) -> dict:
    """Compute deltas between two reports."""
    diff = {
        "baseline": baseline.model_dump(),
        "current": current.model_dump(),
        "deltas": {},
    }

    # Timing deltas
    timing_deltas = {}
    if baseline.timing.wns is not None and current.timing.wns is not None:
        timing_deltas["wns"] = {
            "baseline": baseline.timing.wns,
            "current": current.timing.wns,
            "delta": current.timing.wns - baseline.timing.wns,
            "pct": ((current.timing.wns - baseline.timing.wns) / abs(baseline.timing.wns) * 100) if baseline.timing.wns != 0 else None,
        }
    if baseline.timing.tns is not None and current.timing.tns is not None:
        timing_deltas["tns"] = {
            "baseline": baseline.timing.tns,
            "current": current.timing.tns,
            "delta": current.timing.tns - baseline.timing.tns,
            "pct": ((current.timing.tns - baseline.timing.tns) / abs(baseline.timing.tns) * 100) if baseline.timing.tns != 0 else None,
        }
    timing_deltas["setup_violations"] = {
        "baseline": baseline.timing.setup_violations,
        "current": current.timing.setup_violations,
        "delta": current.timing.setup_violations - baseline.timing.setup_violations,
    }
    timing_deltas["hold_violations"] = {
        "baseline": baseline.timing.hold_violations,
        "current": current.timing.hold_violations,
        "delta": current.timing.hold_violations - baseline.timing.hold_violations,
    }
    diff["deltas"]["timing"] = timing_deltas

    # Power deltas
    power_deltas = {}
    if baseline.power.total is not None and current.power.total is not None:
        power_deltas["total"] = {
            "baseline": baseline.power.total,
            "current": current.power.total,
            "delta": current.power.total - baseline.power.total,
            "pct": ((current.power.total - baseline.power.total) / baseline.power.total * 100) if baseline.power.total != 0 else None,
        }
    diff["deltas"]["power"] = power_deltas

    # Area deltas
    area_deltas = {}
    if baseline.area.total is not None and current.area.total is not None:
        area_deltas["total"] = {
            "baseline": baseline.area.total,
            "current": current.area.total,
            "delta": current.area.total - baseline.area.total,
            "pct": ((current.area.total - baseline.area.total) / baseline.area.total * 100) if baseline.area.total != 0 else None,
        }
    if baseline.area.instance_count is not None and current.area.instance_count is not None:
        area_deltas["instance_count"] = {
            "baseline": baseline.area.instance_count,
            "current": current.area.instance_count,
            "delta": current.area.instance_count - baseline.area.instance_count,
        }
    diff["deltas"]["area"] = area_deltas

    return diff


def render_diff_dashboard(diff: dict, output_path: Path) -> int:
    """Render diff dashboard HTML."""
    template_path = Path(__file__).parent / "templates" / "diff_dashboard.html"
    if not template_path.exists():
        raise FileNotFoundError(f"Diff template not found: {template_path}")

    template = template_path.read_text()

    import json
    payload = json.dumps(diff)

    injection = (
        f'<script id="diff-data" type="application/json">{payload}</script>\n'
        f'<script>window.DIFF_DATA = JSON.parse('
        f'document.getElementById("diff-data").textContent);</script>\n'
        f"</head>"
    )

    html = template.replace("</head>", injection, 1) if "</head>" in template else injection + template

    output_path.write_text(html)
    return output_path.stat().st_size
