"""Tests for the metrics.json parser."""
from pathlib import Path

from orpt.parsers.openroad.metrics_json import parse_metrics_json

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_gcd_metrics_json_timing():
    data = parse_metrics_json(FIXTURES / "gcd_metrics.json")
    timing = data["timing"]
    assert timing.wns == -0.0346491
    assert timing.tns == -0.302389
    assert timing.setup_violations == 11
    assert timing.hold_violations == 0
    assert timing.fmax is not None
    assert abs(timing.fmax - 2021.64) < 0.01  # converted from Hz to MHz


def test_parse_gcd_metrics_json_power():
    data = parse_metrics_json(FIXTURES / "gcd_metrics.json")
    power = data["power"]
    assert power.total == 0.00350142
    assert power.internal == 0.00184273
    assert power.switching == 0.00163498
    assert power.leakage == 2.37076e-05


def test_parse_gcd_metrics_json_area():
    data = parse_metrics_json(FIXTURES / "gcd_metrics.json")
    area = data["area"]
    assert area.total == 890.568
    assert area.instance_count == 970
    assert area.sequential_count == 35
    assert area.utilization == 0.766484
