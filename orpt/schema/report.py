"""PPA report data models based on real OpenROAD output."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class MetricProvenance(BaseModel):
    """Tracks where a metric value came from."""

    source_file: str = ""
    source_key: str = ""
    estimated: bool = False


class PathElement(BaseModel):
    """A single segment in a timing path (cell or net)."""

    kind: str = Field(description="cell, net, or clock")
    name: str = Field(description="instance/pin or net name")
    cell_type: Optional[str] = Field(default=None, description="library cell type, e.g. NAND2_X1")
    delay: float = Field(default=0.0, description="incremental delay (ns)")
    time: float = Field(default=0.0, description="cumulative time (ns)")
    slew: Optional[float] = None
    cap: Optional[float] = None
    fanout: Optional[int] = None
    transition: Optional[str] = Field(default=None, description="^ (rise) or v (fall)")


class CriticalPath(BaseModel):
    """A single critical timing path."""

    id: int = 0
    startpoint: str
    endpoint: str
    slack: float = Field(description="Slack value in nanoseconds")
    path_group: str = ""
    path_type: str = Field(default="max", description="max=setup, min=hold")

    arrival_time: Optional[float] = None
    required_time: Optional[float] = None

    total_delay: Optional[float] = None
    cell_delay: Optional[float] = None
    net_delay: Optional[float] = None
    logic_levels: Optional[int] = None

    start_clock: Optional[str] = None
    end_clock: Optional[str] = None

    elements: list[PathElement] = []
    bottleneck: Optional[str] = Field(
        default=None,
        description="cell-dominated, net-dominated, deep-logic, or balanced",
    )

    # Enhanced diagnostic fields
    max_fanout: Optional[int] = Field(default=None, description="Maximum fanout in path")
    dominant_delay: Optional[str] = Field(
        default=None,
        description="routing-dominated, logic-dominated, or balanced"
    )
    diagnosis: Optional[str] = Field(
        default=None,
        description="Human-readable diagnostic message with optimization suggestions"
    )

    # Enhanced diagnostic fields
    max_fanout: Optional[int] = Field(default=None, description="Maximum fanout in path")
    dominant_delay: Optional[str] = Field(
        default=None,
        description="routing-dominated, logic-dominated, or balanced"
    )
    diagnosis: Optional[str] = Field(
        default=None,
        description="Human-readable diagnostic message with optimization suggestions"
    )


class ClockSkew(BaseModel):
    """Clock skew information."""

    clock_name: str
    setup_skew: Optional[float] = None
    hold_skew: Optional[float] = None
    source_latency: Optional[float] = None
    target_latency: Optional[float] = None


class TimingSummary(BaseModel):
    """Timing analysis summary."""

    wns: Optional[float] = Field(default=None, description="Worst Negative Slack (ns)")
    tns: Optional[float] = Field(default=None, description="Total Negative Slack (ns)")
    worst_slack: Optional[float] = None
    setup_violations: int = 0
    hold_violations: int = 0
    fmax: Optional[float] = Field(default=None, description="Max frequency (MHz)")
    clock_period_min: Optional[float] = Field(default=None, description="Min clock period (ns)")
    clock_skews: list[ClockSkew] = []
    critical_paths: list[CriticalPath] = []
    provenance: dict[str, MetricProvenance] = Field(default_factory=dict)


class PowerBreakdown(BaseModel):
    """Power breakdown for one cell group."""

    group: str
    internal: float = 0.0
    switching: float = 0.0
    leakage: float = 0.0
    total: float = 0.0
    percentage: float = 0.0


class PowerSummary(BaseModel):
    """Power analysis summary."""

    total: Optional[float] = Field(default=None, description="Total power")
    internal: Optional[float] = None
    switching: Optional[float] = None
    leakage: Optional[float] = None
    unit: str = "W"
    breakdown: list[PowerBreakdown] = []
    provenance: dict[str, MetricProvenance] = Field(default_factory=dict)


class AreaSummary(BaseModel):
    """Area summary."""

    total: Optional[float] = Field(default=None, description="Total cell area")
    unit: str = "um^2"
    instance_count: Optional[int] = None
    buffer_count: Optional[int] = None
    sequential_count: Optional[int] = None
    combinational_count: Optional[int] = None
    utilization: Optional[float] = None
    provenance: dict[str, MetricProvenance] = Field(default_factory=dict)


class PPAReport(BaseModel):
    """Top-level PPA report."""

    design: str = "unknown"
    flow: str = "openroad"
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    source_files: list[str] = []

    timing: TimingSummary = Field(default_factory=TimingSummary)
    power: PowerSummary = Field(default_factory=PowerSummary)
    area: AreaSummary = Field(default_factory=AreaSummary)

    warnings: list[str] = []
