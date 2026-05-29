"""Top-level orchestrator: discover input files and merge parser outputs."""
from __future__ import annotations

from pathlib import Path

from orpt.parsers.openroad.finish_rpt import parse_finish_rpt
from orpt.parsers.openroad.metrics_json import parse_metrics_json
from orpt.parsers.openroad.metrics_rpt import parse_metrics_rpt
from orpt.schema.report import (
    AreaSummary,
    PowerSummary,
    PPAReport,
    TimingSummary,
)


def parse_reports_dir(reports_dir: Path, design: str | None = None) -> PPAReport:
    """Discover report files in a directory and parse them.

    Strategy:
        1. metrics.json (or any *_report.json from ORFS) for structured metrics
        2. 6_finish.rpt (or any *finish*.rpt) for power breakdown + critical paths
        3. metrics.rpt (key=value) as fallback
        4. timing.rpt / power.rpt / area.rpt for hand-rolled flows

    Returns a merged PPAReport. Missing fields stay as None.
    """
    if not reports_dir.exists() or not reports_dir.is_dir():
        raise FileNotFoundError(f"Directory not found: {reports_dir}")

    found = _discover(reports_dir)
    if not found:
        raise FileNotFoundError(f"No recognizable report files in {reports_dir}")

    timing = TimingSummary()
    power = PowerSummary()
    area = AreaSummary()
    warnings: list[str] = []
    sources: list[str] = []

    if path := found.get("metrics_json"):
        sources.append(path.name)
        try:
            data = parse_metrics_json(path)
            timing = _merge(timing, data["timing"])
            power = _merge(power, data["power"])
            area = _merge(area, data["area"])
        except Exception as e:
            warnings.append(f"Failed to parse {path.name}: {e}")

    if path := found.get("finish_rpt"):
        sources.append(path.name)
        try:
            data = parse_finish_rpt(path)
            timing = _merge(timing, data["timing"])
            if data["power"].breakdown:
                power = _merge(power, data["power"])
        except Exception as e:
            warnings.append(f"Failed to parse {path.name}: {e}")

    if path := found.get("metrics_rpt"):
        sources.append(path.name)
        try:
            data = parse_metrics_rpt(path)
            timing = _merge(timing, data["timing"])
            power = _merge(power, data["power"])
            area = _merge(area, data["area"])
        except Exception as e:
            warnings.append(f"Failed to parse {path.name}: {e}")

    design_name = design or _guess_design(reports_dir)

    return PPAReport(
        design=design_name,
        flow="openroad",
        source_files=sources,
        timing=timing,
        power=power,
        area=area,
        warnings=warnings,
    )


def _discover(reports_dir: Path) -> dict[str, Path]:
    """Find input files by name patterns."""
    found: dict[str, Path] = {}

    for candidate in ("metrics.json",):
        if (p := reports_dir / candidate).exists():
            found["metrics_json"] = p
            break
    if "metrics_json" not in found:
        for p in reports_dir.glob("*report*.json"):
            found["metrics_json"] = p
            break
    if "metrics_json" not in found:
        for p in reports_dir.glob("*metrics*.json"):
            found["metrics_json"] = p
            break

    for candidate in ("6_finish.rpt", "finish.rpt"):
        if (p := reports_dir / candidate).exists():
            found["finish_rpt"] = p
            break
    if "finish_rpt" not in found:
        for p in reports_dir.glob("*finish*.rpt"):
            found["finish_rpt"] = p
            break

    if (p := reports_dir / "metrics.rpt").exists():
        found["metrics_rpt"] = p

    return found


def _merge(base, new):
    """Merge two pydantic models field-by-field, new wins on non-None.

    Special handling for provenance dicts: merge them rather than replace.
    """
    base_dump = base.model_dump()
    new_dump = new.model_dump()
    for k, v in new_dump.items():
        if v is None:
            continue
        if isinstance(v, list) and not v:
            continue
        if isinstance(v, (int, float)) and v == 0 and base_dump.get(k):
            continue
        if k == "provenance" and isinstance(v, dict):
            # Merge provenance dicts
            base_dump.setdefault("provenance", {}).update(v)
        else:
            base_dump[k] = v
    return type(base).model_validate(base_dump)


def _guess_design(reports_dir: Path) -> str:
    """Infer design name from path: results/<plat>/<design>/<variant>/."""
    parts = reports_dir.resolve().parts
    for marker in ("results", "reports", "logs"):
        if marker in parts:
            i = parts.index(marker)
            if i + 2 < len(parts):
                return parts[i + 2]
    return reports_dir.name or "unknown"
